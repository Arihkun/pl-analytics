"""Daily as-of feature engineering strictly before kick-off."""

from __future__ import annotations

import math
from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import date
from itertools import groupby
from typing import Any

from phase3_baseline import season_start
from phase3_elo import build_elo_features

ELO_K_FACTOR = 10.0
ELO_HOME_ADVANTAGE = 30.0
ELO_SEASON_RETENTION = 1.00
EWM_ALPHA = 0.20

_NAN = float("nan")

FEATURE_COLUMNS: tuple[str, ...] = (
    "home_elo",
    "away_elo",
    "elo_difference",
    "home_prior_matches",
    "away_prior_matches",
    "home_is_cold_start",
    "away_is_cold_start",
    "home_venue_prior_matches",
    "away_venue_prior_matches",
    "home_has_rest_days",
    "away_has_rest_days",
    "home_roll5_points",
    "away_roll5_points",
    "home_roll5_goals_for",
    "away_roll5_goals_for",
    "home_roll5_goals_against",
    "away_roll5_goals_against",
    "home_roll5_shots_for",
    "away_roll5_shots_for",
    "home_roll5_shots_against",
    "away_roll5_shots_against",
    "home_roll5_sot_for",
    "away_roll5_sot_for",
    "home_roll5_sot_against",
    "away_roll5_sot_against",
    "home_roll10_points",
    "away_roll10_points",
    "home_roll10_goals_for",
    "away_roll10_goals_for",
    "home_roll10_goals_against",
    "away_roll10_goals_against",
    "home_roll10_shots_for",
    "away_roll10_shots_for",
    "home_roll10_shots_against",
    "away_roll10_shots_against",
    "home_roll10_sot_for",
    "away_roll10_sot_for",
    "home_roll10_sot_against",
    "away_roll10_sot_against",
    "home_ewm_points",
    "away_ewm_points",
    "home_ewm_goals_for",
    "away_ewm_goals_for",
    "home_ewm_goals_against",
    "away_ewm_goals_against",
    "home_ewm_shots_for",
    "away_ewm_shots_for",
    "home_ewm_sot_for",
    "away_ewm_sot_for",
    "home_venue_roll5_points",
    "away_venue_roll5_points",
    "home_venue_roll5_goals_for",
    "away_venue_roll5_goals_for",
    "home_venue_roll5_goals_against",
    "away_venue_roll5_goals_against",
    "home_rest_days",
    "away_rest_days",
    "rest_days_diff",
    "home_matches_14d",
    "away_matches_14d",
    "home_season_matches",
    "away_season_matches",
    "season_stage",
)


@dataclass
class _MatchRecord:
    points: float
    goals_for: float
    goals_against: float
    shots_for: float | None
    shots_against: float | None
    sot_for: float | None
    sot_against: float | None


@dataclass
class _TeamState:
    prior_matches: int = 0
    all_records: deque[_MatchRecord] = field(default_factory=lambda: deque(maxlen=10))
    home_records: deque[_MatchRecord] = field(default_factory=lambda: deque(maxlen=5))
    away_records: deque[_MatchRecord] = field(default_factory=lambda: deque(maxlen=5))
    match_dates: list[date] = field(default_factory=list)
    ewm: dict[str, float] = field(default_factory=dict)


def _mean_attr(records: list[_MatchRecord], attr: str) -> float:
    values = [getattr(rec, attr) for rec in records if getattr(rec, attr) is not None]
    if not values:
        return _NAN
    return float(sum(values) / len(values))


def _update_ewm(state: _TeamState, record: _MatchRecord) -> None:
    updates = {
        "points": record.points,
        "goals_for": record.goals_for,
        "goals_against": record.goals_against,
        "shots_for": record.shots_for,
        "sot_for": record.sot_for,
    }
    for key, value in updates.items():
        if value is None:
            continue
        if key not in state.ewm:
            state.ewm[key] = float(value)
        else:
            state.ewm[key] = EWM_ALPHA * float(value) + (1.0 - EWM_ALPHA) * state.ewm[key]


def _team_points(goals_for: int, goals_against: int) -> float:
    if goals_for > goals_against:
        return 3.0
    if goals_for == goals_against:
        return 1.0
    return 0.0


