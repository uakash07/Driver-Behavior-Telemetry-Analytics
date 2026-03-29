"""
Feature Engineering
====================
Converts raw per-record telemetry into per-trip aggregate
features suitable for machine learning classification.
"""

import pandas as pd
import numpy as np

# Thresholds for behaviour indicators
HARSH_BRAKE_THRESH = 0.7
SUDDEN_ACCEL_THRESH = 3.0   # m/s²
OVERSPEED_THRESH = 120.0    # km/h


def _harsh_braking_rate(group: pd.DataFrame) -> float:
    return float(
        (group["brake_intensity"] > HARSH_BRAKE_THRESH)
        .mean()
    )


def _sudden_accel_rate(group: pd.DataFrame) -> float:
    return float(
        (group["acceleration_ms2"] > SUDDEN_ACCEL_THRESH)
        .mean()
    )


def _overspeed_rate(group: pd.DataFrame) -> float:
    return float(
        (group["speed_kmh"] > OVERSPEED_THRESH).mean()
    )


def engineer_trip_features(
    df: pd.DataFrame
) -> pd.DataFrame:
    """
    Aggregate raw telemetry into one row per
    (driver_id, trip_id) with engineered behaviour
    indicators.
    """
    grouped = df.groupby(["driver_id", "trip_id"])

    features = grouped.agg(
        avg_speed=("speed_kmh", "mean"),
        max_speed=("speed_kmh", "max"),
        speed_std=("speed_kmh", "std"),
        avg_acceleration=("acceleration_ms2", "mean"),
        avg_brake=("brake_intensity", "mean"),
        avg_throttle=("throttle_position", "mean"),
        avg_rpm=("engine_rpm", "mean"),
    ).reset_index()

    # Compute behaviour indicator rates
    harsh_brake = (
        grouped.apply(
            _harsh_braking_rate,
            include_groups=False,
        )
        .reset_index(
            name="harsh_braking_rate"
        )  # type: ignore
    )
    sudden_accel = (
        grouped.apply(
            _sudden_accel_rate,
            include_groups=False,
        )
        .reset_index(
            name="sudden_accel_rate"
        )  # type: ignore
    )
    overspeed = (
        grouped.apply(
            _overspeed_rate,
            include_groups=False,
        )
        .reset_index(
            name="overspeed_rate"
        )  # type: ignore
    )

    # Merge indicator rates
    for indicator_df in [
        harsh_brake, sudden_accel, overspeed
    ]:
        features = features.merge(
            indicator_df,
            on=["driver_id", "trip_id"],
        )

    # ── Add slight realistic noise ───────────────────────
    rng = np.random.default_rng(seed=42)
    for col in [
        "harsh_braking_rate",
        "sudden_accel_rate",
        "overspeed_rate",
    ]:
        noise = rng.uniform(
            -0.02, 0.02, size=len(features)
        )
        features[col] = (
            features[col] + noise
        ).clip(0, 1)

    # Round for readability
    float_cols = features.select_dtypes(
        include="number"
    ).columns
    features[float_cols] = features[float_cols].round(4)

    print(
        f"[FEATURES] Engineered "
        f"{len(features)} trip-level feature rows "
        f"({features.shape[1]} cols)"
    )
    return features


def assign_labels(
    features: pd.DataFrame
) -> pd.DataFrame:
    """
    Assign a behaviour label to each trip based on
    engineered features.

    Label rules:
        Aggressive  : harsh_braking_rate > 0.25
                      OR sudden_accel_rate > 0.30
        Conservative: harsh_braking_rate < 0.08
                      AND sudden_accel_rate < 0.10
        Balanced    : everything else
    """
    df = features.copy()

    conditions = [
        (df["harsh_braking_rate"] > 0.25)
        | (df["sudden_accel_rate"] > 0.30),
        (df["harsh_braking_rate"] < 0.08)
        & (df["sudden_accel_rate"] < 0.10),
    ]
    choices = ["Aggressive", "Conservative"]
    df["behavior_label"] = np.select(
        conditions, choices, default="Balanced"
    )

    counts = df["behavior_label"].value_counts().to_dict()
    print(f"[LABELS] Distribution: {counts}")
    return df
