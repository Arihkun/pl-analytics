from itertools import product
from pathlib import Path

import pyarrow.parquet as pq
from sklearn.linear_model import LogisticRegression

from phase3_baseline import OUTCOMES, score_match, season_start
from phase3_elo import build_elo_features

ROOT = Path(__file__).resolve().parent
VALIDATION_SEASONS = ("1920", "2021", "2122")
K_VALUES = (10.0, 20.0, 30.0)
HOME_VALUES = (30.0, 60.0, 90.0)
RETENTION_VALUES = (0.50, 0.75, 1.00)


def evaluate_parameters(matches, k_factor, home_advantage, season_retention):
    features = build_elo_features(
        matches,
        k_factor=k_factor,
        home_advantage=home_advantage,
        season_retention=season_retention,
    )
    feature_by_id = {
        row["fixture_id"]: row["elo_difference"] / 400
        for row in features
    }

    overall_scores = []

    for season in VALIDATION_SEASONS:
        training = [
            match for match in matches
            if season_start(match["season"]) < season_start(season)
        ]
        validation = [
            match for match in matches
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
            [feature_by_id[match["fixture_id"]]]
            for match in training
        ]
        training_y = [match["result"] for match in training]
        validation_x = [
            [feature_by_id[match["fixture_id"]]]
            for match in validation
        ]

        model = LogisticRegression(
            solver="lbfgs",
            C=1.0,
            max_iter=2000,
        )
        model.fit(training_x, training_y)

        if model.n_iter_.max() >= model.max_iter:
            raise RuntimeError(
                f"Logistic regression did not converge for {season}"
            )
        if set(model.classes_) != set(OUTCOMES):
            raise ValueError("Training data must contain H, D, and A")

        class_positions = [
            list(model.classes_).index(outcome)
            for outcome in OUTCOMES
        ]
        predicted = model.predict_proba(validation_x)

        for match, probability_row in zip(validation, predicted):
            probabilities = tuple(
                float(probability_row[position])
                for position in class_positions
            )
            overall_scores.append(score_match(probabilities, match["result"]))

    rps, log_loss, brier, accuracy = (
        sum(values) / len(overall_scores)
        for values in zip(*overall_scores)
    )
    return {
        "k_factor": k_factor,
        "home_advantage": home_advantage,
        "season_retention": season_retention,
        "n": len(overall_scores),
        "rps": rps,
        "log_loss": log_loss,
        "brier": brier,
        "accuracy": accuracy,
    }


def main():
    matches = pq.read_table(
        ROOT / "data" / "processed" / "matches.parquet"
    ).to_pylist()

    development = [
        match for match in matches
        if season_start(match["season"]) <= 2021
    ]
    fixture_ids = [match["fixture_id"] for match in development]
    if len(fixture_ids) != len(set(fixture_ids)):
        raise ValueError("Duplicate fixture_id in development data")

    results = [
        evaluate_parameters(
            development,
            k_factor=k_factor,
            home_advantage=home_advantage,
            season_retention=season_retention,
        )
        for k_factor, home_advantage, season_retention in product(
            K_VALUES, HOME_VALUES, RETENTION_VALUES
        )
    ]

    ranked = sorted(
        results,
        key=lambda row: (
            row["rps"],
            row["k_factor"],
            row["home_advantage"],
            row["season_retention"],
        ),
    )

    print(
        "Rank |    K | Home | Retn |    N |      RPS | Log loss |    Brier | Accuracy"
    )
    for rank, row in enumerate(ranked[:5], start=1):
        print(
            f"{rank:>4} | {row['k_factor']:>4.0f} | {row['home_advantage']:>4.0f} | "
            f"{row['season_retention']:>4.2f} | {row['n']:>4} | "
            f"{row['rps']:.6f} | {row['log_loss']:.6f} | "
            f"{row['brier']:.6f} | {row['accuracy']:>8.2%}"
        )

    best = ranked[0]
    print(
        f"Best parameters: K={best['k_factor']:.0f}, "
        f"home_advantage={best['home_advantage']:.0f}, "
        f"season_retention={best['season_retention']:.2f} "
        f"(mean RPS={best['rps']:.6f})"
    )


if __name__ == "__main__":
    main()
