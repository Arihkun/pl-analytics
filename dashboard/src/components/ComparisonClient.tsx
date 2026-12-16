"use client";

import { useState } from "react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { MODEL_LABELS, SEASON_LABELS } from "@/lib/bundle";
import type {
  BootstrapModelEntry,
  MarketEvalEntry,
  ModelEvalEntry,
  ModelFamily,
  Variant,
} from "@/types/bundle";

interface ComparisonProps {
  testSeasons: string[];
  headlineFamily: ModelFamily;
  headlineVariant: Variant;
  evaluation: {
    market_benchmark: MarketEvalEntry;
  } & Record<ModelFamily, ModelEvalEntry>;
  bootstrapCis: Record<ModelFamily, BootstrapModelEntry>;
}

const FAMILIES: ModelFamily[] = [
  "logistic_engineered",
  "lightgbm",
  "xgboost",
  "elo_logistic",
  "poisson",
  "historical_freq",
];

const LINE_COLORS: Record<string, string> = {
  market_benchmark: "#0f172a",
  logistic_engineered: "#0f766e",
  lightgbm: "#2563eb",
  xgboost: "#7c3aed",
  elo_logistic: "#d97706",
  poisson: "#dc2626",
  historical_freq: "#94a3b8",
};

export function ComparisonClient({
  testSeasons,
  headlineFamily,
  headlineVariant,
  evaluation,
  bootstrapCis,
}: ComparisonProps) {
  const [variant, setVariant] = useState<Variant>("raw");

  const chartData = testSeasons.map((season) => {
    const row: Record<string, string | number> = {
      season: SEASON_LABELS[season] ?? season,
      market_benchmark: Number(evaluation.market_benchmark.by_season[season].rps.toFixed(6)),
    };
    for (const fam of FAMILIES) {
      row[fam] = Number(evaluation[fam][variant].by_season[season].rps.toFixed(6));
    }
    return row;
  });

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-200 bg-white p-6 shadow-xs">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">Model Comparison</h1>
          <p className="mt-1 text-sm text-slate-600">
            All six model families evaluated walk-forward across 2022/23–2025/26 (N=1,520).
            Frozen headline:{" "}
            <strong className="text-slate-900">
              {MODEL_LABELS[headlineFamily]} ({headlineVariant})
            </strong>
            .
          </p>
        </div>
        <div className="flex items-center gap-1 rounded-lg border border-slate-200 bg-slate-50 p-1">
          {(["raw", "calibrated"] as const).map((v) => (
            <button
              key={v}
              type="button"
              onClick={() => setVariant(v)}
              className={`rounded-md px-3 py-1.5 text-xs font-medium capitalize transition-colors ${
                variant === v
                  ? "bg-slate-900 text-white"
                  : "text-slate-600 hover:text-slate-900"
              }`}
            >
              {v === "raw" ? "Raw Probabilities" : "Temperature Calibrated"}
            </button>
          ))}
        </div>
      </div>

      <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-xs">
        <h2 className="text-base font-semibold text-slate-900">
          Overall Test Performance ({variant === "raw" ? "Raw" : "Temperature-Calibrated"})
        </h2>
        <div className="mt-4 overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-slate-200 text-xs uppercase tracking-wider text-slate-500">
                <th className="py-2.5 pr-4">Model</th>
                <th className="py-2.5 pr-4 text-right">RPS</th>
                <th className="py-2.5 pr-4 text-right">RPS vs Market (95% CI)</th>
                <th className="py-2.5 pr-4 text-right">Log Loss</th>
                <th className="py-2.5 pr-4 text-right">Brier</th>
                <th className="py-2.5 text-right">Accuracy</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 tabular-nums">
              <tr className="bg-slate-50/70 font-medium">
                <td className="py-2.5 pr-4 text-slate-900">
                  {MODEL_LABELS.market_benchmark}
                </td>
                <td className="py-2.5 pr-4 text-right text-slate-900">
                  {evaluation.market_benchmark.overall.rps.toFixed(6)}
                </td>
                <td className="py-2.5 pr-4 text-right text-slate-500">Reference (0.000000)</td>
                <td className="py-2.5 pr-4 text-right text-slate-900">
                  {evaluation.market_benchmark.overall.log_loss.toFixed(6)}
                </td>
                <td className="py-2.5 pr-4 text-right text-slate-900">
                  {evaluation.market_benchmark.overall.brier.toFixed(6)}
                </td>
                <td className="py-2.5 text-right text-slate-900">
                  {(evaluation.market_benchmark.overall.accuracy * 100).toFixed(2)}%
                </td>
              </tr>
              {FAMILIES.map((fam) => {
                const overall = evaluation[fam][variant].overall;
                const diff =
                  bootstrapCis[fam][
                    variant === "raw" ? "raw_vs_market" : "calibrated_vs_market"
                  ].rps;
                const isHeadline = fam === headlineFamily && variant === headlineVariant;
                return (
                  <tr key={fam} className="hover:bg-slate-50">
                    <td className="py-2.5 pr-4 font-medium text-slate-900">
                      {MODEL_LABELS[fam]}
                      {isHeadline && (
                        <span className="ml-2 rounded bg-teal-50 px-1.5 py-0.5 text-[10px] font-semibold text-teal-800">
                          HEADLINE
                        </span>
                      )}
                    </td>
                    <td className="py-2.5 pr-4 text-right font-medium text-slate-900">
                      {overall.rps.toFixed(6)}
                    </td>
                    <td className="py-2.5 pr-4 text-right text-xs text-slate-600">
                      +{diff.mean_diff.toFixed(6)} [{diff.ci_low.toFixed(6)},{" "}
                      {diff.ci_high.toFixed(6)}]
                    </td>
                    <td className="py-2.5 pr-4 text-right text-slate-700">
                      {overall.log_loss.toFixed(6)}
                    </td>
                    <td className="py-2.5 pr-4 text-right text-slate-700">
                      {overall.brier.toFixed(6)}
                    </td>
                    <td className="py-2.5 text-right text-slate-700">
                      {(overall.accuracy * 100).toFixed(2)}%
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>

      <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-xs">
        <h2 className="text-base font-semibold text-slate-900">
          Ranked Probability Score by Test Season ({variant})
        </h2>
        <p className="mt-1 text-xs text-slate-500">
          Lower RPS indicates better calibrated ordinal probability forecasts across Home / Draw / Away.
        </p>
        <div className="mt-4 h-80 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={chartData} margin={{ top: 10, right: 20, left: 0, bottom: 5 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="season" tick={{ fontSize: 12, fill: "#475569" }} />
              <YAxis
                domain={[0.18, 0.25]}
                tick={{ fontSize: 12, fill: "#475569" }}
                tickFormatter={(v: number) => v.toFixed(3)}
              />
              <Tooltip
                formatter={(value: number, name: string) => [
                  value.toFixed(6),
                  MODEL_LABELS[name as ModelFamily | "market_benchmark"] ?? name,
                ]}
              />
              <Legend
                formatter={(value: string) =>
                  MODEL_LABELS[value as ModelFamily | "market_benchmark"] ?? value
                }
              />
              <Line
                type="monotone"
                dataKey="market_benchmark"
                stroke={LINE_COLORS.market_benchmark}
                strokeWidth={2.5}
                dot={{ r: 4 }}
              />
              {FAMILIES.map((fam) => (
                <Line
                  key={fam}
                  type="monotone"
                  dataKey={fam}
                  stroke={LINE_COLORS[fam]}
                  strokeWidth={fam === headlineFamily ? 2.5 : 1.5}
                  dot={{ r: 3 }}
                />
              ))}
            </LineChart>
          </ResponsiveContainer>
        </div>
      </section>
    </div>
  );
}
