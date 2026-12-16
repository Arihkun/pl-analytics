import math
from collections import Counter
from pathlib import Path

import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent
PROCESSED = ROOT / "data" / "processed"
TEST_SEASONS = ("2223", "2324", "2425", "2526")
OUTCOMES = ("H", "D", "A")
EPSILON = 1e-15

def season_start(season):
    return 2000 + int(season[:2])

def historical_probabilities(training_matches):
    counts = Counter(match["result"] for match in training_matches)
    total = len(training_matches)
    if total == 0:
        raise ValueError("Training window is empty")

    return tuple(counts[outcome] / total for outcome in OUTCOMES)

def score_match(probabilities, result):
    if any(not 0 <= value <= 1 for value in probabilities) or not math.isclose(
        sum(probabilities), 1.0, rel_tol=0, abs_tol=1e-12
    ):
        raise ValueError(f"Invalid H/D/A probabilities: {probabilities}")

    actual_index = OUTCOMES.index(result)
    actual = tuple(int(index == actual_index) for index in range(len(OUTCOMES)))

    home, draw, _ = probabilities
    rps = ((home - actual[0]) ** 2 + (home + draw - actual[0] - actual[1]) ** 2) / 2
    log_loss = -math.log(max(probabilities[actual_index], EPSILON))
    brier = sum((predicted - observed) ** 2 for predicted, observed in zip(probabilities, actual))
    predicted_index = max(range(len(OUTCOMES)), key=probabilities.__getitem__)
    accuracy = int(predicted_index == actual_index)

    return rps, log_loss, brier, accuracy

def print_scores(season, model, scores):
    rps, log_loss, brier, accuracy = (
        sum(values) / len(scores) for values in zip(*scores)
    )
    print(
        f"{season:<9} | {model:<18} | {len(scores):>4} |"
        f"{rps:.6f} | {log_loss:.6f} | {brier:.6f} | {accuracy:>8.2%}"
    )

def main ():
    matches = pq.read_table(
        PROCESSED / "matches.parquet",
        columns=["fixture_id", "season", "result"]
    ).to_pylist()
    benchmark = pq.read_table(PROCESSED / "market_benchmark.parquet").to_pylist()
    market_by_id = {row["fixture_id"]: row for row in benchmark}

    if len({row["fixture_id"] for row in matches}) != len(matches):
        raise ValueError("Duplicate fixture_id in matches.parquet")
    if len(market_by_id) != len(benchmark):
        raise ValueError("Duplicate fixture_id in market_benchmark.parquet")

    test_ids = {
        row["fixture_id"]
        for row in matches
        if row["season"] in TEST_SEASONS
    }
    if test_ids != set(market_by_id):
        missing = test_ids - set(market_by_id)
        extra = set(market_by_id) - test_ids
        raise ValueError(f"Benchmark fixture mismatch: {missing} missing, {extra} extra")

    if {row["odds_source"] for row in benchmark} != {"market_average_closing"}:
        raise ValueError("Expected market-average closing odds throughout the benchmark")

    overall_baseline = []
    overall_market = []

    print("Season    | Model              |    N |      RPS | Log loss |    Brier | Accuracy")
    for season in TEST_SEASONS:
        training = [row for row in matches if season_start(row["season"]) < season_start(season)]
        test = [row for row in matches if row["season"] == season]
        if len(test) != 380:
            raise ValueError(f"Season {season}: expected 380 matches, got {len(test)}")

        probabilities = historical_probabilities(training)
        baseline_scores = []
        market_scores = []

        for match in test:
            market = market_by_id[match["fixture_id"]]
            if market ["season"] != season:
                raise ValueError(f"Benchmark season mismatch for {match['fixture_id']}")

            market_probabilities = (
                market["market_home"],
                market["market_draw"],
                market["market_away"],
            )
            baseline_scores.append(score_match(probabilities, match["result"]))
            market_scores.append(score_match(market_probabilities, match["result"]))

        print_scores(season, "Historical freq", baseline_scores)
        print_scores(season, "Market avg closing", market_scores)
        overall_baseline.extend(baseline_scores)
        overall_market.extend(market_scores)

        last_training_season = max(
            (row["season"] for row in training),
            key=season_start,
        )
        home, draw, away = probabilities
        print(
            f"  Train through {last_training_season} ({len(training):,} fixtures) |"
            f" H: {home:.2%} | D: {draw:.2%} | A: {away:.2%}"
        )

    print_scores("Overall", "Historical freq", overall_baseline)
    print_scores("Overall", "Market avg closing", overall_market)

if __name__ == "__main__":
    main()
