import math
from collections import defaultdict
from itertools import groupby
from pathlib import Path

import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent
INITIAL_RATING = 1500.0
K_FACTOR = 20.0
HOME_ADVANTAGE = 60.0
SEASON_RETENTION = 0.75

def build_elo_features(
        matches,
        k_factor=K_FACTOR,
        home_advantage=HOME_ADVANTAGE,
        season_retention=SEASON_RETENTION
    ):
    ordered = sorted(
        matches,
        key=lambda match: (match["match_date"], match["fixture_id"]),
    )
    ratings = {}
    features = []
    current_season = None

    for match_date, day_matches in groupby(
        ordered, key=lambda match: match["match_date"]
    ):
        day_matches = list(day_matches)
        seasons = {match["season"] for match in day_matches}
        if len(seasons) != 1:
            raise ValueError(f"Multiple seasons on {match_date}")

        season = next(iter(seasons))
        if season != current_season:
            ratings = {
                team: INITIAL_RATING
                + season_retention * (rating - INITIAL_RATING)
                for team, rating in ratings.items()
            }
            current_season = season

        changes = defaultdict(float)

        for match in day_matches:
            home_team = match["home_team"]
            away_team = match["away_team"]
            home_rating = ratings.get(home_team, INITIAL_RATING)
            away_rating = ratings.get(away_team, INITIAL_RATING)
            rating_difference = home_rating + home_advantage - away_rating
            expected_home_score = 1 / (1 + 10 ** (-rating_difference / 400))

            features.append({
                "fixture_id": match["fixture_id"],
                "season": season,
                "match_date": match_date,
                "home_elo": home_rating,
                "away_elo": away_rating,
                "elo_difference": rating_difference,
            })

            actual_home_score = {"H": 1.0, "D": 0.5, "A": 0.0}[match["result"]]
            goal_difference = abs(match["home_goals"] - match["away_goals"])
            margin_multiplier = 1 + math.log1p(goal_difference)
            change = (
                k_factor
                * margin_multiplier
                * (actual_home_score - expected_home_score)
            )
            changes[home_team] += change
            changes[away_team] -= change

        for team, change in changes.items():
            ratings[team] = ratings.get(team, INITIAL_RATING) + change

    return features

def main():
    matches = pq.read_table(
        ROOT / "data" / "processed" / "matches.parquet"
    ).to_pylist()

    fixture_ids = [match["fixture_id"] for match in matches]
    if len(fixture_ids) != len(set(fixture_ids)):
        raise ValueError("Duplicate fixture_id in matches.parquet")

    features = build_elo_features(matches)
    development = [
        row for row in features
        if int(row["season"][:2]) <= 21
    ]

    print(f"Generated Elo features for {len(features):,} fixtures")
    print(f"Development fixtures: {len(development):,}")
    print("Initial parameters")
    print(
        f"K={K_FACTOR}, home advantage={HOME_ADVANTAGE},"
        f"season retention={SEASON_RETENTION}"
    )

    for row in development[:5]:
        print(
            f"{row['fixture_id']} | "
            f"home={row['home_elo']:.2f} | "
            f"away={row['away_elo']:.2f} | "
            f"adjusted difference={row['elo_difference']:.2f}"
        )

if __name__ == "__main__":
    main()
