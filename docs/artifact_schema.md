# Dashboard Bundle & Artifact Schema (`artifacts/dashboard_bundle.json`)

`src/pl_model/export/bundle.py` assembles `artifacts/dashboard_bundle.json` (`schema_version = "1.0.0"`) from the pipeline outputs and validates all IDs, counts, probabilities, and numeric finiteness (`allow_nan=False`).

## Validation Rules
- `matches.parquet` and `features.parquet` must have identical, duplicate-free `fixture_id` sets.
- `market_benchmark.parquet` must have duplicate-free `fixture_id`s matching the exact `1,520` test-season (`2223`–`2526`) fixtures.
- `predictions.parquet` must contain every `(fixture_id, model_family)` pair with no duplicates, all probabilities in `[0, 1]` summing to `1.0` within `1e-6`, and market probabilities matching `market_benchmark.parquet` within `1e-5`.
- `metadata.headline_model` must preserve the frozen development selection (`logistic_engineered`, `raw`).

## Top-Level JSON Keys

| Key | Type | Description |
|---|---|---|
| `schema_version` | string | Bundle schema version (`"1.0.0"`). |
| `metadata` | object | `test_seasons`, `n_test_fixtures` (1,520), `n_total_fixtures` (7,980), `n_teams` (44), `elo_parameters`, `headline_model`, `shuffled_label_sanity`, `odds_source`. |
| `development_selection` | object | `validation_seasons` (`1920`, `2021`, `2122`) and `selected_models` development metrics. |
| `evaluation` | object | `market_benchmark` and all 6 model families (`raw` and `calibrated`), each with `by_season` and `overall` (`n`, `rps`, `log_loss`, `brier`, `accuracy`). |
| `bootstrap_cis` | object | Paired seeded bootstrap (2,000 replicates, `seed=42`) 95% CIs (`mean_diff`, `ci_low`, `ci_high`) for `(model - market)` across all 4 metrics. |
| `calibration` | object | One-vs-rest 10-bin reliability diagrams (`bin_lower`, `bin_upper`, `count`, `mean_pred`, `observed_freq`), per-class ECE, and `macro_ece` for `H`, `D`, `A`. |
| `matches` | array | All 1,520 test fixtures sorted by `(match_date, fixture_id)` with `home_goals`, `away_goals`, `result`, `market: [H,D,A]`, and `models[family]: {raw, cal}`. |
| `teams` | array | Sorted canonical team keys (`44` teams). |
| `team_trajectories` | object | Per-team chronological list of `{fixture_id, season, match_date, opponent, venue, result, goals_for, goals_against, elo, roll5_points, roll5_goals_for, roll5_goals_against, roll10_points}`. |
