"""Evaluation metrics, reliability diagrams, and paired bootstrap CIs."""

from __future__ import annotations

from typing import Any

import numpy as np

from phase3_baseline import OUTCOMES, score_match


def aggregate_scores(scores: list[tuple[float, float, float, int]]) -> dict[str, Any]:
    """Aggregate per-match (rps, log_loss, brier, accuracy) tuples."""
    if not scores:
        raise ValueError("Cannot aggregate empty scores")
    arr = np.asarray(scores, dtype=np.float64)
    return {
        "n": int(arr.shape[0]),
        "rps": float(arr[:, 0].mean()),
        "log_loss": float(arr[:, 1].mean()),
        "brier": float(arr[:, 2].mean()),
        "accuracy": float(arr[:, 3].mean()),
    }


def compute_calibration(
    results: list[str],
    probabilities: list[tuple[float, float, float]],
    n_bins: int = 10,
) -> dict[str, Any]:
    """Compute one-vs-rest reliability bins, counts, and ECE for H/D/A."""
    if len(results) != len(probabilities):
        raise ValueError("Length mismatch between results and probabilities")
    if not results:
        raise ValueError("Cannot compute calibration on empty data")

    probs = np.asarray(probabilities, dtype=np.float64)
    n_samples = len(results)
    edges = np.linspace(0.0, 1.0, n_bins + 1)

    per_class: dict[str, Any] = {}
    eces: list[float] = []

    for class_idx, outcome in enumerate(OUTCOMES):
        y_bin = np.array([1.0 if r == outcome else 0.0 for r in results], dtype=np.float64)
        p_col = probs[:, class_idx]
        bins_out: list[dict[str, Any]] = []
        ece = 0.0

        for b in range(n_bins):
            lo = float(edges[b])
            hi = float(edges[b + 1])
            if b == n_bins - 1:
                mask = (p_col >= lo) & (p_col <= hi)
            else:
                mask = (p_col >= lo) & (p_col < hi)
            count = int(mask.sum())
            if count > 0:
                mean_pred = float(p_col[mask].mean())
                obs_freq = float(y_bin[mask].mean())
                ece += (count / n_samples) * abs(obs_freq - mean_pred)
            else:
                mean_pred = None
                obs_freq = None
            bins_out.append({
                "bin_lower": lo,
                "bin_upper": hi,
                "count": count,
                "mean_pred": mean_pred,
                "observed_freq": obs_freq,
            })

        per_class[outcome] = {
            "ece": float(ece),
            "bins": bins_out,
        }
        eces.append(float(ece))

    return {
        "n": n_samples,
        "n_bins": n_bins,
        "macro_ece": float(sum(eces) / len(eces)),
        "classes": per_class,
    }


def paired_bootstrap_ci(
    model_scores: list[tuple[float, float, float, int]],
    benchmark_scores: list[tuple[float, float, float, int]],
    n_replicates: int = 2000,
    seed: int = 42,
) -> dict[str, dict[str, float]]:
    """Compute paired seeded bootstrap 95% CIs for (model - benchmark) differences."""
    if len(model_scores) != len(benchmark_scores):
        raise ValueError("Model and benchmark scores must have equal length")
    n = len(model_scores)
    if n == 0:
        raise ValueError("Cannot bootstrap empty scores")

    diffs = np.asarray(model_scores, dtype=np.float64) - np.asarray(
        benchmark_scores, dtype=np.float64
    )
    rng = np.random.default_rng(seed)
    boot_means = np.empty((n_replicates, 4), dtype=np.float64)
    for rep in range(n_replicates):
        idx = rng.integers(0, n, size=n)
        boot_means[rep] = diffs[idx].mean(axis=0)

    metric_names = ("rps", "log_loss", "brier", "accuracy")
    out: dict[str, dict[str, float]] = {}
    observed_means = diffs.mean(axis=0)
    for col, name in enumerate(metric_names):
        lo, hi = np.percentile(boot_means[:, col], [2.5, 97.5])
        out[name] = {
            "mean_diff": float(observed_means[col]),
            "ci_low": float(lo),
            "ci_high": float(hi),
        }
    return out


__all__ = [
    "OUTCOMES",
    "aggregate_scores",
    "compute_calibration",
    "paired_bootstrap_ci",
    "score_match",
]
