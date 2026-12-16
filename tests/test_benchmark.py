import pytest

import phase2_data


def test_market_probabilities_remove_overround():
    probabilities = phase2_data.market_probabilities((2.0, 3.0, 4.0))

    assert probabilities == pytest.approx((6 / 13, 4 / 13, 3 / 13))
    assert sum(probabilities) == pytest.approx(1.0)

@pytest.mark.parametrize("invalid_odds", ["1.0", "0", "nan", "inf"])
def test_parse_odds_reject_invalid_decimal_odds(invalid_odds):
    row = {"AvgCH": "2.0", "AvgCD": invalid_odds, "AvgCA": "4.0"}
    columns = phase2_data.CLOSING_ODDS["market_average_closing"]

    with pytest.raises(ValueError, match="AvgCD"):
        phase2_data.parse_odds(row, columns)

def test_build_rejects_missing_closing_odds(monkeypatch, tmp_path):
    monkeypatch.setattr(phase2_data, "PROCESSED", tmp_path)

    row = {
        "Div": "E0",
        "Date": "05/08/2022",
        "HomeTeam": "Arsenal",
        "AwayTeam": "Chelsea",
        "FTHG": "1",
        "FTAG": "0",
        "FTR": "H",
        "AvgCH": "2.0",
        "AvgCD": "",
        "AvgCA": "4.0",
    }

    rows = [(line, row.copy()) for line in range(2, 382)]
    sources = {"2223": (list(row), rows)}

    with pytest.raises(
        ValueError,
        match=r"2223/E0\.csv, line 2: incomplete market_average_closing odds",
    ):
        phase2_data.build(sources, {}, "market_average_closing")

    assert list(tmp_path.iterdir()) == []
