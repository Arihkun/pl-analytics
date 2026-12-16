# Data coverage

## Season inventory

The local source contains 21 English Premier League seasons (`E0`), from 2005/06 through 2025/26. Each season contains 380 matches, for a total of 7,980. [Football-Data.co.uk](https://football-data.co.uk/englandm.php) · [Column notes](https://football-data.co.uk/notes.txt)

## Column coverage by season

`Yes` means the CSV contains the column or column pair. Each odds count is the number of matches with all three closing decimal odds present and greater than 1.

| Raw file | Matches | Kick-off time | Shots H/A | Shots on target H/A | Pinnacle | Market average | Bet365 |
|---|---:|---|---|---|---:|---:|---:|
| `data/raw/0506/E0.csv` | 380 | No | Yes | Yes | 0 | 0 | 0 |
| `data/raw/0607/E0.csv` | 380 | No | Yes | Yes | 0 | 0 | 0 |
| `data/raw/0708/E0.csv` | 380 | No | Yes | Yes | 0 | 0 | 0 |
| `data/raw/0809/E0.csv` | 380 | No | Yes | Yes | 0 | 0 | 0 |
| `data/raw/0910/E0.csv` | 380 | No | Yes | Yes | 0 | 0 | 0 |
| `data/raw/1011/E0.csv` | 380 | No | Yes | Yes | 0 | 0 | 0 |
| `data/raw/1112/E0.csv` | 380 | No | Yes | Yes | 0 | 0 | 0 |
| `data/raw/1213/E0.csv` | 380 | No | Yes | Yes | 380 | 0 | 0 |
| `data/raw/1314/E0.csv` | 380 | No | Yes | Yes | 380 | 0 | 0 |
| `data/raw/1415/E0.csv` | 380 | No | Yes | Yes | 380 | 0 | 0 |
| `data/raw/1516/E0.csv` | 380 | No | Yes | Yes | 380 | 0 | 0 |
| `data/raw/1617/E0.csv` | 380 | No | Yes | Yes | 380 | 0 | 0 |
| `data/raw/1718/E0.csv` | 380 | No | Yes | Yes | 380 | 0 | 0 |
| `data/raw/1819/E0.csv` | 380 | No | Yes | Yes | 380 | 0 | 0 |
| `data/raw/1920/E0.csv` | 380 | Yes | Yes | Yes | 380 | 380 | 380 |
| `data/raw/2021/E0.csv` | 380 | Yes | Yes | Yes | 380 | 380 | 380 |
| `data/raw/2122/E0.csv` | 380 | Yes | Yes | Yes | 380 | 380 | 380 |
| `data/raw/2223/E0.csv` | 380 | Yes | Yes | Yes | 380 | 380 | 380 |
| `data/raw/2324/E0.csv` | 380 | Yes | Yes | Yes | 380 | 380 | 380 |
| `data/raw/2425/E0.csv` | 380 | Yes | Yes | Yes | 380 | 380 | 380 |
| `data/raw/2526/E0.csv` | 380 | Yes | Yes | Yes | 210 | 380 | 380 |

## Closing odds coverage

Market-average and Bet365 closing odds each cover all 1,520 fixtures in the four test seasons. Pinnacle closing odds cover 210 of 380 fixtures in 2025/26. The build uses market-average closing odds across all four seasons.

The 2019/20 file includes 66 July fixtures and ends on 26 July 2020. The build keeps those fixtures in 2019/20. [Premier League season review](https://www.premierleague.com/en/news/1751648)

The build records the original CSV headers and per-season odds counts in `data/processed/data_coverage.json`.