def validate_matches_temporal(matches: list[dict[str, Any]]) -> None:
    """Verify fixture uniqueness, valid scores/results, and season date ordering."""
    fixture_ids = [m["fixture_id"] for m in matches]
    if len(fixture_ids) != len(set(fixture_ids)):
        raise ValueError("Duplicate fixture_id found in matches")

    season_bounds: dict[str, tuple[date, date]] = {}
    for match in matches:
        s = match["season"]
        d = match["match_date"]
        if match["home_goals"] < 0 or match["away_goals"] < 0:
            raise ValueError(f"Negative goals in {match['fixture_id']}")
        expected_result = (
            "H"
            if match["home_goals"] > match["away_goals"]
            else ("D" if match["home_goals"] == match["away_goals"] else "A")
        )
        if match["result"] != expected_result:
            raise ValueError(f"Inconsistent result for {match['fixture_id']}")
        if s not in season_bounds:
            season_bounds[s] = (d, d)
        else:
            lo, hi = season_bounds[s]
            season_bounds[s] = (min(lo, d), max(hi, d))

    ordered_seasons = sorted(season_bounds, key=season_start)
    for prev_s, curr_s in zip(ordered_seasons, ordered_seasons[1:]):
        if season_bounds[curr_s][0] <= season_bounds[prev_s][1]:
            raise ValueError(
                f"Temporal overlap between seasons {prev_s} "
                f"(max {season_bounds[prev_s][1]}) and {curr_s} "
                f"(min {season_bounds[curr_s][0]})"
            )


