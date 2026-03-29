"""
Main Orchestration Script
==========================
Runs the full pipeline end-to-end and launches the
dashboard.

Usage:
    python main.py              # run pipeline + dashboard
    python main.py --no-dash    # run pipeline only
"""

import os
import sys
import json
import argparse

# Ensure project root is on the path
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PROJECT_ROOT)

from data.generate_dataset import generate_telemetry  # noqa: E402
from preprocessing.pipeline import preprocess  # noqa: E402
from features.engineering import (  # noqa: E402
    engineer_trip_features, assign_labels
)
from models.classifier import train_models  # noqa: E402
from scoring.risk import compute_risk_scores  # noqa: E402
from analysis.trends import analyse_trends  # noqa: E402
from analysis.feedback import (  # noqa: E402
    generate_all_feedback, save_feedback
)
from explainability.insights import (  # noqa: E402
    get_feature_importance, save_importance
)

OUTPUT_DIR = os.path.join(PROJECT_ROOT, "outputs")


def run_pipeline():
    """Execute the full analytics pipeline."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # ── Step 1: Generate / load data ─────────────────────
    print("\n" + "═" * 60)
    print("  STEP 1 — Generating Synthetic Telemetry Data")
    print("═" * 60)
    raw_df = generate_telemetry()
    raw_path = os.path.join(OUTPUT_DIR, "telemetry_raw.csv")
    raw_df.to_csv(raw_path, index=False)
    print(f"  Saved {len(raw_df):,} rows → {raw_path}")

    # ── Step 2: Preprocess ───────────────────────────────
    print("\n" + "═" * 60)
    print("  STEP 2 — Preprocessing")
    print("═" * 60)
    df_clean, df_norm, scaler = preprocess(raw_df)
    clean_path = os.path.join(
        OUTPUT_DIR, "telemetry_clean.csv"
    )
    df_clean.to_csv(clean_path, index=False)

    # ── Step 3: Feature engineering ──────────────────────
    print("\n" + "═" * 60)
    print("  STEP 3 — Feature Engineering")
    print("═" * 60)
    trip_features = engineer_trip_features(df_clean)

    # ── Step 4: Label assignment ─────────────────────────
    print("\n" + "═" * 60)
    print("  STEP 4 — Behaviour Labelling")
    print("═" * 60)
    labelled = assign_labels(trip_features)

    # ── Step 5: Model training (optimized) ───────────────
    print("\n" + "═" * 60)
    print("  STEP 5 — ML Model Training & Evaluation")
    print("═" * 60)
    rf, gb, lr, all_metrics, X_test, y_test = (
        train_models(labelled, output_dir=OUTPUT_DIR)
    )

    # ── Step 6: Risk scoring ─────────────────────────────
    print("\n" + "═" * 60)
    print("  STEP 6 — Risk Scoring")
    print("═" * 60)
    scored = compute_risk_scores(labelled)

    # ── Step 7: Risk trend analysis ──────────────────────
    print("\n" + "═" * 60)
    print("  STEP 7 — Risk Trend Analysis")
    print("═" * 60)
    trended, trend_summaries = analyse_trends(scored)

    # ── Step 8: Explainability ───────────────────────────
    print("\n" + "═" * 60)
    print("  STEP 8 — Explainability & Feature Importance")
    print("═" * 60)
    importance = get_feature_importance(rf)
    save_importance(importance, output_dir=OUTPUT_DIR)

    # ── Step 9: Real-Time Driver Feedback ────────────────
    print("\n" + "═" * 60)
    print("  STEP 9 — Real-Time Driver Feedback")
    print("═" * 60)
    feedback = generate_all_feedback(trended)
    save_feedback(feedback, output_dir=OUTPUT_DIR)

    # ── Save consolidated results ────────────────────────
    trended.to_csv(
        os.path.join(OUTPUT_DIR, "trip_results.csv"),
        index=False,
    )

    with open(
        os.path.join(OUTPUT_DIR, "trend_summaries.json"),
        "w",
    ) as f:
        json.dump(trend_summaries, f, indent=2)

    print("\n" + "═" * 60)
    print("  ✅  PIPELINE COMPLETE (9 steps)")
    print("═" * 60)
    print(f"  All outputs saved to: {OUTPUT_DIR}/")
    print()
    return trended, trend_summaries


def main():
    parser = argparse.ArgumentParser(
        description="Driver Behaviour Profiling "
                    "& Risk Trend Analysis"
    )
    parser.add_argument(
        "--no-dash", action="store_true",
        help="Run pipeline only; do not launch dashboard",
    )
    args = parser.parse_args()

    run_pipeline()

    if not args.no_dash:
        print(
            "  🚀  Launching FastAPI dashboard at "
            "http://localhost:5001 …"
        )
        import uvicorn
        from dashboard.fastapi_app import create_app
        app = create_app(OUTPUT_DIR)
        uvicorn.run(app, host="127.0.0.1", port=5001)


if __name__ == "__main__":
    main()
