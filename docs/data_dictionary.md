# Data dictionary

The processed files are stored in `data/processed/` with one row per fixture. Join the benchmark to the match data using `fixture_id`.

## matches.parquet

| Column | Parquet type | Definition |
|---|---|---|
| `fixture_id` | string | Unique key in the form `season:home_team:away_team`. |
| `season` | string | Four-character season code. For example, `0506` means 2005/06. |
| `match_date` | date32 | Fixture date from `Date`. |
| `kickoff_time` | time64 (µs) | Kick-off time from `Time`, with no timezone encoded. Null when unavailable. |
| `home_team`, `away_team` | string | Normalized team keys. |
| `home_team_raw`, `away_team_raw` | string | Team names as recorded in the CSV. |
| `home_goals`, `away_goals` | int64 | Full-time goals from `FTHG` and `FTAG`. |
| `result` | string | Full-time outcome. `H` is home win, `D` is draw, and `A` is away win. |
| `hs`, `as` | int64 | Home and away shots from `HS` and `AS`. Null when unavailable. |
| `hst`, `ast` | int64 | Home and away shots on target from `HST` and `AST`. Null when unavailable. |

Goals and shot statistics describe the completed fixture. Features may use these statistics only from eligible earlier fixtures.

## market_benchmark.parquet

| Column | Parquet type | Definition |
|---|---|---|
| `fixture_id` | string | Fixture key linking to `matches.parquet`. |
| `season` | string | Test-season code from `2223` through `2526`. |
| `odds_source` | string | Benchmark odds source. The current build uses `market_average_closing`. |
| `market_home`, `market_draw`, `market_away` | double | Normalized market probabilities of a home win, a draw, and an away win. |

The three market probabilities sum to 1 within floating-point tolerance.
