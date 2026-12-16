# Methodology

## Development and walk-forward test periods

The development period spans 2005/06 through 2021/22. The final test period spans 2022/23 through 2025/26. For each test season, retrain on all earlier seasons and predict that season. Use the development period for model selection, hyperparameter tuning, and calibration design. Fit calibrators using time-ordered validation within the eligible training history. Record each examination of final-period results in the decisions log.

## Features and leakage controls

Use information available strictly before kick-off. Exclude same-day results by default. Use them only when kick-off order and result availability can both be verified. The main model excludes odds from its inputs.

## Benchmark, metrics, and calibration

The current build uses market-average closing odds (`AvgCH`, `AvgCD`, and `AvgCA`) for all four test seasons. It covers all 1,520 test fixtures. Pinnacle closing odds cover 210 of 380 fixtures in 2025/26.

Convert each decimal odd to its reciprocal, then divide each reciprocal by their sum to remove the overround proportionally. Join predictions and the benchmark by `fixture_id` and score them on the same fixtures.

Report Ranked Probability Score (RPS) as the primary metric, with multiclass log loss, Brier score, and accuracy alongside it. Assess calibration separately for home wins, draws, and away wins using reliability diagrams and expected calibration error. Use paired bootstrap confidence intervals for metric differences against the benchmark.

## Limitations

The CSVs lack kick-off time before 2019/20. The market benchmark covers the four final test seasons. The project is intended for educational analysis. See the [master prompt](../codex_master_prompt.md) for the full evaluation protocol.
