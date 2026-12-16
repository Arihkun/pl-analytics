from datetime import date

import pytest

from pl_model.evaluation import (
    apply_temperature,
    compute_calibration,
    fit_temperature,
    paired_bootstrap_ci,
    score_match,
)
from pl_model.models import PoissonGoalsModel
from pl_model.pipeline import _assert_season_boundary


def test_poisson_handles_unseen_teams_and_sums_to_one():
    train = [
        {
            "fixture_id": "2122:arsenal:chelsea",
            "season": "2122",
            "match_date": date(2021, 8, 1),
            "home_team": "arsenal",
            "away_team": "chelsea",
            "home_goals": 2,
            "away_goals": 1,
            "result": "H",
        },
        {
            "fixture_id": "2122:chelsea:arsenal",
            "season": "2122",
            "match_date": date(2021, 9, 1),
            "home_team": "chelsea",
            "away_team": "arsenal",
            "home_goals": 1,
            "away_goals": 1,
            "result": "D",
        },
        {
            "fixture_id": "2122:liverpool:arsenal",
            "season": "2122",
            "match_date": date(2021, 10, 1),
            "home_team": "liverpool",
            "away_team": "arsenal",
            "home_goals": 0,
            "away_goals": 2,
            "result": "A",
        },
    ]
    model = PoissonGoalsModel(l2_reg=0.1).fit(train)
    probs = model.predict_proba([
        {"home_team": "promoted_fc", "away_team": "arsenal"},
        {"home_team": "arsenal", "away_team": "another_new"},
    ])
    assert len(probs) == 2
    for p in probs:
        assert sum(p) == pytest.approx(1.0)
        assert all(0.0 < v < 1.0 for v in p)


def test_temperature_calibration_and_ece():
    probs = [(0.7, 0.2, 0.1), (0.2, 0.3, 0.5), (0.5, 0.3, 0.2), (0.3, 0.4, 0.3)]
    results = ["H", "A", "D", "D"]
    temp = fit_temperature(probs, results)
    assert temp > 0.0
    calibrated = apply_temperature(probs, temp)
    for row in calibrated:
        assert sum(row) == pytest.approx(1.0)

    cal_report = compute_calibration(results, calibrated, n_bins=5)
    assert cal_report["n"] == 4
    assert 0.0 <= cal_report["macro_ece"] <= 1.0


def test_paired_bootstrap_ci_is_deterministic():
    m_scores = [score_match((0.5, 0.3, 0.2), "H"), score_match((0.4, 0.3, 0.3), "D")]
    b_scores = [score_match((0.6, 0.2, 0.2), "H"), score_match((0.3, 0.4, 0.3), "D")]
    ci1 = paired_bootstrap_ci(m_scores, b_scores, n_replicates=200, seed=42)
    ci2 = paired_bootstrap_ci(m_scores, b_scores, n_replicates=200, seed=42)
    assert ci1 == ci2
    assert ci1["rps"]["ci_low"] <= ci1["rps"]["mean_diff"] <= ci1["rps"]["ci_high"]


def test_season_boundary_assertion_rejects_future_training_data():
    train = [{"season": "2223"}]
    eval_m = [{"season": "2223"}] * 380
    with pytest.raises(ValueError, match="boundary violated"):
        _assert_season_boundary(train, eval_m, "2223")
