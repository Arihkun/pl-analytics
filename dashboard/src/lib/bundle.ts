import type {
  MatchPredictionRecord,
  ModelFamily,
  Outcome,
  TeamTrajectoryPoint,
} from "@/types/bundle";

export const MODEL_LABELS: Record<ModelFamily | "market_benchmark", string> = {
  market_benchmark: "Market Benchmark (Avg Closing)",
  logistic_engineered: "Logistic Regression (Engineered)",
  lightgbm: "LightGBM (Gradient Boosting)",
  xgboost: "XGBoost (Gradient Boosting)",
  elo_logistic: "Elo + Logistic",
  poisson: "Poisson Goals (Attack/Defence)",
  historical_freq: "Historical Frequency (Naive)",
};

export const SEASON_LABELS: Record<string, string> = {
  "2223": "2022/23",
  "2324": "2023/24",
  "2425": "2024/25",
  "2526": "2025/26",
};

export function formatTeamName(teamKey: string): string {
  return teamKey
    .split("_")
    .map((word) => (word.length > 0 ? word[0].toUpperCase() + word.slice(1) : ""))
    .join(" ");
}

export function formatSeasonCode(code: string): string {
  if (code.length === 4) {
    return `20${code.slice(0, 2)}/${code.slice(2, 4)}`;
  }
  return code;
}

export function computeMatchRps(
  probs: readonly [number, number, number],
  result: Outcome
): number {
  const [pH, pD] = probs;
  const aH = result === "H" ? 1 : 0;
  const aD = result === "D" ? 1 : 0;
  return ((pH - aH) ** 2 + (pH + pD - aH - aD) ** 2) / 2;
}

export function filterMatches(
  matches: MatchPredictionRecord[],
  filters: {
    season?: string;
    team?: string;
    result?: Outcome | "ALL";
  }
): MatchPredictionRecord[] {
  return matches.filter((m) => {
    if (filters.season && filters.season !== "ALL" && m.season !== filters.season) {
      return false;
    }
    if (
      filters.team &&
      filters.team !== "ALL" &&
      m.home_team !== filters.team &&
      m.away_team !== filters.team
    ) {
      return false;
    }
    if (filters.result && filters.result !== "ALL" && m.result !== filters.result) {
      return false;
    }
    return true;
  });
}

export function filterTeamTrajectory(
  points: TeamTrajectoryPoint[],
  seasonFilter: string = "ALL"
): TeamTrajectoryPoint[] {
  if (seasonFilter === "ALL") {
    return points;
  }
  return points.filter((p) => p.season === seasonFilter);
}
