export type Outcome = "H" | "D" | "A";
export type Variant = "raw" | "calibrated";
export type ModelFamily =
  | "historical_freq"
  | "elo_logistic"
  | "poisson"
  | "logistic_engineered"
  | "lightgbm"
  | "xgboost";

export interface MetricSet {
  n: number;
  rps: number;
  log_loss: number;
  brier: number;
  accuracy: number;
}

export interface ModelEvalEntry {
  params?: Record<string, number | string>;
  temperatures?: Record<string, number>;
  raw: {
    by_season: Record<string, MetricSet>;
    overall: MetricSet;
  };
  calibrated: {
    by_season: Record<string, MetricSet>;
    overall: MetricSet;
  };
}

export interface MarketEvalEntry {
  by_season: Record<string, MetricSet>;
  overall: MetricSet;
}

export interface BootstrapDiff {
  mean_diff: number;
  ci_low: number;
  ci_high: number;
}

export interface BootstrapModelEntry {
  raw_vs_market: Record<"rps" | "log_loss" | "brier" | "accuracy", BootstrapDiff>;
  calibrated_vs_market: Record<"rps" | "log_loss" | "brier" | "accuracy", BootstrapDiff>;
}

export interface CalibrationBin {
  bin_lower: number;
  bin_upper: number;
  count: number;
  mean_pred: number | null;
  observed_freq: number | null;
}

export interface CalibrationReport {
  n: number;
  n_bins: number;
  macro_ece: number;
  classes: Record<
    Outcome,
    {
      ece: number;
      bins: CalibrationBin[];
    }
  >;
}

export interface MatchPredictionRecord {
  fixture_id: string;
  season: string;
  match_date: string;
  home_team: string;
  away_team: string;
  home_goals: number;
  away_goals: number;
  result: Outcome;
  market: [number, number, number];
  models: Record<
    ModelFamily,
    {
      raw: [number, number, number];
      cal: [number, number, number];
    }
  >;
}

export interface TeamTrajectoryPoint {
  fixture_id: string;
  season: string;
  match_date: string;
  opponent: string;
  venue: "H" | "A";
  result: "W" | "D" | "L";
  goals_for: number;
  goals_against: number;
  elo: number;
  roll5_points: number | null;
  roll5_goals_for: number | null;
  roll5_goals_against: number | null;
  roll10_points: number | null;
}

export interface DashboardBundle {
  schema_version: string;
  metadata: {
    test_seasons: string[];
    n_test_fixtures: number;
    n_total_fixtures: number;
    n_teams: number;
    elo_parameters: {
      k_factor: number;
      home_advantage: number;
      season_retention: number;
    };
    headline_model: {
      family: ModelFamily;
      variant: Variant;
      params: Record<string, number>;
      dev_rps: number;
    };
    shuffled_label_sanity: {
      family: string;
      seed: number;
      metrics: MetricSet;
      baseline_dev_rps: number;
    };
    odds_source: string;
  };
  development_selection: {
    validation_seasons: string[];
    selected_models: Record<
      ModelFamily,
      {
        params: Record<string, number>;
        raw: MetricSet;
        calibrated: MetricSet;
      }
    >;
  };
  evaluation: {
    market_benchmark: MarketEvalEntry;
  } & Record<ModelFamily, ModelEvalEntry>;
  bootstrap_cis: Record<ModelFamily, BootstrapModelEntry>;
  calibration: {
    market_benchmark: CalibrationReport;
  } & Record<ModelFamily, { raw: CalibrationReport; calibrated: CalibrationReport }>;
  matches: MatchPredictionRecord[];
  teams: string[];
  team_trajectories: Record<string, TeamTrajectoryPoint[]>;
}