def build_feature_table(
    matches: list[dict[str, Any]],
    k_factor: float = ELO_K_FACTOR,
    home_advantage: float = ELO_HOME_ADVANTAGE,
    season_retention: float = ELO_SEASON_RETENTION,
) -> list[dict[str, Any]]:
    """Build strictly pre-kickoff daily as-of features for all matches."""
    if not matches:
        return []

    validate_matches_temporal(matches)

    elo_rows = build_elo_features(
        matches,
        k_factor=k_factor,
        home_advantage=home_advantage,
        season_retention=season_retention,
    )
    elo_by_id = {row["fixture_id"]: row for row in elo_rows}

    ordered = sorted(
        matches,
        key=lambda match: (match["match_date"], match["fixture_id"]),
    )

    states: dict[str, _TeamState] = defaultdict(_TeamState)
    season_counts: dict[tuple[str, str], int] = defaultdict(int)
    features: list[dict[str, Any]] = []

    for match_date, day_group in groupby(ordered, key=lambda m: m["match_date"]):
        day_matches = list(day_group)
        seasons = {m["season"] for m in day_matches}
        if len(seasons) != 1:
            raise ValueError(f"Multiple seasons on {match_date}")
        season = next(iter(seasons))

        # 1. Read all pre-match features before any same-day results are applied.
        for match in day_matches:
            fid = match["fixture_id"]
            home_team = match["home_team"]
            away_team = match["away_team"]
            h_state = states[home_team]
            a_state = states[away_team]
            elo = elo_by_id[fid]

            h_all = list(h_state.all_records)
            a_all = list(a_state.all_records)
            h_last5 = h_all[-5:]
            a_last5 = a_all[-5:]
            h_venue = list(h_state.home_records)
            a_venue = list(a_state.away_records)

            h_rest = (
                float((match_date - h_state.match_dates[-1]).days)
                if h_state.match_dates
                else _NAN
            )
            a_rest = (
                float((match_date - a_state.match_dates[-1]).days)
                if a_state.match_dates
                else _NAN
            )
            rest_diff = (
                _NAN if (math.isnan(h_rest) or math.isnan(a_rest)) else (h_rest - a_rest)
            )

            h_14d = sum(
                1 for d in h_state.match_dates if 0 < (match_date - d).days <= 14
            )
            a_14d = sum(
                1 for d in a_state.match_dates if 0 < (match_date - d).days <= 14
            )

            h_season_n = season_counts[(season, home_team)]
            a_season_n = season_counts[(season, away_team)]

            row: dict[str, Any] = {
                "fixture_id": fid,
                "season": season,
                "match_date": match_date,
                "home_elo": elo["home_elo"],
                "away_elo": elo["away_elo"],
                "elo_difference": elo["elo_difference"],
                "home_prior_matches": h_state.prior_matches,
                "away_prior_matches": a_state.prior_matches,
                "home_is_cold_start": int(h_state.prior_matches == 0),
                "away_is_cold_start": int(a_state.prior_matches == 0),
                "home_venue_prior_matches": len(h_venue),
                "away_venue_prior_matches": len(a_venue),
                "home_has_rest_days": int(bool(h_state.match_dates)),
                "away_has_rest_days": int(bool(a_state.match_dates)),
                "home_roll5_points": _mean_attr(h_last5, "points"),
                "away_roll5_points": _mean_attr(a_last5, "points"),
                "home_roll5_goals_for": _mean_attr(h_last5, "goals_for"),
                "away_roll5_goals_for": _mean_attr(a_last5, "goals_for"),
                "home_roll5_goals_against": _mean_attr(h_last5, "goals_against"),
                "away_roll5_goals_against": _mean_attr(a_last5, "goals_against"),
                "home_roll5_shots_for": _mean_attr(h_last5, "shots_for"),
                "away_roll5_shots_for": _mean_attr(a_last5, "shots_for"),
                "home_roll5_shots_against": _mean_attr(h_last5, "shots_against"),
                "away_roll5_shots_against": _mean_attr(a_last5, "shots_against"),
                "home_roll5_sot_for": _mean_attr(h_last5, "sot_for"),
                "away_roll5_sot_for": _mean_attr(a_last5, "sot_for"),
                "home_roll5_sot_against": _mean_attr(h_last5, "sot_against"),
                "away_roll5_sot_against": _mean_attr(a_last5, "sot_against"),
                "home_roll10_points": _mean_attr(h_all, "points"),
                "away_roll10_points": _mean_attr(a_all, "points"),
                "home_roll10_goals_for": _mean_attr(h_all, "goals_for"),
                "away_roll10_goals_for": _mean_attr(a_all, "goals_for"),
                "home_roll10_goals_against": _mean_attr(h_all, "goals_against"),
                "away_roll10_goals_against": _mean_attr(a_all, "goals_against"),
                "home_roll10_shots_for": _mean_attr(h_all, "shots_for"),
                "away_roll10_shots_for": _mean_attr(a_all, "shots_for"),
                "home_roll10_shots_against": _mean_attr(h_all, "shots_against"),
                "away_roll10_shots_against": _mean_attr(a_all, "shots_against"),
                "home_roll10_sot_for": _mean_attr(h_all, "sot_for"),
                "away_roll10_sot_for": _mean_attr(a_all, "sot_for"),
                "home_roll10_sot_against": _mean_attr(h_all, "sot_against"),
                "away_roll10_sot_against": _mean_attr(a_all, "sot_against"),
                "home_ewm_points": h_state.ewm.get("points", _NAN),
                "away_ewm_points": a_state.ewm.get("points", _NAN),
                "home_ewm_goals_for": h_state.ewm.get("goals_for", _NAN),
                "away_ewm_goals_for": a_state.ewm.get("goals_for", _NAN),
                "home_ewm_goals_against": h_state.ewm.get("goals_against", _NAN),
                "away_ewm_goals_against": a_state.ewm.get("goals_against", _NAN),
                "home_ewm_shots_for": h_state.ewm.get("shots_for", _NAN),
                "away_ewm_shots_for": a_state.ewm.get("shots_for", _NAN),
                "home_ewm_sot_for": h_state.ewm.get("sot_for", _NAN),
                "away_ewm_sot_for": a_state.ewm.get("sot_for", _NAN),
                "home_venue_roll5_points": _mean_attr(h_venue, "points"),
                "away_venue_roll5_points": _mean_attr(a_venue, "points"),
                "home_venue_roll5_goals_for": _mean_attr(h_venue, "goals_for"),
                "away_venue_roll5_goals_for": _mean_attr(a_venue, "goals_for"),
                "home_venue_roll5_goals_against": _mean_attr(h_venue, "goals_against"),
                "away_venue_roll5_goals_against": _mean_attr(a_venue, "goals_against"),
                "home_rest_days": h_rest,
                "away_rest_days": a_rest,
                "rest_days_diff": rest_diff,
                "home_matches_14d": h_14d,
                "away_matches_14d": a_14d,
                "home_season_matches": h_season_n,
                "away_season_matches": a_season_n,
                "season_stage": (h_season_n + a_season_n) / 76.0,
            }
            features.append(row)

        # 2. Apply same-day results only after all features for this date are captured.
        for match in day_matches:
            home_team = match["home_team"]
            away_team = match["away_team"]
            hg = int(match["home_goals"])
            ag = int(match["away_goals"])
            hs = match.get("hs")
            as_ = match.get("as")
            hst = match.get("hst")
            ast = match.get("ast")

            h_rec = _MatchRecord(
                points=_team_points(hg, ag),
                goals_for=float(hg),
                goals_against=float(ag),
                shots_for=float(hs) if hs is not None else None,
                shots_against=float(as_) if as_ is not None else None,
                sot_for=float(hst) if hst is not None else None,
                sot_against=float(ast) if ast is not None else None,
            )
            a_rec = _MatchRecord(
                points=_team_points(ag, hg),
                goals_for=float(ag),
                goals_against=float(hg),
                shots_for=float(as_) if as_ is not None else None,
                shots_against=float(hs) if hs is not None else None,
                sot_for=float(ast) if ast is not None else None,
                sot_against=float(hst) if hst is not None else None,
            )

            h_state = states[home_team]
            a_state = states[away_team]
            h_state.prior_matches += 1
            a_state.prior_matches += 1
            h_state.all_records.append(h_rec)
            a_state.all_records.append(a_rec)
            h_state.home_records.append(h_rec)
            a_state.away_records.append(a_rec)
            h_state.match_dates.append(match_date)
            a_state.match_dates.append(match_date)
            _update_ewm(h_state, h_rec)
            _update_ewm(a_state, a_rec)

            season_counts[(season, home_team)] += 1
            season_counts[(season, away_team)] += 1

    return features
