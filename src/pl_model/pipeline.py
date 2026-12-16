"""End-to-end CLI pipeline for features, training, evaluation, and export."""

from __future__ import annotations

import argparse
import importlib.metadata
import json
import platform
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

from phase3_baseline import season_start
from phase3_elo import build_elo_features
from pl_model.evaluation import (
    aggregate_scores,
    apply_temperature,
    compute_calibration,
    fit_temperature,
    paired_bootstrap_ci,
    score_match,
)
from pl_model.export import export_dashboard_bundle
from pl_model.features import (
    ELO_HOME_ADVANTAGE,
    ELO_K_FACTOR,
    ELO_SEASON_RETENTION,
    FEATURE_COLUMNS,
    build_feature_table,
)
from pl_model.models import MODEL_CANDIDATES, MODEL_FAMILIES, fit_and_predict

ROOT = Path(__file__).resolve().parents[2]
PROCESSED_DIR = ROOT / "data" / "processed"
ARTIFACTS_DIR = ROOT / "artifacts"

CALIBRATION_PRE_SEASONS: tuple[str, ...] = ("1617", "1718", "1819")
VALIDATION_SEASONS: tuple[str, ...] = ("1920", "2021", "2122")
TEST_SEASONS: tuple[str, ...] = ("2223", "2324", "2425", "2526")
DEVELOPMENT_MAX_START = 2021


def _load_matches(processed_dir: Path = PROCESSED_DIR) -> list[dict[str, Any]]:
    return pq.read_table(processed_dir / "matches.parquet").to_pylist()


def _load_features(processed_dir: Path = PROCESSED_DIR) -> dict[str, dict[str, Any]]:
    rows = pq.read_table(processed_dir / "features.parquet").to_pylist()
    return {row["fixture_id"]: row for row in rows}


def _assert_season_boundary(
    train_matches: list[dict[str, Any]],
    eval_matches: list[dict[str, Any]],
    target_season: str,
) -> None:
    if not train_matches:
        raise ValueError(f"Empty training window for {target_season}")
    if len(eval_matches) != 380:
        raise ValueError(
            f"Expected 380 matches for season {target_season}, got {len(eval_matches)}"
        )
    max_train = max(season_start(m["season"]) for m in train_matches)
    if max_train >= season_start(target_season):
        raise ValueError(
            f"Train/eval season boundary violated for {target_season}: "
            f"max_train={max_train}"
        )
    if any(m["season"] != target_season for m in eval_matches):
        raise ValueError(f"Unexpected season in evaluation slice for {target_season}")


def run_features_stage(
    processed_dir: Path = PROCESSED_DIR,
    artifacts_dir: Path = ARTIFACTS_DIR,
) -> dict[str, Any]:
    """Build daily as-of features and Elo trajectories."""
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    matches = _load_matches(processed_dir)
    features = build_feature_table(
        matches,
        k_factor=ELO_K_FACTOR,
        home_advantage=ELO_HOME_ADVANTAGE,
        season_retention=ELO_SEASON_RETENTION,
    )
    table = pa.Table.from_pylist(features)
    pq.write_table(table, processed_dir / "features.parquet")

    elo_rows = build_elo_features(
        matches,
        k_factor=ELO_K_FACTOR,
        home_advantage=ELO_HOME_ADVANTAGE,
        season_retention=ELO_SEASON_RETENTION,
    )
    match_teams = {
        m["fixture_id"]: (m["home_team"], m["away_team"], m["result"]) for m in matches
    }
    trajectories = [
        {
            "fixture_id": row["fixture_id"],
            "season": row["season"],
            "match_date": row["match_date"].isoformat(),
            "home_team": match_teams[row["fixture_id"]][0],
            "away_team": match_teams[row["fixture_id"]][1],
            "result": match_teams[row["fixture_id"]][2],
            "home_elo": row["home_elo"],
            "away_elo": row["away_elo"],
            "elo_difference": row["elo_difference"],
        }
        for row in elo_rows
    ]
    (artifacts_dir / "elo_trajectories.json").write_text(
        json.dumps(trajectories, indent=2), encoding="utf-8"
    )
    return {"n_features": len(features), "n_columns": len(FEATURE_COLUMNS)}


