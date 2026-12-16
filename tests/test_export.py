import json
from datetime import date
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from pl_model.export.bundle import SCHEMA_VERSION, export_dashboard_bundle


def _write_synthetic_artifacts(tmp_path: Path) -> tuple[Path, Path]:
    proc = tmp_path / "processed"
    art = tmp_path / "artifacts"
    proc.mkdir(parents=True, exist_ok=True)
    art.mkdir(parents=True, exist_ok=True)

    matches = [
        {
            "fixture_id": "2223:arsenal:chelsea",
            "season": "2223",
            "match_date": date(2022, 8, 5),
            "home_team": "arsenal",
            "away_team": "chelsea",
            "home_goals": 2,
            "away_goals": 1,
            "result": "H",
        }
    ]
    features = [
        {
            "fixture_id": "2223:arsenal:chelsea",
            "season": "2223",
            "match_date": date(2022, 8, 5),
            "home_elo": 1520.0,
            "away_elo": 1510.0,
            "home_roll5_points": float("nan"),
            "away_roll5_points": 1.6,
            "home_roll5_goals_for": float("nan"),
            "away_roll5_goals_for": 1.4,
            "home_roll5_goals_against": float("nan"),
            "away_roll5_goals_against": 1.0,
            "home_roll10_points": float("nan"),
            "away_roll10_points": 1.5,
        }
    ]
    benchmark = [
        {
            "fixture_id": "2223:arsenal:chelsea",
            "season": "2223",
            "odds_source": "market_average_closing",
            "market_home": 0.5,
            "market_draw": 0.25,
            "market_away": 0.25,
        }
    ]
    predictions = [
        {
            "fixture_id": "2223:arsenal:chelsea",
            "season": "2223",
            "match_date": date(2022, 8, 5),
            "home_team": "arsenal",
            "away_team": "chelsea",
            "result": "H",
            "model_family": "logistic_engineered",
            "raw_home": 0.45,
            "raw_draw": 0.28,
            "raw_away": 0.27,
            "cal_home": 0.46,
            "cal_draw": 0.27,
            "cal_away": 0.27,
            "market_home": 0.5,
            "market_draw": 0.25,
            "market_away": 0.25,
        }
    ]

    pq.write_table(pa.Table.from_pylist(matches), proc / "matches.parquet")
    pq.write_table(pa.Table.from_pylist(features), proc / "features.parquet")
    pq.write_table(pa.Table.from_pylist(benchmark), proc / "market_benchmark.parquet")
    pq.write_table(pa.Table.from_pylist(predictions), art / "predictions.parquet")

    (art / "model_selection.json").write_text(
        json.dumps({
            "elo_parameters": {"k_factor": 10.0, "home_advantage": 30.0, "season_retention": 1.0},
            "validation_seasons": ["1920", "2021", "2122"],
            "selected_models": {"logistic_engineered": {"params": {"C": 0.01}}},
            "headline_model": {
                "family": "logistic_engineered",
                "variant": "raw",
                "params": {"C": 0.01},
                "dev_rps": 0.206168,
            },
            "shuffled_label_sanity": {"family": "logistic_engineered", "metrics": {"rps": 0.242}},
        }),
        encoding="utf-8",
    )
    (art / "evaluation_summary.json").write_text(
        json.dumps({
            "models": {
                "market_benchmark": {"overall": {"rps": 0.19}},
                "logistic_engineered": {"raw": {"overall": {"rps": 0.20}}},
            }
        }),
        encoding="utf-8",
    )
    (art / "calibration.json").write_text(json.dumps({}), encoding="utf-8")
    (art / "bootstrap_cis.json").write_text(json.dumps({}), encoding="utf-8")
    return proc, art


def test_export_dashboard_bundle_succeeds_and_validates(tmp_path: Path):
    proc, art = _write_synthetic_artifacts(tmp_path)
    bundle = export_dashboard_bundle(proc, art, expected_test_fixtures=1)
    assert bundle["schema_version"] == SCHEMA_VERSION
    assert bundle["metadata"]["headline_model"]["family"] == "logistic_engineered"
    assert len(bundle["matches"]) == 1
    assert bundle["team_trajectories"]["arsenal"][0]["roll5_points"] is None
    assert (art / "dashboard_bundle.json").exists()


def test_export_rejects_invalid_probabilities(tmp_path: Path):
    proc, art = _write_synthetic_artifacts(tmp_path)
    preds = pq.read_table(art / "predictions.parquet").to_pylist()
    preds[0]["raw_home"] = 0.9
    pq.write_table(pa.Table.from_pylist(preds), art / "predictions.parquet")
    with pytest.raises(ValueError, match="do not sum to 1"):
        export_dashboard_bundle(proc, art, expected_test_fixtures=1)


def test_export_rejects_nonfinite_metrics(tmp_path: Path):
    proc, art = _write_synthetic_artifacts(tmp_path)
    (art / "bootstrap_cis.json").write_text('{"rps": NaN}', encoding="utf-8")
    with pytest.raises(ValueError, match="Non-finite float"):
        export_dashboard_bundle(proc, art, expected_test_fixtures=1)


def test_export_rejects_wrong_fixture_count(tmp_path: Path):
    proc, art = _write_synthetic_artifacts(tmp_path)
    with pytest.raises(ValueError, match="Expected 1520 benchmark fixtures"):
        export_dashboard_bundle(proc, art)


def test_export_rejects_duplicate_prediction_pair(tmp_path: Path):
    proc, art = _write_synthetic_artifacts(tmp_path)
    preds = pq.read_table(art / "predictions.parquet").to_pylist()
    preds.append(preds[0].copy())
    pq.write_table(pa.Table.from_pylist(preds), art / "predictions.parquet")
    with pytest.raises(ValueError, match="Duplicate prediction row"):
        export_dashboard_bundle(proc, art, expected_test_fixtures=1)


def test_export_rejects_duplicate_benchmark_rows(tmp_path: Path):
    proc, art = _write_synthetic_artifacts(tmp_path)
    bench = pq.read_table(proc / "market_benchmark.parquet").to_pylist()
    bench.append(bench[0].copy())
    pq.write_table(pa.Table.from_pylist(bench), proc / "market_benchmark.parquet")
    with pytest.raises(ValueError, match="Duplicate fixture_id in market_benchmark"):
        export_dashboard_bundle(proc, art, expected_test_fixtures=1)


def test_export_rejects_feature_match_id_mismatch(tmp_path: Path):
    proc, art = _write_synthetic_artifacts(tmp_path)
    feats = pq.read_table(proc / "features.parquet").to_pylist()
    feats[0]["fixture_id"] = "2223:other:team"
    pq.write_table(pa.Table.from_pylist(feats), proc / "features.parquet")
    with pytest.raises(ValueError, match="Feature fixture_id set does not match"):
        export_dashboard_bundle(proc, art, expected_test_fixtures=1)


def test_export_rejects_inconsistent_market_probabilities(tmp_path: Path):
    proc, art = _write_synthetic_artifacts(tmp_path)
    preds = pq.read_table(art / "predictions.parquet").to_pylist()
    preds[0]["market_home"] = 0.6
    preds[0]["market_draw"] = 0.2
    preds[0]["market_away"] = 0.2
    pq.write_table(pa.Table.from_pylist(preds), art / "predictions.parquet")
    with pytest.raises(ValueError, match="Inconsistent market probabilities"):
        export_dashboard_bundle(proc, art, expected_test_fixtures=1)
