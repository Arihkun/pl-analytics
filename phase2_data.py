import argparse
import csv
import json
import math
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "data" /"raw"
PROCESSED = ROOT / "data" / "processed"

SEASONS = {
    f"{year % 100:02}{(year + 1) % 100:02}": year
    for year in range(2005, 2026)
}
TEST_SEASON = ("2223", "2324", "2425", "2526")

REQUIRED_COLUMNS = {"Div", "Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "FTR"}
STAT_COLUMNS = {"HS", "AS", "HST", "AST"}
CLOSING_ODDS = {
    "pinnacle_closing": ("PSCH", "PSCD", "PSCA"),
    "market_average_closing": ("AvgCH", "AvgCD", "AvgCA"),
    "bet365_closing": ("B365CH", "B365CD", "B365CA"),
}
TEAM_ALIASES = {
    "Man United": "Manchester United",
    "Man City": "Manchester City",
    "Spurs": "Tottenham Hotspur",
    "Wolves": "Wolverhampton Wanderers",
    "Sheff Utd": "Sheffield United",
    "Sheff Wed": "Sheffield Wednesday",
    "West Brom": "West Bromwich Albion",
    "Brighton": "Brighton & Hove Albion",
    "Newcastle": "Newcastle United",
    "Nottm Forest": "Nottingham Forest",
    "Stoke": "Stoke City",
    "Bournemouth": "AFC Bournemouth",
    "Huddersfield": "Huddersfield Town",
    "Leeds": "Leeds United",
    "Nott'm Forest": "Nottingham Forest"
}
TEAM_KEYS = {
    "Arsenal": "arsenal",
    "Aston Villa": "aston_villa",
    "Birmingham": "birmingham",
    "Blackburn": "blackburn",
    "Blackpool": "blackpool",
    "Bolton": "bolton",
    "Bournemouth": "afc_bournemouth",
    "Brentford": "brentford",
    "Brighton": "brighton_hove_albion",
    "Burnley": "burnley",
    "Cardiff": "cardiff",
    "Charlton": "charlton",
    "Chelsea": "chelsea",
    "Crystal Palace": "crystal_palace",
    "Derby": "derby",
    "Everton": "everton",
    "Fulham": "fulham",
    "Huddersfield": "huddersfield_town",
    "Hull": "hull",
    "Ipswich": "ipswich",
    "Leeds": "leeds",
    "Leicester": "leicester",
    "Liverpool": "liverpool",
    "Luton": "luton",
    "Man City": "manchester_city",
    "Man United": "manchester_united",
    "Middlesbrough": "middlesbrough",
    "Newcastle": "newcastle_united",
    "Norwich": "norwich",
    "Nott'm Forest": "nottingham_forest",
    "Portsmouth": "portsmouth",
    "QPR": "qpr",
    "Reading": "reading",
    "Sheffield United": "sheffield_united",
    "Southampton": "southampton",
    "Stoke": "stoke_city",
    "Sunderland": "sunderland",
    "Swansea": "swansea",
    "Tottenham": "tottenham",
    "Watford": "watford",
    "West Brom": "west_bromwich_albion",
    "West Ham": "west_ham",
    "Wigan": "wigan",
    "Wolves": "wolverhampton_wanderers"
}

def read_season(season):
    path = RAW / season / "E0.csv"
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        headers = reader.fieldnames or []
        missing = REQUIRED_COLUMNS.difference(headers)
        if missing:
            raise ValueError(f"{path}: missing columns {sorted(missing)}")

        rows = []
        for row in reader:
            if not any(value.strip() for value in row.values() if isinstance(value, str)):
                continue
            if None in row:
                raise ValueError(f"{path}, line {reader.line_num}: extra CSV fields")
            rows.append((reader.line_num, row))

        return headers, rows

def parse_odds(row, columns):
    values = []
    for column in columns:
        raw_value = (row.get(column) or "").strip()
        if not raw_value:
            values.append(None)
            continue

        value = float(raw_value)
        if not math.isfinite(value) or value <= 1:
            raise ValueError(f"{column} must be a finite decimal odd above 1")
        values.append(value)

    return tuple(values) if all(value is not None for value in values) else None

def audit(source):
    coverage = {}
    print("Season | Matches | Time | Shots H/A | SOT H/A | Pinnacle | Market Avg | Bet365")

    for season, (headers, rows) in source.items():
        counts = {}
        for name, columns in CLOSING_ODDS.items():
            count = 0
            for line, row in rows:
                try:
                    count+= parse_odds(row, columns) is not None
                except ValueError as error:
                    raise ValueError(f"{season}/E0.csv, line {line}: {error}") from error

            counts[name] = count

        coverage[season] = {
            "columns": headers,
            "matches_count": len(rows),
            "closing_odds_complete_rows": counts,
        }
        print(
            f"{season} | {len(rows)} | {'Time' in headers} | "
            f"{all(col in headers for col in ('HS', 'AS'))} | "
            f"{all(col in headers for col in ('HST', 'AST'))} | "
            f"{counts['pinnacle_closing']} | {counts['market_average_closing']} | "
            f"{counts['bet365_closing']}"
        )
    return coverage

def team_key(raw_name):
    name = (raw_name or "").strip()
    if not name:
        raise ValueError("team name is missing")

    try:
        return TEAM_KEYS[name]
    except KeyError:
        raise ValueError(f"unknown team name {name!r}") from None

def nonnegative_int(value, column):
    number = int(value)
    if number < 0:
        raise ValueError(f"{column} cannot be negative")
    return number

def clean_match(season, row):
    raw_date = row["Date"].strip()
    date_format = "%d/%m/%Y" if len(raw_date.rsplit("/", 1)[-1]) == 4 else "%d/%m/%y"
    match_date = datetime.strptime(raw_date, date_format).date()

    year = SEASONS[season]
    season_end = date(2020, 7, 26) if season == "1920" else date(year + 1, 6, 30)
    if not date(year, 7, 1) <= match_date <= season_end or match_date > date.today():
        raise ValueError(f"date {match_date} is outside season {season}")

    if row["Div"].strip() != "E0":
        raise ValueError(f"unexpected division {row['Div']}")

    home_goals = nonnegative_int(row["FTHG"], "FTHG")
    away_goals = nonnegative_int(row["FTAG"], "FTAG")
    result = "H" if home_goals > away_goals else "A" if away_goals > home_goals else "D"

    if row["FTR"].strip() != result:
        raise ValueError("FTR does not match the final score")

    raw_time = (row.get("Time") or "").strip()
    kickoff_time = datetime.strptime(raw_time, "%H:%M").time() if raw_time else None
    home_team = team_key(row["HomeTeam"])
    away_team = team_key(row["AwayTeam"])

    if home_team == away_team:
        raise ValueError(f"home and away teams are idenctical: {home_team}")

    match = {
        "fixture_id": f"{season}:{home_team}:{away_team}",
        "season": season,
        "match_date": match_date,
        "kickoff_time": kickoff_time,
        "home_team": home_team,
        "away_team": away_team,
        "home_team_raw": row["HomeTeam"],
        "away_team_raw": row["AwayTeam"],
        "home_goals": home_goals,
        "away_goals": away_goals,
        "result": result,
    }
    for column in STAT_COLUMNS:
        value = (row.get(column) or "").strip()
        match[column.lower()] = nonnegative_int(value, column) if value else None

    return match

def market_probabilities(odds):
    implied = [1 / odd for odd in odds]
    total = sum(implied)
    return tuple(value / total for value in implied)

def build(sources, coverage, benchmark_source):
    import pyarrow as pa
    import pyarrow.parquet as pq

    matches = []
    benchmark = []
    seen = set()

    for season, (_, rows) in sources.items():
        if len(rows) != 380:
            raise ValueError(f"{season}:matches, expected 380 got {len(rows)}")

        for line, row in rows:
            try:
                match = clean_match(season, row)
                fixture_id = match["fixture_id"]
                if fixture_id in seen:
                    raise ValueError(f"duplicate fixture {fixture_id}")
                seen.add(fixture_id)
                matches.append(match)

                if season in TEST_SEASON:
                    odds = parse_odds(row, CLOSING_ODDS[benchmark_source])
                    if odds is None:
                        raise ValueError(f"incomplete {benchmark_source} odds")

                    home,draw,away = market_probabilities(odds)
                    if not math.isclose(home + draw + away, 1.0, abs_tol=1e-12):
                        raise ValueError("market probabilities do not sum to one")

                    benchmark.append({
                        "fixture_id": fixture_id,
                        "season": season,
                        "odds_source": benchmark_source,
                        "market_home": home,
                        "market_draw": draw,
                        "market_away": away
                    })
            except (ValueError, TypeError, AttributeError) as error:
                raise ValueError(f"{season}/E0.csv, line {line}: {error}") from error

    matches.sort(key=lambda match: (match["match_date"], match["fixture_id"]))
    PROCESSED.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.Table.from_pylist(matches), PROCESSED / "matches.parquet")
    pq.write_table(pa.Table.from_pylist(benchmark), PROCESSED / "market_benchmark.parquet")
    (PROCESSED / "data_coverage.json").write_text(
        json.dumps(coverage, indent=2) + "\n",
        encoding="utf-8"
    )
    print(f"\nSaved {len(matches):,} matches and {len(benchmark):,} benchmark rows.")
    print(f"Output: {PROCESSED}")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("audit", "build"))
    parser.add_argument("--benchmark-source", choices=CLOSING_ODDS)
    args = parser.parse_args()
    if args.mode == "build" and args.benchmark_source is None:
        parser.error("build requires --benchmark-source")

    sources = {season: read_season(season) for season in SEASONS}
    coverage = audit(sources)

    if args.mode == "build":
        build(sources, coverage, args.benchmark_source)

if __name__ == "__main__":
    main()
