import math
from datetime import date

import pytest

from pl_model.features import build_feature_table, validate_matches_temporal


def _fixture(
    fixture_id: str,
    match_date: date,
    home_team: str = "arsenal",
    away_team: str = "chelsea",
    home_goals: int = 2,
    away_goals: int = 0,
    hs: int = 12,
    as_: int = 6,
    hst: int = 5,
    ast: int = 2,
    season: str = "2122",
) -> dict:
    if home_goals > away_goals:
        result = "H"
    elif home_goals == away_goals:
        result = "D"
    else:
        result = "A"
    return {
        "fixture_id": fixture_id,
        "season": season,
        "match_date": match_date,
        "home_team": home_team,
        "away_team": away_team,
        "home_goals": home_goals,
        "away_goals": away_goals,
        "result": result,
        "hs": hs,
        "as": as_,
        "hst": hst,
        "ast": ast,
    }


def _assert_rows_equal(row_a: dict, row_b: dict) -> None:
    assert row_a.keys() == row_b.keys()
    for key in row_a:
        va, vb = row_a[key], row_b[key]
        if isinstance(va, float) and math.isnan(va):
            assert isinstance(vb, float) and math.isnan(vb), f"Mismatch on {key}"
        elif isinstance(va, float):
            assert va == pytest.approx(vb), f"Mismatch on {key}"
        else:
            assert va == vb, f"Mismatch on {key}"


def test_removing_future_matches_preserves_earlier_features():
    matches = [
        _fixture("m1", date(2021, 8, 1)),
        _fixture("m2", date(2021, 8, 8), home_goals=1, away_goals=1),
        _fixture("m3", date(2021, 8, 15), home_goals=0, away_goals=3),
    ]
    full = build_feature_table(matches)
    truncated = build_feature_table(matches[:2])
    assert len(truncated) == 2
    for row_f, row_t in zip(full[:2], truncated):
        _assert_rows_equal(row_f, row_t)


def test_changing_future_results_preserves_earlier_features():
    matches = [
        _fixture("m1", date(2021, 8, 1)),
        _fixture("m2", date(2021, 8, 8)),
        _fixture("m3", date(2021, 8, 15), home_goals=2, away_goals=0, hs=15, hst=7),
    ]
    changed = [
        *matches[:2],
        _fixture("m3", date(2021, 8, 15), home_goals=0, away_goals=4, hs=3, hst=1),
    ]
    orig = build_feature_table(matches)
    rev = build_feature_table(changed)
    for row_o, row_r in zip(orig[:2], rev[:2]):
        _assert_rows_equal(row_o, row_r)


def test_input_order_does_not_change_features():
    matches = [
        _fixture("m1", date(2021, 8, 1)),
        _fixture("m2", date(2021, 8, 8)),
        _fixture("m3", date(2021, 8, 15)),
    ]
    forward = build_feature_table(matches)
    reversed_rows = build_feature_table(matches[::-1])
    for row_f, row_r in zip(forward, reversed_rows):
        _assert_rows_equal(row_f, row_r)


def test_same_day_independence_and_current_match_isolation():
    m1 = _fixture("a", date(2021, 8, 1), home_goals=3, away_goals=0, hs=20, hst=10)
    m2 = _fixture(
        "b",
        date(2021, 8, 1),
        home_team="liverpool",
        away_team="everton",
        home_goals=1,
        away_goals=1,
    )
    m1_alt = _fixture("a", date(2021, 8, 1), home_goals=0, away_goals=3, hs=2, hst=0)

    orig = build_feature_table([m1, m2])
    rev = build_feature_table([m1_alt, m2])
    for row_o, row_r in zip(orig, rev):
        _assert_rows_equal(row_o, row_r)


def test_cold_starts_rest_days_congestion_and_season_stage():
    m1 = _fixture("m1", date(2021, 8, 1), home_goals=2, away_goals=1, hs=10, as_=5)
    m2 = _fixture(
        "m2",
        date(2021, 8, 10),
        home_team="chelsea",
        away_team="arsenal",
        home_goals=1,
        away_goals=1,
    )
    rows = build_feature_table([m1, m2])

    first, second = rows[0], rows[1]
    assert first["home_is_cold_start"] == 1
    assert first["home_has_rest_days"] == 0
    assert math.isnan(first["home_rest_days"])
    assert math.isnan(first["home_roll5_points"])

    assert second["home_is_cold_start"] == 0
    assert second["home_has_rest_days"] == 1
    assert second["home_rest_days"] == pytest.approx(9.0)
    assert second["home_matches_14d"] == 1
    assert second["away_matches_14d"] == 1
    assert second["home_season_matches"] == 1
    assert second["away_season_matches"] == 1
    assert second["season_stage"] == pytest.approx(2.0 / 76.0)
    assert second["home_venue_prior_matches"] == 0
    assert math.isnan(second["home_venue_roll5_points"])


def test_validate_matches_temporal_rejects_overlapping_seasons():
    m1 = _fixture("m1", date(2021, 8, 20), season="2122")
    m2 = _fixture("m2", date(2021, 8, 10), season="2223")
    with pytest.raises(ValueError, match="Temporal overlap"):
        validate_matches_temporal([m1, m2])
