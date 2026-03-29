"""
Real-Time Driver Feedback Engine
=================================
Generates actionable, per-trip coaching feedback that tells drivers
exactly what they did wrong and how to improve.
"""

import json
import os
import pandas as pd


# ── Safe-driving thresholds ──────────────────────────────────
THRESHOLDS = {
    "harsh_braking_rate": {
        "warn": 0.10,
        "critical": 0.25,
        "label": "Harsh Braking",
    },
    "sudden_accel_rate": {
        "warn": 0.10,
        "critical": 0.30,
        "label": "Sudden Acceleration",
    },
    "overspeed_rate": {
        "warn": 0.05,
        "critical": 0.20,
        "label": "Overspeeding",
    },
    "avg_speed": {
        "warn": 90,
        "critical": 110,
        "label": "Average Speed",
    },
    "max_speed": {
        "warn": 130,
        "critical": 160,
        "label": "Peak Speed",
    },
    "speed_std": {
        "warn": 25,
        "critical": 35,
        "label": "Speed Variability",
    },
}

# ── Human-readable coaching tips per metric ──────────────────
COACHING_TIPS: dict[str, list[str]] = {
    "harsh_braking_rate": [
        "Maintain more following distance to reduce "
        "emergency braking.",
        "Anticipate traffic slowdowns by observing "
        "brake lights ahead.",
        "Coast gradually before intersections rather "
        "than braking hard.",
    ],
    "sudden_accel_rate": [
        "Apply throttle smoothly when accelerating "
        "from stops.",
        "Avoid rapid pedal inputs — gradual "
        "acceleration saves fuel and reduces risk.",
        "Use cruise control on highways to maintain "
        "steady speed.",
    ],
    "overspeed_rate": [
        "Stay within posted speed limits — every "
        "10 km/h over doubles crash risk.",
        "Use speed-limit alerts if your vehicle "
        "supports them.",
        "Plan departures earlier so you don't feel "
        "rushed on the road.",
    ],
    "avg_speed": [
        "Your average speed is higher than "
        "recommended safe limits.",
        "Reduce cruising speed — aerodynamic drag "
        "increases as the square of speed.",
    ],
    "max_speed": [
        "Your peak speed reached dangerous levels "
        "on this trip.",
        "Avoid exceeding 130 km/h — stopping "
        "distance increases dramatically.",
    ],
    "speed_std": [
        "Frequent speed changes increase fatigue "
        "and accident risk.",
        "Aim for a smoother driving rhythm with "
        "fewer speed oscillations.",
    ],
}


def _assess_metric(
    metric_name: str, value: float, threshold: dict
) -> dict | None:
    """Evaluate a single metric against its thresholds."""
    if value >= threshold["critical"]:
        severity = "critical"
    elif value >= threshold["warn"]:
        severity = "warning"
    else:
        return None  # Within safe range

    # Format the value for display
    if "rate" in metric_name:
        display_val = f"{value * 100:.1f}%"
        warn_display = f"{threshold['warn'] * 100:.0f}%"
        crit_display = f"{threshold['critical'] * 100:.0f}%"
    else:
        display_val = f"{value:.1f}"
        warn_display = f"{threshold['warn']:.0f}"
        crit_display = f"{threshold['critical']:.0f}"

    crit_msg = "CRITICAL: exceeds"
    above_msg = "Above"
    msg_prefix = crit_msg if severity == "critical" else above_msg

    return {
        "metric": metric_name,
        "label": threshold["label"],
        "severity": severity,
        "value": display_val,
        "threshold_warn": warn_display,
        "threshold_critical": crit_display,
        "message": (
            f"{threshold['label']} is at {display_val} — "
            f"{msg_prefix} "
            f"the safe threshold of {warn_display}."
        ),
        "tips": COACHING_TIPS.get(metric_name, []),
    }


