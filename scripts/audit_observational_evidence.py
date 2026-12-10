"""Audit frozen catalogues under alternative evidence masks (no model fitting).

Run from the repository root:
    PYTHONPATH=. python scripts/audit_observational_evidence.py
The historical benchmarks and catalogue files are never overwritten.
"""
from __future__ import annotations

from collections import Counter
from functools import lru_cache
import json
from pathlib import Path

import numpy as np

from src.controller.real_data_loader import RealDataLoader
from src.model.dtos import OBSERVABLE_NODES, VALID_STATES
from src.model.transient_model import TransientModel
from scripts.calibration import compute_top_label_calibration

TARGET = "Tipo_Transitorio"
CLASSES = VALID_STATES[TARGET]
PHOTOMETRY = {"Color_Observado", "Magnitud_Aparente"}
TEMPORAL = "Forma_Curva_Luz"
MASKS = {
    "original": set(OBSERVABLE_NODES),
    "photometry_and_temporal_only": PHOTOMETRY | {TEMPORAL},
    "photometry_only": PHOTOMETRY,
    "without_temporal": set(OBSERVABLE_NODES) - {TEMPORAL},
    "without_magnitude": set(OBSERVABLE_NODES) - {"Magnitud_Aparente"},
    "without_color": set(OBSERVABLE_NODES) - {"Color_Observado"},
    "without_xray": set(OBSERVABLE_NODES) - {"Emision_RayosX"},
}


def evaluate(records, posterior, allowed):
    """Use exactly the same labelled objects; omit only disallowed evidence."""
    matrix = np.zeros((len(CLASSES), len(CLASSES)), dtype=int)
    observed = []
    confidences, correct, brier = [], [], []
    for record in records:
        evidence = {k: v for k, v in record.alert.to_evidence_dict().items() if k in allowed}
        p = posterior(tuple(sorted(evidence.items())))
        predicted = max(CLASSES, key=p.__getitem__)
        truth = record.true_class
        matrix[CLASSES.index(truth), CLASSES.index(predicted)] += 1
        observed.append(len(evidence))
        confidences.append(p[predicted])
        correct.append(predicted == truth)
        brier.append(sum((p[c] - float(c == truth)) ** 2 for c in CLASSES))
    support = matrix.sum(axis=1)
    predicted_count = matrix.sum(axis=0)
    tp = matrix.diagonal()
    recall = np.divide(tp, support, out=np.zeros(len(CLASSES)), where=support != 0)
    f1 = np.divide(2 * tp, support + predicted_count, out=np.zeros(len(CLASSES)), where=(support + predicted_count) != 0)
    calibration = compute_top_label_calibration(confidences, correct)
    return {
        "n": len(records),
        "mean_observed": float(np.mean(observed)),
        "accuracy": float(np.mean(correct)),
        "macro_f1": float(np.mean(f1)),
        "multiclass_brier_score": float(np.mean(brier)),
        "ece": calibration["expected_calibration_error"],
        "recall_by_class": {c: float(recall[i]) for i, c in enumerate(CLASSES)},
        "confusion_matrix": matrix.tolist(),
    }


def audit_catalogue(path, allow_missing, posterior):
    records = RealDataLoader(config_path="config.json").load_dataset_csv(
        path, drop_invalid=False, allow_missing_sensors=allow_missing
    )
    if not records or any(r.true_class not in CLASSES for r in records):
        raise ValueError(f"Missing or invalid labels in {path}")
    if len({r.object_id for r in records}) != len(records):
        raise ValueError(f"Duplicate IDs in {path}")
    coverage = {}
    for cls in CLASSES:
        group = [r for r in records if r.true_class == cls]
        if not group:
            raise ValueError(f"Missing class {cls} in {path}")
        counts = Counter(k for r in group for k in r.alert.to_evidence_dict())
        coverage[cls] = {
            "n": len(group),
            "observed_counts": {k: counts[k] for k in OBSERVABLE_NODES},
            "mean_observed": sum(counts.values()) / len(group),
        }
    # Group original variable-star predictions by their discretized evidence.
    patterns = Counter(
        tuple(sorted(r.alert.to_evidence_dict().items()))
        for r in records if r.true_class == "Variable_Estelar"
    )
    grouped = []
    for evidence, count in sorted(patterns.items(), key=lambda item: (-item[1], item[0])):
        p = posterior(evidence)
        grouped.append({"evidence": dict(evidence), "n": count,
                        "prediction": max(CLASSES, key=p.__getitem__), "posterior": p})
    return {
        "coverage_by_class": coverage,
        "scenarios": {name: evaluate(records, posterior, allowed) for name, allowed in MASKS.items()},
        "variable_star_patterns": grouped,
    }


def run():
    model = TransientModel()

    @lru_cache(maxsize=None)
    def posterior(evidence):
        return model._consultar_nodo(TARGET, dict(evidence))

    return {
        "scope": "Exploratory evidence masking; unchanged CPTs and frozen catalogues. No new measurements or independent validation.",
        "classes": CLASSES,
        "masks": {k: sorted(v) for k, v in MASKS.items()},
        "synthetic": audit_catalogue(Path("data/validation_set.csv"), False, posterior),
        "real": audit_catalogue(Path("data/real_ztf_catalog.csv"), True, posterior),
    }


if __name__ == "__main__":
    report = run()
    output = Path("reports/evidence_audit.json")
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for catalogue in ("synthetic", "real"):
        print(f"\n{catalogue.upper()}")
        for name, result in report[catalogue]["scenarios"].items():
            print(f"{name:32} accuracy={result['accuracy']:.4f} "
                  f"macro_f1={result['macro_f1']:.4f} "
                  f"variable_recall={result['recall_by_class']['Variable_Estelar']:.4f} "
                  f"ECE={result['ece']:.4f}")
    print(f"\nReport: {output}")
