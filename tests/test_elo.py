from datetime import date

import pytest

from phase3_elo import build_elo_features


def fixture(fixture_id, match_date, season="2122", result="H"):
    scores = {
        "H": (2, 0),
        "D": (1, 1),
        "A": (0, 2),
    }
    home_goals, away_goals = scores[result]

    return {
        "fixture_id": fixture_id,
        "season": season,
        "match_date": match_date,
        "home_team": "arsenal",
        "away_team": "chelsea",
        "home_goals": home_goals,
        "away_goals": away_goals,
        "result": result,
    }

def test_removing_futur_matches_preserves_earlier_features():
    matches = [
        fixture("first", date(2021, 8, 1)),
        fixture("second", date(2021, 8, 8), result="A"),
        fixture("third", date(2021, 8, 15)),
    ]

    full = build_elo_features(matches)
    truncated = build_elo_features(matches[:2])

    assert full[:2] == truncated

def test_changing_future_results_pereserves_earlier_features():
    matches= [
        fixture("first", date(2021, 8, 1)),
        fixture("second", date(2021, 8, 8)),
        fixture("third", date(2021, 8, 15)),
    ]
    changed = [
        *matches[:2],
        fixture("third", date(2021, 8, 15), result="A")
    ]

    original = build_elo_features(matches)
    revised = build_elo_features(changed)

    assert original[:2] == revised[:2]

def test_input_order_does_not_change_features():
    matches = [
        fixture("first", date(2021, 8, 1)),
        fixture("second", date(2021, 8, 8)),
        fixture("third", date(2021, 8, 15)),
    ]

    assert build_elo_features(matches) == build_elo_features(matches[::-1])

def test_current_result_does_not_change_current_features():
    home_win = fixture("first", date(2021, 8, 1), result="H")
    away_win = fixture("first", date(2021, 8, 1), result="A")

    assert build_elo_features([home_win]) == build_elo_features([away_win])

def test_same_day_result_does_not_affect_other_match_features():
    first = fixture("a", date(2021, 8, 1), result="H")
    second = fixture("b", date(2021, 8, 1), result="D")
    changed_first = fixture("a", date(2021, 8, 1), result="A")

    original = build_elo_features([first, second])
    revised = build_elo_features([changed_first, second])

    assert original == revised
    assert original[1]["home_elo"] == 1500.0
    assert original[1]["away_elo"] == 1500.0

@pytest.mark.parametrize(
    ("result", "home_direction"),
    [("H", 1), ("D", -1), ("A", -1)],
)
def test_result_changes_next_day_ratings(result, home_direction):
    features = build_elo_features([
        fixture("first", date(2021, 8, 1), result=result),
        fixture("second", date(2021, 8, 8)),
    ])
    next_match = features[1]

    assert(next_match["home_elo"] - 1500.0) * home_direction > 0
    assert next_match["home_elo"] + next_match["away_elo"] == pytest.approx(3000.0)

def test_larger_win_produces_larger_rating_update():
    narrow_win = fixture("first", date(2021, 8, 1))
    narrow_win["home_goals"] = 1

    larger_win = {**narrow_win, "home_goals": 4}
    following = fixture("second", date(2021, 8, 8))

    narrow = build_elo_features([narrow_win, following])
    large = build_elo_features([larger_win, following])

    assert large[1]["home_elo"] > narrow[1]["home_elo"]

def test_season_transition_retains_three_quarters_of_rating_difference():
    first = fixture("first", date(2021, 8, 1))
    same_season = fixture("second", date(2021, 8, 8))
    next_season = fixture("second", date(2022, 8, 1), season="2223")

    before_transition = build_elo_features([first, same_season])[1]
    after_transition = build_elo_features([first, next_season])[1]

    expected = 1500.0 + 0.75 * (before_transition["home_elo"] - 1500.0)
    assert after_transition["home_elo"] == pytest.approx(expected)


def test_optional_parameters_override_defaults():
    first = fixture("first", date(2021, 8, 1), result="H")
    second = fixture("second", date(2021, 8, 8), result="H")
    next_season = fixture("third", date(2022, 8, 1), season="2223", result="H")

    low_k = build_elo_features([first, second], k_factor=10.0, home_advantage=30.0)
    high_k = build_elo_features([first, second], k_factor=30.0, home_advantage=30.0)
    assert low_k[0]["elo_difference"] == pytest.approx(30.0)
    assert high_k[1]["home_elo"] > low_k[1]["home_elo"]

    half_retention = build_elo_features(
        [first, next_season], season_retention=0.5
    )
    full_retention = build_elo_features(
        [first, next_season], season_retention=1.0
    )
    same_season = build_elo_features([first, second])[1]["home_elo"]
    assert half_retention[1]["home_elo"] == pytest.approx(
        1500.0 + 0.5 * (same_season - 1500.0)
    )
    assert full_retention[1]["home_elo"] == pytest.approx(same_season)
