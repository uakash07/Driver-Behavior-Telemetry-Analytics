"""
Risk Trend Analysis
====================
Analyses per-driver risk trends across trips to detect
improvement, stability, or deterioration.
"""

import pandas as pd
import numpy as np
from scipy import stats


ROLLING_WINDOW = 5


def analyse_trends(
    df: pd.DataFrame
) -> tuple[pd.DataFrame, list[dict]]:
    """
    Compute rolling averages and trend direction per driver.

    Returns
    -------
    df : DataFrame with added `risk_rolling_avg` column.
    summaries : list of per-driver trend summary dicts.
    """
    df = df.copy().sort_values(["driver_id", "trip_id"])

    # Rolling average per driver
    df["risk_rolling_avg"] = (
        df.groupby("driver_id")["risk_score"]
        .transform(
            lambda s: s.rolling(
                ROLLING_WINDOW, min_periods=1
            ).mean()
        )
        .round(2)
    )

    summaries: list[dict] = []
    for driver_id, grp in df.groupby("driver_id"):
        trips = grp.sort_values("trip_id")
        scores = trips["risk_score"].values
        x = np.arange(len(scores))

        res = stats.linregress(x, scores)
        slope = float(res.slope)  # type: ignore[union-attr]

        if slope < -0.3:
            direction = "Improving"
        elif slope > 0.3:
            direction = "Deteriorating"
        else:
            direction = "Stable"

        r_val = float(res.rvalue)  # type: ignore[union-attr]

        summaries.append({
            "driver_id": int(str(driver_id)),
            "avg_risk_score": round(
                float(scores.mean()), 2  # type: ignore
            ),
            "first_trip_score": round(
                float(scores[0]), 2
            ),
            "last_trip_score": round(
                float(scores[-1]), 2
            ),
            "trend_slope": round(slope, 4),
            "trend_direction": direction,
            "r_squared": round(r_val ** 2, 4),
        })

    print("[TRENDS] Driver trend summaries:")
    for s in summaries:
        print(
            f"  Driver {s['driver_id']}: "
            f"{s['trend_direction']} "
            f"(slope={s['trend_slope']}, "
            f"avg={s['avg_risk_score']})"
        )

    return df, summaries
