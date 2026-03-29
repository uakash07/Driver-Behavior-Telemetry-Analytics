"""
Explainability & Feature Importance
=====================================
Extracts and ranks feature importances from trained models
and provides per-prediction explanations.
"""

import json
import os
import numpy as np
from sklearn.ensemble import RandomForestClassifier

from models.classifier import FEATURE_COLS


def get_feature_importance(model: RandomForestClassifier) -> list[dict]:
    """
    Extract feature importances from a Random Forest model.
    Returns a sorted list of {feature, importance} dicts.
    """
    importances = model.feature_importances_
    ranked = sorted(
        zip(FEATURE_COLS, importances),
        key=lambda x: x[1],
        reverse=True,
    )
    result = [
        {"feature": feat, "importance": round(float(imp), 4)}
        for feat, imp in ranked
    ]

    print("[EXPLAIN] Feature importances (Random Forest):")
    for r in result:
        bar = "█" * int(r["importance"] * 50)
        print(f"  {r['feature']:25s}  {r['importance']:.4f}  {bar}")

    return result


def explain_prediction(model: RandomForestClassifier,
                       feature_values: np.ndarray) -> dict:
    """
    Provide a simple explanation for a single prediction by
    identifying the top-3 contributing features.
    """
    pred = model.predict(feature_values.reshape(1, -1))[0]
    importances = model.feature_importances_
    contrib = importances * np.abs(feature_values)
    top_idx = np.argsort(contrib)[::-1][:3]

    explanation = {
        "predicted_class": pred,
        "top_features": [
            {
                "feature": FEATURE_COLS[i],
                "importance": round(float(importances[i]), 4),
                "value": round(float(feature_values[i]), 4),
            }
            for i in top_idx
        ],
    }
    return explanation


def save_importance(importance: list[dict], output_dir: str = "outputs"):
    """Persist feature importance to JSON."""
    os.makedirs(output_dir, exist_ok=True)
    path = os.path.join(output_dir, "feature_importance.json")
    with open(path, "w") as f:
        json.dump(importance, f, indent=2)
    print(f"[EXPLAIN] Saved → {path}")
