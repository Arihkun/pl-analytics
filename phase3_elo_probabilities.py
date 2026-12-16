from pathlib import Path

import pyarrow.parquet as pq
from sklearn.linear_model import LogisticRegression

from phase3_baseline import (
    OUTCOMES,
    historical_probabilities,
    print_scores,
    score_match,
    season_start,
)
from phase3_elo import build_elo_features

ROOT = Path(__file__).resolve().parent
VALIDATION_SEASONS = ("1920", "2021", "2122")

def main ():
    matches = pq.read_table(
        ROOT / "data" / "processed" / "matches.parquet"
    ).to_pylist()

    development = [
        match for match in matches
        if season_start(match["season"]) <=2021
    ]
    fixture_ids = [match["fixture_id"] for match in development]
    if len(fixture_ids) != len(set(fixture_ids)):
        raise ValueError("Duplicate fixture_id in development data")

    features = build_elo_features(development)
    feature_by_id = {
        feature["fixture_id"]: feature
        for feature in features
    }

    overall_elo = []
    overall_baseline = []

    print(
        "Season    | Model              |    N |"
        "      RPS | Log loss |    Brier | Accuracy"
    )

    for season in VALIDATION_SEASONS:
        training = [
            match for match in development
            if season_start(match["season"]) < season_start(season)
        ]
        validation = [
            match for match in development
            if match["season"] == season
        ]

        if not training:
            raise ValueError(f"Empty training window for {season}")
        if len(validation) != 380:
            raise ValueError(
                f"Expected 380 validation fixtures for {season}, "
                f"got {len(validation)}"
            )

        training_x = [
            [feature_by_id[match["fixture_id"]]["elo_difference"] / 400]
            for match in training
        ]
        training_y = [match["result"] for match in training]
        validation_x = [
            [feature_by_id[match["fixture_id"]]["elo_difference"] / 400]
            for match in validation
        ]

        model = LogisticRegression(
            solver="lbfgs",
            C=1.0,
            max_iter=2000,
        )
        model.fit(training_x, training_y)

        if model.n_iter_.max() >= model.max_iter:
            raise RuntimeError(f"Logistic regression did not converge for {season}")

        if set(model.classes_) !=set(OUTCOMES):
            raise ValueError("Training data must contain H, D, and A")

        class_positions = [
            list(model.classes_).index(outcome)
            for outcome in OUTCOMES
        ]
        predicted = model.predict_proba(validation_x)
        baseline_probabilities = historical_probabilities(training)

        elo_scores = []
        baseline_scores = []

        for match, probability_row in zip(validation, predicted):
            probabilities = tuple(
                float(probability_row[position])
                for position in class_positions
            )
            elo_scores.append(score_match(probabilities, match["result"]))
            baseline_scores.append(
                score_match(baseline_probabilities, match["result"])
            )

        print_scores(season, "Elo + logistic", elo_scores)
        print_scores(season, "Historical freq", baseline_scores)
        overall_elo.extend(elo_scores)
        overall_baseline.extend(baseline_scores)

        last_training_season = max(
            (match["season"] for match in training),
            key=season_start,
        )
        print(
            f"  Train throug {last_training_season} "
            f"({len(training):,} fixture)"
        )

    print_scores("Overall", "Elo + logistic", overall_elo)
    print_scores("Overall", "Historical freq", overall_baseline)

if __name__ == "__main__":
    main()
