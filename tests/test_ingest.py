import pytest

import phase2_data


@pytest.fixture
def valid_match():
    return {
        "Div": "E0",
        "Date": "05/08/2022",
        "Time": "20:00",
        "HomeTeam": "Man United",
        "AwayTeam": "Arsenal",
        "FTHG": "2",
        "FTAG": "1",
        "FTR": "H",
    }

def test_clean_match_uses_existing_team_keys(valid_match):
    match = phase2_data.clean_match("2223", valid_match)

    assert match["home_team"] == "manchester_united"
    assert match["away_team"] == "arsenal"
    assert match["fixture_id"] == "2223:manchester_united:arsenal"

@pytest.mark.parametrize("column", ["HomeTeam", "AwayTeam"])
def test_clean_match_raises_for_unknown_team(valid_match, column):
    valid_match[column] = "Unknown Team"

    with pytest.raises(ValueError, match="unknown team name 'Unknown Team'"):
        phase2_data.clean_match("2223", valid_match)

def test_clean_match_raises_for_missing_team(valid_match):
    valid_match["FTR"] = "A"

    with pytest.raises(ValueError, match="FTR does not match the final score"):
        phase2_data.clean_match("2223", valid_match)

def test_build_rejects_duplcate_fixture(valid_match, monkeypatch, tmp_path):
    monkeypatch.setattr(phase2_data, "PROCESSED", tmp_path)

    season_match = {**valid_match, "Date": "13/08/2021"}
    rows = [(line, season_match.copy()) for line in range(2, 382)]
    sources = {"2122": (list(season_match), rows)}

    with pytest.raises(ValueError, match=r"2122/E0\.csv, line 3: duplicate fixture"):
        phase2_data.build(sources, {}, "market_average_closing")

    assert list(tmp_path.iterdir()) == []