def _compare_to_history(
    trip_row: pd.Series,  # type: ignore[type-arg]
    driver_history: pd.DataFrame
) -> list:
    """Compare this trip to the driver's historical averages."""
    comparisons: list[dict] = []
    if len(driver_history) < 2:
        return comparisons

    metrics = [
        "harsh_braking_rate",
        "sudden_accel_rate",
        "overspeed_rate",
        "risk_score"
    ]
    for metric in metrics:
        if (metric not in trip_row.index
                or metric not in driver_history.columns):
            continue
        current = float(trip_row[metric])
        hist_mean = float(
            driver_history[metric].mean()
        )
        if hist_mean == 0:
            continue

        pct_change = (
            (current - hist_mean) / max(hist_mean, 0.001)
        ) * 100

        if abs(pct_change) < 5:
            direction = "same as"
            icon = "→"
        elif pct_change > 0:
            direction = "worse than"
            icon = "↗"
        else:
            direction = "better than"
            icon = "↘"

        label_map = {
            "harsh_braking_rate": "Harsh braking",
            "sudden_accel_rate": "Sudden acceleration",
            "overspeed_rate": "Overspeeding",
            "risk_score": "Overall risk score",
        }

        comparisons.append({
            "metric": metric,
            "label": label_map.get(metric, metric),
            "current": round(current, 4),
            "historical_avg": round(hist_mean, 4),
            "pct_change": round(pct_change, 1),
            "direction": direction,
            "icon": icon,
        })

    return comparisons


def generate_trip_feedback(
    trip_row: pd.Series,  # type: ignore[type-arg]
    driver_history: pd.DataFrame
) -> dict:
    """
    Generate structured feedback for a single trip.
    Returns a dict with warnings, tips, comparisons,
    and an overall summary.
    """
    warnings: list[dict] = []
    for metric_name, threshold in THRESHOLDS.items():
        if metric_name not in trip_row.index:
            continue
        val = float(trip_row[metric_name])
        assessment = _assess_metric(metric_name, val, threshold)
        if assessment:
            warnings.append(assessment)

    comparisons = _compare_to_history(trip_row, driver_history)

    # Overall summary
    n_critical = sum(
        1 for w in warnings if w["severity"] == "critical"
    )
    n_warning = sum(
        1 for w in warnings if w["severity"] == "warning"
    )

    if n_critical > 0:
        overall = (
            "Dangerous driving detected — "
            "immediate improvement needed."
        )
        overall_severity = "critical"
    elif n_warning >= 2:
        overall = (
            "Multiple risky patterns detected — "
            "review your habits."
        )
        overall_severity = "warning"
    elif n_warning == 1:
        overall = (
            "Minor risk detected — "
            "small adjustments can help."
        )
        overall_severity = "info"
    else:
        overall = (
            "Great driving! All metrics within safe limits."
        )
        overall_severity = "safe"

    # Provide defaults
    d_id = trip_row.get("driver_id", 0)
    t_id = trip_row.get("trip_id", 0)
    r_score = trip_row.get("risk_score", 0.0)

    # Coerce out of possible None values
    d_id = 0 if d_id is None else d_id
    t_id = 0 if t_id is None else t_id
    r_score = 0.0 if r_score is None else r_score

    return {
        "driver_id": int(d_id),
        "trip_id": int(t_id),
        "risk_score": round(float(r_score), 2),
        "behavior_label": str(
            trip_row.get("behavior_label", "N/A")
        ),
        "overall_summary": overall,
        "overall_severity": overall_severity,
        "warnings": warnings,
        "historical_comparison": comparisons,
        "total_warnings": n_warning,
        "total_critical": n_critical,
    }


def generate_all_feedback(df: pd.DataFrame) -> list:
    """
    Generate feedback for every trip in the dataset.
    Returns a list of feedback dicts.
    """
    all_feedback: list[dict] = []
    df = df.sort_values(["driver_id", "trip_id"])

    for _driver_id, driver_grp in df.groupby("driver_id"):
        for _idx, row in driver_grp.iterrows():
            # History = all previous trips for this driver
            history = driver_grp[
                driver_grp["trip_id"] < row["trip_id"]
            ]
            if not isinstance(history, pd.DataFrame):
                history = pd.DataFrame(history)
            fb = generate_trip_feedback(row, history)
            all_feedback.append(fb)

    n_crit = sum(
        1 for f in all_feedback
        if f["overall_severity"] == "critical"
    )
    n_warn = sum(
        1 for f in all_feedback
        if f["overall_severity"] == "warning"
    )
    n_safe = sum(
        1 for f in all_feedback
        if f["overall_severity"] == "safe"
    )
    print(
        f"[FEEDBACK] Generated feedback for "
        f"{len(all_feedback)} trips  |  "
        f"Safe: {n_safe}  "
        f"Warnings: {n_warn}  "
        f"Critical: {n_crit}"
    )

    return all_feedback


def save_feedback(
    feedback: list, output_dir: str = "outputs"
) -> None:
    """Persist all feedback to JSON."""
    os.makedirs(output_dir, exist_ok=True)
    path = os.path.join(output_dir, "driver_feedback.json")
    with open(path, "w") as f:
        json.dump(feedback, f, indent=2)
    print(f"[FEEDBACK] Saved → {path}")
