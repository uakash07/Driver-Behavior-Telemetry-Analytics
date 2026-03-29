"""
FastAPI Dashboard Application
=============================
Serves the interactive web dashboard and asynchronous
REST API endpoints for driver behaviour analytics and
real-time feedback.
"""

import os
import json
import logging
import pandas as pd
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.templating import Jinja2Templates

logger = logging.getLogger(__name__)


def create_app(output_dir: str = "outputs") -> FastAPI:
    app = FastAPI(
        title="Driver Behavior Profiling "
              "and Risk Trend Analysis",
        description="AI-Based Post-Drive Behavior "
                    "Profiling & Risk Analysis System",
        version="2.0.0"
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    curr_dir = os.path.dirname(__file__)
    static_dir = os.path.join(curr_dir, "static")
    template_dir = os.path.join(curr_dir, "templates")

    app.mount(
        "/static",
        StaticFiles(directory=static_dir),
        name="static",
    )
    templates = Jinja2Templates(directory=template_dir)

    # ── Load precomputed data ────────────────────────────
    def _load_json(name: str):
        path = os.path.join(output_dir, name)
        if os.path.exists(path):
            try:
                with open(path) as f:
                    return json.load(f)
            except Exception as e:
                logger.error("Error loading %s: %s", name, e)
        return {}

    def _load_csv(name: str) -> pd.DataFrame:
        path = os.path.join(output_dir, name)
        if os.path.exists(path):
            try:
                return pd.read_csv(path)
            except Exception as e:
                logger.error("Error loading %s: %s", name, e)
        return pd.DataFrame()

    # ── Routes ───────────────────────────────────────────

    @app.get("/", response_class=HTMLResponse)
    async def index(request: Request):
        return templates.TemplateResponse(
            request,
            "index.html",
        )

    @app.get("/api/drivers")
    async def api_drivers():
        df = _load_csv("trip_results.csv")
        trends = _load_json("trend_summaries.json")
        if df.empty:
            return []

        trend_map = (
            {t["driver_id"]: t for t in trends}
            if isinstance(trends, list)
            else {}
        )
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
        return drivers

    @app.get("/api/driver/{driver_id}/trips")
    async def api_driver_trips(driver_id: int):
        df = _load_csv("trip_results.csv")
        if df.empty:
            return []
        subset = df[df["driver_id"] == driver_id]
        grp = subset.sort_values(
            by="trip_id"
        )  # type: ignore[call-overload]
        cols = [
            "trip_id", "avg_speed", "max_speed",
            "speed_std", "avg_acceleration", "avg_brake",
            "avg_throttle", "avg_rpm",
            "harsh_braking_rate", "sudden_accel_rate",
            "overspeed_rate", "risk_score",
            "risk_category", "behavior_label",
            "risk_rolling_avg", "is_anomaly",
        ]
        existing = [c for c in cols if c in grp.columns]
        results = grp[existing].where(
            pd.notnull(grp[existing]), None
        )
        return results.to_dict(  # type: ignore[call-overload]
            orient="records"
        )

    @app.get("/api/driver/{driver_id}/trend")
    async def api_driver_trend(driver_id: int):
        df = _load_csv("trip_results.csv")
        trends = _load_json("trend_summaries.json")
        if df.empty:
            return {}
        subset = df[df["driver_id"] == driver_id]
        grp = subset.sort_values(
            by="trip_id"
        )  # type: ignore[call-overload]
        trend_info = next(
            (
                t for t in trends
                if t.get("driver_id") == driver_id
            ),
            {},
        )

        trip_cols = [
            "trip_id", "risk_score", "risk_rolling_avg"
        ]
        trips_grp = grp[trip_cols]
        trips_grp = trips_grp.where(
            pd.notnull(trips_grp), None
        )

        return {
            "driver_id": driver_id,
            "trips": trips_grp.to_dict(  # type: ignore[call-overload]
                orient="records"
            ),
            "summary": trend_info,
        }

    @app.get("/api/model/performance")
    async def api_model_performance_legacy():
        return _load_json("model_metrics.json")

    @app.get("/api/model-performance")
    async def api_model_performance():
        return _load_json("model_metrics.json")

    @app.get("/api/driver/{driver_id}/summary")
    async def api_driver_summary(driver_id: int):
        df = _load_csv("trip_results.csv")
        trends = _load_json("trend_summaries.json")
        if df.empty:
            return {}
        grp = df[df["driver_id"] == driver_id]
        if grp.empty:
            return {}
        last = grp.sort_values(
            "trip_id"
        ).iloc[-1]  # type: ignore[call-overload]

        t: dict = {}
        if isinstance(trends, list):
            for tr in trends:
                if tr.get("driver_id") == driver_id:
                    t = tr
                    break

        avg_risk = float(grp["risk_score"].mean())
        return {
            "driver_id": driver_id,
            "avg_risk": round(avg_risk, 2),
            "behavior_class": str(
                last.get("behavior_label", "N/A")
            ),
            "trend_slope": round(
                t.get("trend_slope", 0), 4
            ),
            "trend_direction": t.get(
                "trend_direction", "Stable"
            ),
            "total_trips": int(len(grp)),
        }

    @app.get("/api/risk-distribution")
    async def api_risk_distribution():
        df = _load_csv("trip_results.csv")
        if df.empty or "risk_category" not in df.columns:
            return {
                "Safe": 0, "Moderate": 0,
                "Risky": 0, "Critical": 0,
            }
        dist = df["risk_category"].value_counts().to_dict()
        return {str(k): int(v) for k, v in dist.items()}

    @app.get("/api/model/feature-importance")
    async def api_feature_importance():
        return _load_json("feature_importance.json")

    @app.get("/api/all-trips")
    async def api_all_trips():
        df = _load_csv("trip_results.csv")
        if df.empty:
            return []
        cols = [
            "driver_id", "trip_id", "avg_speed",
            "max_speed", "harsh_braking_rate",
            "sudden_accel_rate", "overspeed_rate",
            "risk_score", "risk_category",
            "behavior_label", "is_anomaly",
        ]
        existing = [c for c in cols if c in df.columns]
        results = df[existing].where(
            pd.notnull(df[existing]), None
        )
        return results.to_dict(  # type: ignore[call-overload]
            orient="records"
        )

    # ── Driver Feedback Endpoints ────────────────────────

    @app.get("/api/driver/{driver_id}/feedback")
    async def api_driver_feedback(driver_id: int):
        feedback = _load_json("driver_feedback.json")
        if isinstance(feedback, dict):
            feedback = []
        driver_fb = [
            f for f in feedback
            if f.get("driver_id") == driver_id
        ]
        return driver_fb

    @app.get("/api/driver/{driver_id}/latest-feedback")
    async def api_driver_latest_feedback(
        driver_id: int
    ):
        feedback = _load_json("driver_feedback.json")
        if isinstance(feedback, dict):
            feedback = []
        driver_fb = [
            f for f in feedback
            if f.get("driver_id") == driver_id
        ]
        if not driver_fb:
            return {}
        latest = max(
            driver_fb,
            key=lambda f: f.get("trip_id", 0)
        )
        return latest

    return app


if __name__ == "__main__":
    import uvicorn
    import sys
    curr_dir = os.path.dirname(__file__)
    project_root = os.path.abspath(
        os.path.join(curr_dir, "..")
    )
    sys.path.insert(0, project_root)
    output_dir_path = os.path.join(
        project_root, "outputs"
    )

    application = create_app(output_dir_path)
    uvicorn.run(
        application, host="127.0.0.1", port=5000
    )