def _walk_forward_oos(
    family: str,
    params: dict[str, Any],
    matches: list[dict[str, Any]],
    feature_by_id: dict[str, dict[str, Any]],
    seasons: tuple[str, ...],
    shuffle_seed: int | None = None,
) -> dict[str, dict[str, Any]]:
    """Run expanding-window walk-forward predictions over `seasons`."""
    rng = np.random.default_rng(shuffle_seed) if shuffle_seed is not None else None
    per_season: dict[str, dict[str, Any]] = {}

    for season in seasons:
        train = [m for m in matches if season_start(m["season"]) < season_start(season)]
        eval_m = [m for m in matches if m["season"] == season]
        _assert_season_boundary(train, eval_m, season)

        train_results = None
        if rng is not None:
            labels = [m["result"] for m in train]
            perm = rng.permutation(len(labels))
            train_results = [labels[int(i)] for i in perm]

        probs = fit_and_predict(
            family=family,
            params=params,
            train_matches=train,
            eval_matches=eval_m,
            feature_by_id=feature_by_id,
            train_results=train_results,
        )
        per_season[season] = {
            "matches": eval_m,
            "probs": probs,
            "scores": [score_match(p, m["result"]) for p, m in zip(probs, eval_m)],
        }
    return per_season


def run_train_stage(
    processed_dir: Path = PROCESSED_DIR,
    artifacts_dir: Path = ARTIFACTS_DIR,
) -> dict[str, Any]:
    """Select hyperparameters and headline model on development data only."""
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    matches = _load_matches(processed_dir)
    feature_by_id = _load_features(processed_dir)

    development = [m for m in matches if season_start(m["season"]) <= DEVELOPMENT_MAX_START]
    dev_candidates: dict[str, list[dict[str, Any]]] = {}
    selected_models: dict[str, dict[str, Any]] = {}

    for family in MODEL_FAMILIES:
        candidate_records: list[dict[str, Any]] = []
        for params in MODEL_CANDIDATES[family]:
            oos = _walk_forward_oos(
                family=family,
                params=params,
                matches=development,
                feature_by_id=feature_by_id,
                seasons=VALIDATION_SEASONS,
            )
            all_scores = [s for sec in VALIDATION_SEASONS for s in oos[sec]["scores"]]
            agg = aggregate_scores(all_scores)
            candidate_records.append({
                "params": params,
                "raw": agg,
            })

        ranked = sorted(
            candidate_records,
            key=lambda rec: (
                rec["raw"]["rps"],
                json.dumps(rec["params"], sort_keys=True),
            ),
        )
        dev_candidates[family] = ranked
        best_params = ranked[0]["params"]

        # Compute calibrated development validation metrics using strictly earlier OOS seasons
        all_eval_seasons = CALIBRATION_PRE_SEASONS + VALIDATION_SEASONS
        oos_full = _walk_forward_oos(
            family=family,
            params=best_params,
            matches=development,
            feature_by_id=feature_by_id,
            seasons=all_eval_seasons,
        )
        cal_scores: list[tuple[float, float, float, int]] = []
        raw_scores: list[tuple[float, float, float, int]] = []
        temps: dict[str, float] = {}

        for val_season in VALIDATION_SEASONS:
            prior_probs: list[tuple[float, float, float]] = []
            prior_results: list[str] = []
            for prev_s in all_eval_seasons:
                if season_start(prev_s) < season_start(val_season):
                    prior_probs.extend(oos_full[prev_s]["probs"])
                    prior_results.extend(m["result"] for m in oos_full[prev_s]["matches"])

            temp = (
                1.0
                if family == "historical_freq"
                else fit_temperature(prior_probs, prior_results)
            )
            temps[val_season] = temp
            val_matches = oos_full[val_season]["matches"]
            val_raw_probs = oos_full[val_season]["probs"]
            val_cal_probs = (
                val_raw_probs
                if family == "historical_freq"
                else apply_temperature(val_raw_probs, temp)
            )
            raw_scores.extend(oos_full[val_season]["scores"])
            cal_scores.extend(
                score_match(p, m["result"]) for p, m in zip(val_cal_probs, val_matches)
            )

        selected_models[family] = {
            "params": best_params,
            "raw": aggregate_scores(raw_scores),
            "calibrated": aggregate_scores(cal_scores),
            "validation_temperatures": temps,
        }

    # Select frozen headline model using development validation RPS only
    headline_candidates = []
    for family, info in selected_models.items():
        if family == "historical_freq":
            continue
        for variant in ("raw", "calibrated"):
            headline_candidates.append((info[variant]["rps"], family, variant))
    headline_candidates.sort(key=lambda item: (item[0], item[1], item[2]))
    best_rps, headline_family, headline_variant = headline_candidates[0]

    # Shuffled-label sanity check on development validation
    sanity_family = (
        "logistic_engineered" if headline_family == "poisson" else headline_family
    )
    sanity_oos = _walk_forward_oos(
        family=sanity_family,
        params=selected_models[sanity_family]["params"],
        matches=development,
        feature_by_id=feature_by_id,
        seasons=VALIDATION_SEASONS,
        shuffle_seed=42,
    )
    sanity_scores = [s for sec in VALIDATION_SEASONS for s in sanity_oos[sec]["scores"]]

    payload = {
        "elo_parameters": {
            "k_factor": ELO_K_FACTOR,
            "home_advantage": ELO_HOME_ADVANTAGE,
            "season_retention": ELO_SEASON_RETENTION,
        },
        "validation_seasons": list(VALIDATION_SEASONS),
        "candidates": dev_candidates,
        "selected_models": selected_models,
        "headline_model": {
            "family": headline_family,
            "variant": headline_variant,
            "params": selected_models[headline_family]["params"],
            "dev_rps": best_rps,
        },
        "shuffled_label_sanity": {
            "family": sanity_family,
            "seed": 42,
            "metrics": aggregate_scores(sanity_scores),
            "baseline_dev_rps": selected_models["historical_freq"]["raw"]["rps"],
        },
    }
    (artifacts_dir / "model_selection.json").write_text(
        json.dumps(payload, indent=2), encoding="utf-8"
    )
    return payload


