"""
ML Classification Models — Optimized
======================================
Trains Random Forest (tuned), Gradient Boosting,
and Logistic Regression classifiers with
cross-validation and hyperparameter optimisation.
"""

import os
import json
import joblib
import pandas as pd
from sklearn.model_selection import (
    train_test_split,
    StratifiedKFold,
    cross_val_score,
    GridSearchCV,
)
from sklearn.ensemble import (
    RandomForestClassifier,
    GradientBoostingClassifier,
    IsolationForest,
)
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    classification_report,
    confusion_matrix,
)

FEATURE_COLS = [
    "avg_speed", "max_speed", "speed_std",
    "avg_acceleration", "avg_brake",
    "avg_throttle", "avg_rpm",
    "harsh_braking_rate", "sudden_accel_rate",
    "overspeed_rate",
]

LABEL_COL = "behavior_label"


def _evaluate(name: str, model, X_test, y_test) -> dict:
    """Evaluate a trained model and return metrics."""
    y_pred = model.predict(X_test)
    acc = accuracy_score(y_test, y_pred)
    prec = float(precision_score(
        y_test, y_pred,
        average="weighted",
        zero_division=0,  # type: ignore[arg-type]
    ))
    rec = float(recall_score(
        y_test, y_pred,
        average="weighted",
        zero_division=0,  # type: ignore[arg-type]
    ))
    report = classification_report(
        y_test, y_pred, output_dict=True
    )
    cm = confusion_matrix(y_test, y_pred).tolist()
    labels = sorted(list(set(y_test) | set(y_pred)))

    print(f"\n{'=' * 50}")
    print(f"  {name}")
    print(f"{'=' * 50}")
    print(f"  Accuracy: {acc:.4f}")
    print(classification_report(y_test, y_pred))

    return {
        "model_name": name,
        "accuracy": round(acc, 4),
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "classification_report": report,
        "confusion_matrix": cm,
        "labels": labels,
    }


def _cross_validate(
    name: str, model, X, y, cv
) -> dict:
    """Run stratified cross-validation."""
    scores = cross_val_score(
        model, X, y, cv=cv, scoring="accuracy"
    )
    result = {
        "cv_mean_accuracy": round(
            float(scores.mean()), 4
        ),
        "cv_std_accuracy": round(
            float(scores.std()), 4
        ),
        "cv_fold_scores": [
            round(float(s), 4) for s in scores
        ],
    }
    print(
        f"  [{name}] CV Accuracy: "
        f"{result['cv_mean_accuracy']:.4f} "
        f"(± {result['cv_std_accuracy']:.4f})"
    )
    return result


def train_models(
    df: pd.DataFrame, output_dir: str = "outputs"
):
    """
    Train and evaluate all models with
    cross-validation and tuning.
    Returns (best_rf, gb, lr, all_metrics,
             X_test, y_test).
    """
    os.makedirs(output_dir, exist_ok=True)

    X = df[FEATURE_COLS].values
    y = df[LABEL_COL].values

    print("\n  👽 Running Anomaly Detection "
          "(Isolation Forest)...")
    iso = IsolationForest(
        contamination=0.05,  # type: ignore[arg-type]
        random_state=42,
    )
    df["is_anomaly"] = iso.fit_predict(X).tolist()

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2,
        random_state=42, stratify=y,
    )

    cv = StratifiedKFold(
        n_splits=5, shuffle=True, random_state=42
    )

    # ─── 1) Random Forest with GridSearchCV ──────────────
    print("\n  🔧 Tuning Random Forest "
          "with GridSearchCV...")
    rf_param_grid = {
        "n_estimators": [50, 100, 200],
        "max_depth": [None, 5, 10, 15],
        "min_samples_split": [2, 4, 6],
    }
    rf_search = GridSearchCV(
        RandomForestClassifier(
            random_state=42, n_jobs=-1
        ),
        rf_param_grid,
        cv=cv,
        scoring="accuracy",
        n_jobs=-1,
    )
    rf_search.fit(X_train, y_train)
    best_rf = rf_search.best_estimator_
    print(f"  Best RF params: {rf_search.best_params_}")

    rf_metrics = _evaluate(
        "Random Forest (Tuned)",
        best_rf, X_test, y_test,
    )
    rf_cv = _cross_validate(
        "Random Forest", best_rf, X, y, cv
    )
    rf_metrics.update(rf_cv)
    rf_metrics["best_params"] = rf_search.best_params_

    # ─── 2) Gradient Boosting Classifier ─────────────────
    print("\n  🌲 Training Gradient Boosting "
          "Classifier...")
    gb = GradientBoostingClassifier(
        n_estimators=150,
        learning_rate=0.1,
        max_depth=4,
        random_state=42,
    )
    gb.fit(X_train, y_train)
    gb_metrics = _evaluate(
        "Gradient Boosting", gb, X_test, y_test
    )
    gb_cv = _cross_validate(
        "Gradient Boosting", gb, X, y, cv
    )
    gb_metrics.update(gb_cv)

    # ─── 3) Logistic Regression (scaled pipeline) ────────
    print("\n  📈 Training Logistic Regression "
          "(scaled)...")
    lr_pipe = Pipeline([
        ("scaler", StandardScaler()),
        ("lr", LogisticRegression(
            max_iter=5000, random_state=42
        )),
    ])
    lr_pipe.fit(X_train, y_train)
    lr_metrics = _evaluate(
        "Logistic Regression",
        lr_pipe, X_test, y_test,
    )
    lr_cv = _cross_validate(
        "Logistic Regression", lr_pipe, X, y, cv
    )
    lr_metrics.update(lr_cv)

    # ─── Persist models ─────────────────────────────────
    joblib.dump(
        best_rf,
        os.path.join(output_dir, "random_forest.joblib"),
    )
    joblib.dump(
        gb,
        os.path.join(
            output_dir, "gradient_boosting.joblib"
        ),
    )
    lr_path = os.path.join(
        output_dir, "logistic_regression.joblib"
    )
    joblib.dump(lr_pipe, lr_path)

    # ─── Persist metrics ─────────────────────────────────
    metrics = {
        "random_forest": rf_metrics,
        "gradient_boosting": gb_metrics,
        "logistic_regression": lr_metrics,
    }
    metrics_path = os.path.join(
        output_dir, "model_metrics.json"
    )
    with open(metrics_path, "w") as f:
        json.dump(metrics, f, indent=2, default=str)

    print(
        f"\n[MODELS] Saved 3 models & "
        f"metrics → {output_dir}/"
    )
    return best_rf, gb, lr_pipe, metrics, X_test, y_test
