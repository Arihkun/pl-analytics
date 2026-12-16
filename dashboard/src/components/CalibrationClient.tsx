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

import { MODEL_LABELS } from "@/lib/bundle";
import type { CalibrationReport, ModelFamily, Outcome, Variant } from "@/types/bundle";

interface CalibrationProps {
  calibration: {
    market_benchmark: CalibrationReport;
  } & Record<ModelFamily, { raw: CalibrationReport; calibrated: CalibrationReport }>;
}

const OUTCOME_LABELS: Record<Outcome, string> = {
  H: "Home Win (H)",
  D: "Draw (D)",
  A: "Away Win (A)",
};

const MODEL_OPTIONS: ModelFamily[] = [
  "logistic_engineered",
  "lightgbm",
  "xgboost",
  "elo_logistic",
  "poisson",
  "historical_freq",
];

export function CalibrationClient({ calibration }: CalibrationProps) {
  const [selectedModel, setSelectedModel] = useState<ModelFamily>("logistic_engineered");
  const [variant, setVariant] = useState<Variant>("raw");

  const modelReport = calibration[selectedModel][variant];
  const marketReport = calibration.market_benchmark;

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-200 bg-white p-6 shadow-xs">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">Probability Calibration</h1>
          <p className="mt-1 text-sm text-slate-600">
            One-vs-rest reliability diagrams and Expected Calibration Error (ECE) across{" "}
            {modelReport.n.toLocaleString()} test fixtures.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-3">
          <label className="text-xs font-medium text-slate-600">
            Model
            <select
              aria-label="Select model"
              value={selectedModel}
              onChange={(e) => setSelectedModel(e.target.value as ModelFamily)}
              className="ml-2 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-900"
            >
              {MODEL_OPTIONS.map((fam) => (
                <option key={fam} value={fam}>
                  {MODEL_LABELS[fam]}
                </option>
              ))}
            </select>
          </label>
          <div className="flex items-center gap-1 rounded-lg border border-slate-200 bg-slate-50 p-1">
            {(["raw", "calibrated"] as const).map((v) => (
              <button
                key={v}
                type="button"
                onClick={() => setVariant(v)}
                className={`rounded-md px-3 py-1 text-xs font-medium capitalize ${
                  variant === v
                    ? "bg-slate-900 text-white"
                    : "text-slate-600 hover:text-slate-900"
                }`}
              >
                {v}
              </button>
            ))}
          </div>
        </div>
      </div>

      <section className="grid gap-4 sm:grid-cols-4">
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
          <p className="text-xs text-slate-500">Macro ECE (Model / Market)</p>
          <p className="mt-1 tabular-nums text-xl font-semibold text-slate-900">
            {modelReport.macro_ece.toFixed(4)}{" "}
            <span className="text-sm font-normal text-slate-500">
              / {marketReport.macro_ece.toFixed(4)}
            </span>
          </p>
        </div>
        {(["H", "D", "A"] as Outcome[]).map((outcome) => (
          <div key={outcome} className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
            <p className="text-xs text-slate-500">{OUTCOME_LABELS[outcome]} ECE</p>
            <p className="mt-1 tabular-nums text-xl font-semibold text-slate-900">
              {modelReport.classes[outcome].ece.toFixed(4)}{" "}
              <span className="text-sm font-normal text-slate-500">
                / {marketReport.classes[outcome].ece.toFixed(4)}
              </span>
            </p>
          </div>
        ))}
      </section>

      <section className="grid gap-6 lg:grid-cols-3">
        {(["H", "D", "A"] as Outcome[]).map((outcome) => {
          const mBins = modelReport.classes[outcome].bins;
          const mkBins = marketReport.classes[outcome].bins;
          const chartRows = mBins.map((b, i) => ({
            midpoint: Number(((b.bin_lower + b.bin_upper) / 2).toFixed(2)),
            perfect: Number(((b.bin_lower + b.bin_upper) / 2).toFixed(2)),
            model: b.observed_freq !== null ? Number(b.observed_freq.toFixed(4)) : null,
            market:
              mkBins[i]?.observed_freq !== null
                ? Number(mkBins[i].observed_freq!.toFixed(4))
                : null,
            count: b.count,
          }));

          return (
            <div
              key={outcome}
              className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs"
            >
              <h2 className="text-sm font-semibold text-slate-900">{OUTCOME_LABELS[outcome]}</h2>
              <div className="mt-3 h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={chartRows} margin={{ top: 5, right: 10, left: -15, bottom: 5 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis
                      dataKey="midpoint"
                      domain={[0, 1]}
                      tick={{ fontSize: 11, fill: "#475569" }}
                    />
                    <YAxis domain={[0, 1]} tick={{ fontSize: 11, fill: "#475569" }} />
                    <Tooltip />
                    <Legend wrapperStyle={{ fontSize: "11px" }} />
                    <Line
                      type="linear"
                      dataKey="perfect"
                      name="Perfect"
                      stroke="#cbd5e1"
                      strokeDasharray="4 4"
                      dot={false}
                    />
                    <Line
                      type="monotone"
                      dataKey="model"
                      name="Model"
                      stroke="#0f766e"
                      strokeWidth={2}
                      connectNulls
                    />
                    <Line
                      type="monotone"
                      dataKey="market"
                      name="Market"
                      stroke="#0f172a"
                      strokeWidth={1.5}
                      connectNulls
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
              <div className="mt-3 max-h-48 overflow-y-auto">
                <table className="w-full text-left text-xs tabular-nums">
                  <thead>
                    <tr className="border-b border-slate-200 text-slate-500">
                      <th className="py-1">Bin</th>
                      <th className="py-1 text-right">N</th>
                      <th className="py-1 text-right">Pred</th>
                      <th className="py-1 text-right">Obs</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {mBins
                      .filter((b) => b.count > 0)
                      .map((b) => (
                        <tr key={b.bin_lower}>
                          <td className="py-1 text-slate-600">
                            {b.bin_lower.toFixed(1)}–{b.bin_upper.toFixed(1)}
                          </td>
                          <td className="py-1 text-right text-slate-600">{b.count}</td>
                          <td className="py-1 text-right text-slate-900">
                            {b.mean_pred?.toFixed(3)}
                          </td>
                          <td className="py-1 text-right font-medium text-teal-800">
                            {b.observed_freq?.toFixed(3)}
                          </td>
                        </tr>
                      ))}
                  </tbody>
                </table>
              </div>
            </div>
          );
        })}
      </section>
    </div>
  );
}
