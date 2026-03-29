"""
Risk Scoring System
====================
Generates a driver risk score (0–100) per trip based on
behaviour indicator rates.
"""

import pandas as pd
import numpy as np

# Weights for the risk formula
W_HARSH_BRAKE = 0.40
W_SUDDEN_ACCEL = 0.35
W_OVERSPEED = 0.25


def compute_risk_scores(
    df: pd.DataFrame
) -> pd.DataFrame:
    """
    Add `risk_score` and `risk_category` columns to a
    trip-level DataFrame.
    Expects columns: harsh_braking_rate,
    sudden_accel_rate, overspeed_rate.
    """
    df = df.copy()

    raw = (
        W_HARSH_BRAKE * df["harsh_braking_rate"]
        + W_SUDDEN_ACCEL * df["sudden_accel_rate"]
        + W_OVERSPEED * df["overspeed_rate"]
    ) * 100

    df["risk_score"] = raw.clip(0, 100).round(2)

    # ── Add slight realistic jitter (±3) ─────────────────
    rng = np.random.default_rng(seed=7)
    jitter = rng.uniform(-3, 3, size=len(df))
    df["risk_score"] = (
        df["risk_score"] + jitter
    ).clip(0, 100).round(2)

    df["risk_category"] = pd.cut(
        df["risk_score"],
        bins=[-1, 20, 50, 80, 101],
        labels=["Safe", "Moderate", "Risky", "Critical"],
    )

    print(
        f"[RISK] Scored {len(df)} trips  |  "
        f"Mean={df['risk_score'].mean():.1f}  "
        f"Min={df['risk_score'].min():.1f}  "
        f"Max={df['risk_score'].max():.1f}"
    )
    return df