def run_evaluate_stage(
    processed_dir: Path = PROCESSED_DIR,
    artifacts_dir: Path = ARTIFACTS_DIR,
) -> dict[str, Any]:
    """Run walk-forward 2223-2526 evaluation against the exact 1,520 benchmark fixtures."""
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    selection = json.loads(
        (artifacts_dir / "model_selection.json").read_text(encoding="utf-8")
    )
    matches = _load_matches(processed_dir)
    feature_by_id = _load_features(processed_dir)
    benchmark = pq.read_table(processed_dir / "market_benchmark.parquet").to_pylist()
    market_by_id = {row["fixture_id"]: row for row in benchmark}

    if len(market_by_id) != len(benchmark):
        raise ValueError("Duplicate fixture_id in market_benchmark.parquet")
    if {row["odds_source"] for row in benchmark} != {"market_average_closing"}:
        raise ValueError("Expected market_average_closing odds throughout benchmark")

    test_matches = [m for m in matches if m["season"] in TEST_SEASONS]
    test_ids = {m["fixture_id"] for m in test_matches}
    if test_ids != set(market_by_id) or len(test_ids) != 1520:
        raise ValueError(
            f"Benchmark ID mismatch: expected 1,520 matching fixtures, got {len(test_ids)}"
        )

    all_oos_seasons = CALIBRATION_PRE_SEASONS + VALIDATION_SEASONS + TEST_SEASONS

    market_scores_by_season: dict[str, list[tuple[float, float, float, int]]] = {}
    market_probs_all: list[tuple[float, float, float]] = []
    market_results_all: list[str] = []
    market_scores_by_id: dict[str, tuple[float, float, float, int]] = {}

    for season in TEST_SEASONS:
        season_matches = [m for m in matches if m["season"] == season]
        s_scores = []
        for m in season_matches:
            mk = market_by_id[m["fixture_id"]]
            if mk["season"] != season:
                raise ValueError(f"Benchmark season mismatch for {m['fixture_id']}")
            mk_probs = (
                float(mk["market_home"]),
                float(mk["market_draw"]),
                float(mk["market_away"]),
            )
            sc = score_match(mk_probs, m["result"])
            s_scores.append(sc)
            market_probs_all.append(mk_probs)
            market_results_all.append(m["result"])
            market_scores_by_id[m["fixture_id"]] = sc
        market_scores_by_season[season] = s_scores

    market_scores_all = [
        sc for s in TEST_SEASONS for sc in market_scores_by_season[s]
    ]

    summary_models: dict[str, Any] = {
        "market_benchmark": {
            "by_season": {
                s: aggregate_scores(market_scores_by_season[s]) for s in TEST_SEASONS
            },
            "overall": aggregate_scores(market_scores_all),
        }
    }
    calibration_out: dict[str, Any] = {
        "market_benchmark": compute_calibration(market_results_all, market_probs_all)
    }
    bootstrap_out: dict[str, Any] = {}
    prediction_rows: list[dict[str, Any]] = []

    for family in MODEL_FAMILIES:
        params = selection["selected_models"][family]["params"]
        oos = _walk_forward_oos(
            family=family,
            params=params,
            matches=matches,
            feature_by_id=feature_by_id,
            seasons=all_oos_seasons,
        )

        raw_by_season: dict[str, Any] = {}
        cal_by_season: dict[str, Any] = {}
        raw_scores_all: list[tuple[float, float, float, int]] = []
        cal_scores_all: list[tuple[float, float, float, int]] = []
        raw_probs_all: list[tuple[float, float, float]] = []
        cal_probs_all: list[tuple[float, float, float]] = []
        test_results_all: list[str] = []
        test_fixture_ids_ordered: list[str] = []
        temps: dict[str, float] = {}

        for season in TEST_SEASONS:
            prior_probs: list[tuple[float, float, float]] = []
            prior_results: list[str] = []
            for prev_s in all_oos_seasons:
                if season_start(prev_s) < season_start(season):
                    prior_probs.extend(oos[prev_s]["probs"])
                    prior_results.extend(m["result"] for m in oos[prev_s]["matches"])

            temp = (
                1.0
                if family == "historical_freq"
                else fit_temperature(prior_probs, prior_results)
            )
            temps[season] = temp

            s_matches = oos[season]["matches"]
            s_raw_probs = oos[season]["probs"]
            s_cal_probs = (
                s_raw_probs
                if family == "historical_freq"
                else apply_temperature(s_raw_probs, temp)
            )
            s_raw_scores = oos[season]["scores"]
            s_cal_scores = [
                score_match(p, m["result"]) for p, m in zip(s_cal_probs, s_matches)
            ]

            raw_by_season[season] = aggregate_scores(s_raw_scores)
            cal_by_season[season] = aggregate_scores(s_cal_scores)
            raw_scores_all.extend(s_raw_scores)
            cal_scores_all.extend(s_cal_scores)
            raw_probs_all.extend(s_raw_probs)
            cal_probs_all.extend(s_cal_probs)
            test_results_all.extend(m["result"] for m in s_matches)
            test_fixture_ids_ordered.extend(m["fixture_id"] for m in s_matches)

            for m, rp, cp in zip(s_matches, s_raw_probs, s_cal_probs):
                mk = market_by_id[m["fixture_id"]]
                prediction_rows.append({
                    "fixture_id": m["fixture_id"],
                    "season": season,
                    "match_date": m["match_date"],
                    "home_team": m["home_team"],
                    "away_team": m["away_team"],
                    "result": m["result"],
                    "model_family": family,
                    "raw_home": rp[0],
                    "raw_draw": rp[1],
                    "raw_away": rp[2],
                    "cal_home": cp[0],
                    "cal_draw": cp[1],
                    "cal_away": cp[2],
                    "market_home": float(mk["market_home"]),
                    "market_draw": float(mk["market_draw"]),
                    "market_away": float(mk["market_away"]),
                })

        summary_models[family] = {
            "params": params,
            "temperatures": temps,
            "raw": {
                "by_season": raw_by_season,
                "overall": aggregate_scores(raw_scores_all),
            },
            "calibrated": {
                "by_season": cal_by_season,
                "overall": aggregate_scores(cal_scores_all),
            },
        }
        calibration_out[family] = {
            "raw": compute_calibration(test_results_all, raw_probs_all),
            "calibrated": compute_calibration(test_results_all, cal_probs_all),
        }
        aligned_market_scores = [
            market_scores_by_id[fid] for fid in test_fixture_ids_ordered
        ]
        bootstrap_out[family] = {
            "raw_vs_market": paired_bootstrap_ci(
                raw_scores_all, aligned_market_scores, n_replicates=2000, seed=42
            ),
            "calibrated_vs_market": paired_bootstrap_ci(
                cal_scores_all, aligned_market_scores, n_replicates=2000, seed=42
            ),
        }

    pq.write_table(
        pa.Table.from_pylist(prediction_rows), artifacts_dir / "predictions.parquet"
    )
    eval_summary = {
        "test_seasons": list(TEST_SEASONS),
        "n_test_fixtures": len(test_ids),
        "headline_model": selection["headline_model"],
        "models": summary_models,
    }
    (artifacts_dir / "evaluation_summary.json").write_text(
        json.dumps(eval_summary, indent=2), encoding="utf-8"
    )
    (artifacts_dir / "calibration.json").write_text(
        json.dumps(calibration_out, indent=2), encoding="utf-8"
    )
    (artifacts_dir / "bootstrap_cis.json").write_text(
        json.dumps(bootstrap_out, indent=2), encoding="utf-8"
    )
    return eval_summary


