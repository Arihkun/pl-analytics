"""Export and validate the static dashboard JSON bundle."""

from __future__ import annotations

import json
import math
from collections import defaultdict
from pathlib import Path
from typing import Any

import pyarrow.parquet as pq

from phase3_baseline import OUTCOMES, season_start

SCHEMA_VERSION = "1.0.0"
TEST_SEASONS = ("2223", "2324", "2425", "2526")


def _assert_finite(obj: Any, path: str = "root") -> None:
    if isinstance(obj, float):
        if not math.isfinite(obj):
            raise ValueError(f"Non-finite float at {path}: {obj}")
    elif isinstance(obj, dict):
        for k, v in obj.items():
            _assert_finite(v, f"{path}.{k}")
    elif isinstance(obj, (list, tuple)):
        for idx, item in enumerate(obj):
            _assert_finite(item, f"{path}[{idx}]")


def _validate_prob_triplet(triplet: list[float] | tuple[float, ...], label: str) -> list[float]:
    if len(triplet) != 3:
        raise ValueError(f"Expected 3 probabilities for {label}, got {len(triplet)}")
    vals = [float(v) for v in triplet]
    for v in vals:
        if not math.isfinite(v) or not (0.0 <= v <= 1.0):
            raise ValueError(f"Out-of-range probability for {label}: {vals}")
    if not math.isclose(sum(vals), 1.0, rel_tol=0.0, abs_tol=1e-6):
        raise ValueError(f"Probabilities do not sum to 1 for {label}: {vals}")
    return [round(v, 6) for v in vals]


def _team_outcome_for_side(result: str, is_home: bool) -> str:
    if result == "D":
        return "D"
    if (result == "H" and is_home) or (result == "A" and not is_home):
        return "W"
    return "L"


def _opt_float(val: Any) -> float | None:
    if val is None:
        return None
    fval = float(val)
    if math.isnan(fval):
        return None
    if not math.isfinite(fval):
        raise ValueError(f"Non-finite feature value: {val}")
    return round(fval, 4)


