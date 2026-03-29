"""
Data Preprocessing Pipeline
============================
Cleans, validates, and normalises raw telemetry data.
"""

from typing import Optional

import pandas as pd
from sklearn.preprocessing import StandardScaler


TELEMETRY_COLS = [
    "speed_kmh",
    "acceleration_ms2",
    "brake_intensity",
    "throttle_position",
    "engine_rpm",
]


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Handle missing values and remove outliers."""
    df = df.copy()

    # Forward-fill then median-impute remaining NaNs
    for col in TELEMETRY_COLS:
        df[col] = df[col].ffill()
        median_val = df[col].median()
        df[col] = df[col].fillna(median_val)

    # Clamp to physically valid ranges
    df["speed_kmh"] = df["speed_kmh"].clip(
        lower=0, upper=250
    )
    df["acceleration_ms2"] = df["acceleration_ms2"].clip(
        lower=-10, upper=8
    )
    df["brake_intensity"] = df["brake_intensity"].clip(
        lower=0, upper=1
    )
    df["throttle_position"] = (
        df["throttle_position"].clip(lower=0, upper=1)
    )
    df["engine_rpm"] = df["engine_rpm"].clip(
        lower=0, upper=8000
    )

    return df


def normalise(
    df: pd.DataFrame,
    scaler: Optional[StandardScaler] = None,
):
    """
    Normalise telemetry columns with StandardScaler.
    Returns (normalised_df, fitted_scaler).
    """
    df = df.copy()
    if scaler is None:
        scaler = StandardScaler()
        df[TELEMETRY_COLS] = scaler.fit_transform(
            df[TELEMETRY_COLS]
        )
    else:
        df[TELEMETRY_COLS] = scaler.transform(
            df[TELEMETRY_COLS]
        )
    return df, scaler


def preprocess(df: pd.DataFrame):
    """Full preprocessing pipeline: clean → normalise."""
    df_clean = clean(df)
    df_norm, scaler = normalise(df_clean)
    print(
        f"[PREPROCESS] Cleaned & normalised "
        f"{len(df_norm):,} records"
    )
    return df_clean, df_norm, scaler
