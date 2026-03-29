"""
Flask Dashboard Application
=============================
Serves the interactive web dashboard and REST API endpoints
for driver behaviour analytics and real-time feedback.
"""

import os
import json
import pandas as pd
from flask import Flask, render_template, jsonify


def create_app(output_dir: str = "outputs") -> Flask:
    app = Flask(__name__,
                static_folder="static",
                template_folder="templates")

    # ── Load precomputed data ────────────────────────────────
    def _load_json(name: str):
        path = os.path.join(output_dir, name)
        if os.path.exists(path):
            with open(path) as f:
                return json.load(f)
        return {}

    def _load_csv(name: str) -> pd.DataFrame:
        path = os.path.join(output_dir, name)
        if os.path.exists(path):
            return pd.read_csv(path)
        return pd.DataFrame()

    # ── Routes ───────────────────────────────────────────────

    @app.route("/")
    def index():
        return render_template("index.html")

    @app.route("/api/drivers")
    def api_drivers():
        df = _load_csv("trip_results.csv")
        trends = _load_json("trend_summaries.json")
        if df.empty:
            return jsonify([])

        trend_map = {
            t["driver_id"]: t for t in trends
        }
        drivers = []
        for did, grp in df.groupby("driver_id"):
            last = grp.sort_values("trip_id").iloc[-1]
            t = trend_map.get(int(str(did)), {})
            avg_risk = float(
                grp["risk_score"].mean()
            )
            drivers.append({
                "driver_id": int(str(did)),
                "total_trips": int(len(grp)),
                "avg_risk_score": round(avg_risk, 2),
                "latest_risk_score": round(
                    float(last["risk_score"]), 2
                ),
                "latest_behavior": str(
                    last.get("behavior_label", "N/A")
                ),
                "latest_risk_category": str(
                    last.get("risk_category", "N/A")
                ),
                "trend_direction": t.get(
                    "trend_direction", "N/A"
                ),
                "trend_slope": t.get("trend_slope", 0),
            })
        return jsonify(drivers)

    @app.route("/api/driver/<int:driver_id>/trips")
    def api_driver_trips(driver_id):
        df = _load_csv("trip_results.csv")
        if df.empty:
            return jsonify([])
        grp = df[
            df["driver_id"] == driver_id
        ].sort_values(by="trip_id")
        cols = [
            "trip_id", "avg_speed", "max_speed",
            "speed_std",
            "harsh_braking_rate",
            "sudden_accel_rate", "overspeed_rate",
            "risk_score", "risk_category",
            "behavior_label", "risk_rolling_avg",
        ]
        existing = [c for c in cols if c in grp.columns]
        return jsonify(
            grp[existing].to_dict(orient="records")
        )

    @app.route("/api/driver/<int:driver_id>/trend")
    def api_driver_trend(driver_id):
        df = _load_csv("trip_results.csv")
        trends = _load_json("trend_summaries.json")
        if df.empty:
            return jsonify({})
        grp = df[
            df["driver_id"] == driver_id
        ].sort_values(by="trip_id")
        trend_info = next(
            (
                t for t in trends
                if t["driver_id"] == driver_id
            ),
            {},
        )
        trip_cols = [
            "trip_id", "risk_score", "risk_rolling_avg"
        ]
        return jsonify({
            "driver_id": driver_id,
            "trips": grp[trip_cols].to_dict(
                orient="records"
            ),
            "summary": trend_info,
        })

    @app.route("/api/model/performance")
    def api_model_performance():
        return jsonify(_load_json("model_metrics.json"))

    @app.route("/api/model/feature-importance")
    def api_feature_importance():
        return jsonify(
            _load_json("feature_importance.json")
        )

    @app.route("/api/all-trips")
    def api_all_trips():
        df = _load_csv("trip_results.csv")
        if df.empty:
            return jsonify([])
        cols = [
            "driver_id", "trip_id", "avg_speed",
            "max_speed",
            "harsh_braking_rate",
            "sudden_accel_rate", "overspeed_rate",
            "risk_score", "risk_category",
            "behavior_label",
        ]
        existing = [c for c in cols if c in df.columns]
        return jsonify(
            df[existing].to_dict(orient="records")
        )

    # ── Driver Feedback Endpoints ────────────────────────────

    @app.route("/api/driver/<int:driver_id>/feedback")
    def api_driver_feedback(driver_id):
        """Return all trip feedback for a driver."""
        feedback = _load_json("driver_feedback.json")
        if isinstance(feedback, dict):
            feedback = []
        driver_fb = [
            f for f in feedback
            if f.get("driver_id") == driver_id
        ]
        return jsonify(driver_fb)

    @app.route(
        "/api/driver/<int:driver_id>/latest-feedback"
    )
    def api_driver_latest_feedback(driver_id):
        """Return feedback for the most recent trip."""
        feedback = _load_json("driver_feedback.json")
        if isinstance(feedback, dict):
            feedback = []
        driver_fb = [
            f for f in feedback
            if f.get("driver_id") == driver_id
        ]
        if not driver_fb:
            return jsonify({})
        latest = max(
            driver_fb,
            key=lambda f: f.get("trip_id", 0)
        )
        return jsonify(latest)

    return app


if __name__ == "__main__":
    import sys
    curr_dir = os.path.dirname(__file__)
    project_root = os.path.abspath(
        os.path.join(curr_dir, "..")
    )
    sys.path.insert(0, project_root)
    output_dir_path = os.path.join(
        project_root, "outputs"
    )
    app = create_app(output_dir_path)
    app.run(debug=True, port=5000)