def export_dashboard_bundle(
    processed_dir: Path,
    artifacts_dir: Path,
    output_path: Path | None = None,
    expected_test_fixtures: int = 1520,
) -> dict[str, Any]:
    """Assemble and strictly validate the dashboard JSON bundle from pipeline artifacts."""
    out_file = output_path or (artifacts_dir / "dashboard_bundle.json")

    selection = json.loads((artifacts_dir / "model_selection.json").read_text(encoding="utf-8"))
    eval_summary = json.loads(
        (artifacts_dir / "evaluation_summary.json").read_text(encoding="utf-8")
    )
    calibration = json.loads((artifacts_dir / "calibration.json").read_text(encoding="utf-8"))
    bootstrap_cis = json.loads((artifacts_dir / "bootstrap_cis.json").read_text(encoding="utf-8"))

    headline = selection["headline_model"]
    if headline["family"] != "logistic_engineered" or headline["variant"] != "raw":
        raise ValueError(
            f"Expected frozen headline logistic_engineered (raw), got {headline}"
        )

    matches = pq.read_table(processed_dir / "matches.parquet").to_pylist()
    features = pq.read_table(processed_dir / "features.parquet").to_pylist()
    predictions = pq.read_table(artifacts_dir / "predictions.parquet").to_pylist()
    benchmark = pq.read_table(processed_dir / "market_benchmark.parquet").to_pylist()

    match_by_id = {m["fixture_id"]: m for m in matches}
    feature_by_id = {f["fixture_id"]: f for f in features}
    benchmark_by_id = {b["fixture_id"]: b for b in benchmark}

    if len(match_by_id) != len(matches):
        raise ValueError("Duplicate fixture_id in matches.parquet")
    if len(feature_by_id) != len(features):
        raise ValueError("Duplicate fixture_id in features.parquet")
    if len(benchmark_by_id) != len(benchmark):
        raise ValueError("Duplicate fixture_id in market_benchmark.parquet")
    if set(feature_by_id.keys()) != set(match_by_id.keys()):
        raise ValueError("Feature fixture_id set does not match matches.parquet")
    if len(benchmark_by_id) != expected_test_fixtures:
        raise ValueError(
            f"Expected {expected_test_fixtures} benchmark fixtures, got {len(benchmark_by_id)}"
        )

    benchmark_ids = set(benchmark_by_id.keys())
    source_market_by_id = {
        fid: _validate_prob_triplet(
            [row["market_home"], row["market_draw"], row["market_away"]],
            f"{fid}:benchmark",
        )
        for fid, row in benchmark_by_id.items()
    }

    # Group predictions by fixture_id and validate all models & probabilities
    preds_by_fixture: dict[str, dict[str, Any]] = defaultdict(dict)
    model_families = [
        m for m in eval_summary["models"] if m != "market_benchmark"
    ]

    for row in predictions:
        fid = row["fixture_id"]
        if fid not in benchmark_ids:
            raise ValueError(f"Prediction fixture_id not in benchmark: {fid}")
        fam = row["model_family"]
        if fam in preds_by_fixture[fid]:
            raise ValueError(f"Duplicate prediction row for ({fid}, {fam})")
        raw_p = _validate_prob_triplet(
            [row["raw_home"], row["raw_draw"], row["raw_away"]], f"{fid}:{fam}:raw"
        )
        cal_p = _validate_prob_triplet(
            [row["cal_home"], row["cal_draw"], row["cal_away"]], f"{fid}:{fam}:cal"
        )
        row_market = _validate_prob_triplet(
            [row["market_home"], row["market_draw"], row["market_away"]],
            f"{fid}:{fam}:market",
        )
        expected_market = source_market_by_id[fid]
        if any(
            not math.isclose(a, b, rel_tol=0.0, abs_tol=1e-5)
            for a, b in zip(row_market, expected_market)
        ):
            raise ValueError(
                f"Inconsistent market probabilities for ({fid}, {fam}): "
                f"{row_market} vs benchmark {expected_market}"
            )
        preds_by_fixture[fid][fam] = {"raw": raw_p, "cal": cal_p}

    if set(preds_by_fixture.keys()) != benchmark_ids:
        raise ValueError(
            "Prediction fixture count mismatch: "
            f"{len(preds_by_fixture)} vs {expected_test_fixtures}"
        )

    test_matches = sorted(
        (m for m in matches if m["season"] in TEST_SEASONS),
        key=lambda m: (m["match_date"], m["fixture_id"]),
    )
    if len(test_matches) != expected_test_fixtures:
        raise ValueError(
            f"Expected {expected_test_fixtures} test matches, got {len(test_matches)}"
        )
    if {m["fixture_id"] for m in test_matches} != benchmark_ids:
        raise ValueError("Benchmark fixture_id set does not match test matches")

    match_records: list[dict[str, Any]] = []
    for m in test_matches:
        fid = m["fixture_id"]
        if m["result"] not in OUTCOMES:
            raise ValueError(f"Invalid result {m['result']} for {fid}")
        if set(preds_by_fixture[fid].keys()) != set(model_families):
            raise ValueError(f"Missing model predictions for {fid}")
        match_records.append({
            "fixture_id": fid,
            "season": m["season"],
            "match_date": m["match_date"].isoformat(),
            "home_team": m["home_team"],
            "away_team": m["away_team"],
            "home_goals": int(m["home_goals"]),
            "away_goals": int(m["away_goals"]),
            "result": m["result"],
            "market": source_market_by_id[fid],
            "models": preds_by_fixture[fid],
        })

    # Build per-team pre-match Elo & prior-form trajectories across all seasons
    ordered_all = sorted(
        matches,
        key=lambda m: (season_start(m["season"]), m["match_date"], m["fixture_id"]),
    )
    team_trajectories: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for m in ordered_all:
        fid = m["fixture_id"]
        feat = feature_by_id[fid]
        d_iso = m["match_date"].isoformat()
        hg = int(m["home_goals"])
        ag = int(m["away_goals"])
        res = m["result"]

        team_trajectories[m["home_team"]].append({
            "fixture_id": fid,
            "season": m["season"],
            "match_date": d_iso,
            "opponent": m["away_team"],
            "venue": "H",
            "result": _team_outcome_for_side(res, is_home=True),
            "goals_for": hg,
            "goals_against": ag,
            "elo": round(float(feat["home_elo"]), 2),
            "roll5_points": _opt_float(feat["home_roll5_points"]),
            "roll5_goals_for": _opt_float(feat["home_roll5_goals_for"]),
            "roll5_goals_against": _opt_float(feat["home_roll5_goals_against"]),
            "roll10_points": _opt_float(feat["home_roll10_points"]),
        })
        team_trajectories[m["away_team"]].append({
            "fixture_id": fid,
            "season": m["season"],
            "match_date": d_iso,
            "opponent": m["home_team"],
            "venue": "A",
            "result": _team_outcome_for_side(res, is_home=False),
            "goals_for": ag,
            "goals_against": hg,
            "elo": round(float(feat["away_elo"]), 2),
            "roll5_points": _opt_float(feat["away_roll5_points"]),
            "roll5_goals_for": _opt_float(feat["away_roll5_goals_for"]),
            "roll5_goals_against": _opt_float(feat["away_roll5_goals_against"]),
            "roll10_points": _opt_float(feat["away_roll10_points"]),
        })

    bundle: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "metadata": {
            "test_seasons": list(TEST_SEASONS),
            "n_test_fixtures": len(match_records),
            "n_total_fixtures": len(ordered_all),
            "n_teams": len(team_trajectories),
            "elo_parameters": selection["elo_parameters"],
            "headline_model": headline,
            "shuffled_label_sanity": selection["shuffled_label_sanity"],
            "odds_source": "market_average_closing",
        },
        "development_selection": {
            "validation_seasons": selection["validation_seasons"],
            "selected_models": selection["selected_models"],
        },
        "evaluation": eval_summary["models"],
        "bootstrap_cis": bootstrap_cis,
        "calibration": calibration,
        "matches": match_records,
        "teams": sorted(team_trajectories.keys()),
        "team_trajectories": dict(sorted(team_trajectories.items())),
    }

    _assert_finite(bundle)
    serialized = json.dumps(bundle, allow_nan=False, separators=(",", ":"))
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(serialized, encoding="utf-8")
    return bundle
