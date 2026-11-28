"""Top-label calibration diagnostics for the frozen RAIN benchmarks."""

from pathlib import Path
from typing import Any

import numpy as np


def compute_top_label_calibration(
    confidences: list[float], correctness: list[bool], n_bins: int = 10
) -> dict[str, Any]:
    """Compare MAP confidence with empirical accuracy in equal-width bins."""
    p = np.asarray(confidences, dtype=float)
    correct = np.asarray(correctness)
    if n_bins < 1:
        raise ValueError("n_bins must be positive.")
    if p.ndim != 1 or correct.shape != p.shape or not p.size:
        raise ValueError("Expected non-empty, aligned one-dimensional inputs.")
    if not np.all(np.isfinite(p)) or np.any((p < 0) | (p > 1)):
        raise ValueError("Confidences must be finite probabilities.")
    if not np.all(np.isin(correct, [False, True])):
        raise ValueError("Correctness must contain binary indicators.")
    correct = correct.astype(float)
    edges = np.arange(n_bins + 1, dtype=float) / n_bins
    # Left-closed, right-open bins, with probability 1 included in the last bin.
    indices = np.searchsorted(edges[1:-1], p, side="right")
    bins = []
    ece = 0.0
    for i in range(n_bins):
        mask = indices == i
        count = int(mask.sum())
        confidence = float(p[mask].mean()) if count else None
        accuracy = float(correct[mask].mean()) if count else None
        if count:
            ece += count / p.size * abs(confidence - accuracy)
        bins.append({
            "lower": float(edges[i]),
            "upper": float(edges[i + 1]),
            "count": count,
            "mean_confidence": confidence,
            "accuracy": accuracy,
        })
    mean_confidence = float(p.mean())
    accuracy = float(correct.mean())
    return {
        "n_evaluated": int(p.size),
        "n_bins": n_bins,
        "mean_confidence": mean_confidence,
        "accuracy": accuracy,
        "confidence_minus_accuracy": mean_confidence - accuracy,
        "expected_calibration_error": float(ece),
        "bins": bins,
    }


def plot_top_label_calibration(report: dict[str, Any], output_path: Path, label: str) -> None:
    """Show observed reliability and the sample count behind each bin."""
    import matplotlib.pyplot as plt

    bins = report["bins"]
    occupied = [b for b in bins if b["count"]]
    fig, (ax, counts_ax) = plt.subplots(
        2, 1, figsize=(7, 7), sharex=True, gridspec_kw={"height_ratios": [3, 1]}
    )
    ax.plot([0, 1], [0, 1], "--", color="0.5", label="Perfect calibration")
    ax.scatter(
        [b["mean_confidence"] for b in occupied],
        [b["accuracy"] for b in occupied],
        label="Observed accuracy", zorder=3,
    )
    ax.set(xlim=(0, 1), ylim=(0, 1.03), ylabel="Empirical accuracy")
    ax.set_title(f"{label} | n={report['n_evaluated']} | ECE={report['expected_calibration_error']:.3f}")
    ax.legend(loc="upper left")
    ax.grid(alpha=0.2)
    counts_ax.bar(
        [b["lower"] for b in bins], [b["count"] for b in bins],
        width=0.95 / report["n_bins"], align="edge",
    )
    counts_ax.set(xlabel="MAP confidence", ylabel="Objects")
    counts_ax.set_xticks(np.linspace(0, 1, 6))
    fig.tight_layout()
    fig.savefig(output_path, dpi=180)
    plt.close(fig)