def run_export_stage(
    processed_dir: Path = PROCESSED_DIR,
    artifacts_dir: Path = ARTIFACTS_DIR,
) -> dict[str, Any]:
    """Write run manifest summarizing frozen configuration and generated artifacts."""
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    selection = json.loads(
        (artifacts_dir / "model_selection.json").read_text(encoding="utf-8")
    )
    eval_summary = json.loads(
        (artifacts_dir / "evaluation_summary.json").read_text(encoding="utf-8")
    )

    packages = {}
    for pkg in ("numpy", "pandas", "pyarrow", "scikit-learn", "scipy", "lightgbm", "xgboost"):
        try:
            packages[pkg] = importlib.metadata.version(pkg)
        except importlib.metadata.PackageNotFoundError:
            packages[pkg] = "unknown"

    export_dashboard_bundle(
        processed_dir=processed_dir,
        artifacts_dir=artifacts_dir,
        output_path=artifacts_dir / "dashboard_bundle.json",
    )

    manifest = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "python_version": platform.python_version(),
        "packages": packages,
        "elo_parameters": selection["elo_parameters"],
        "headline_model": selection["headline_model"],
        "n_test_fixtures": eval_summary["n_test_fixtures"],
        "artifacts": {
            "features_parquet": str((processed_dir / "features.parquet").relative_to(ROOT)),
            "elo_trajectories": "artifacts/elo_trajectories.json",
            "model_selection": "artifacts/model_selection.json",
            "predictions_parquet": "artifacts/predictions.parquet",
            "evaluation_summary": "artifacts/evaluation_summary.json",
            "calibration": "artifacts/calibration.json",
            "bootstrap_cis": "artifacts/bootstrap_cis.json",
            "dashboard_bundle": "artifacts/dashboard_bundle.json",
        },
    }
    (artifacts_dir / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description="Premier League match outcome pipeline")
    parser.add_argument(
        "--stage",
        choices=("features", "train", "evaluate", "export", "all"),
        default="all",
    )
    args = parser.parse_args()

    if args.stage in ("features", "all"):
        res = run_features_stage()
        print(f"[features] Built {res['n_features']} rows x {res['n_columns']} features")
    if args.stage in ("train", "all"):
        sel = run_train_stage()
        hm = sel["headline_model"]
        print(
            f"[train] Frozen headline model: {hm['family']} ({hm['variant']}) "
            f"| dev RPS={hm['dev_rps']:.6f}"
        )
    if args.stage in ("evaluate", "all"):
        ev = run_evaluate_stage()
        hm = ev["headline_model"]
        hm_test = ev["models"][hm["family"]][hm["variant"]]["overall"]
        mk_test = ev["models"]["market_benchmark"]["overall"]
        print(
            f"[evaluate] N={ev['n_test_fixtures']} | "
            f"{hm['family']} ({hm['variant']}) RPS={hm_test['rps']:.6f} vs "
            f"Market RPS={mk_test['rps']:.6f}"
        )
    if args.stage in ("export", "all"):
        run_export_stage()
        print("[export] Wrote artifacts/run_manifest.json")


if __name__ == "__main__":
    main()
