"""
Synthetic Vehicle Telemetry Data Generator
==========================================
Generates realistic telemetry data for multiple drivers with distinct
driving profiles (conservative, balanced, aggressive).
"""

import os
import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Driver profile templates
# ---------------------------------------------------------------------------
DRIVER_PROFILES = {
    1: {
        "label": "Conservative",
        "speed_mean": 55, "speed_std": 12,
        "accel_mean": 0.8, "accel_std": 0.6,
        "brake_mean": 0.20, "brake_std": 0.10,
        "throttle_mean": 0.30, "throttle_std": 0.08,
        "rpm_mean": 2200, "rpm_std": 400,
    },
    2: {
        "label": "Conservative",
        "speed_mean": 60, "speed_std": 14,
        "accel_mean": 1.0, "accel_std": 0.7,
        "brake_mean": 0.22, "brake_std": 0.12,
        "throttle_mean": 0.33, "throttle_std": 0.09,
        "rpm_mean": 2400, "rpm_std": 450,
    },
    3: {
        "label": "Balanced",
        "speed_mean": 80, "speed_std": 20,
        "accel_mean": 1.8, "accel_std": 1.2,
        "brake_mean": 0.38, "brake_std": 0.18,
        "throttle_mean": 0.50, "throttle_std": 0.14,
        "rpm_mean": 3200, "rpm_std": 700,
    },
    4: {
        "label": "Aggressive",
        "speed_mean": 105, "speed_std": 28,
        "accel_mean": 3.0, "accel_std": 1.5,
        "brake_mean": 0.58, "brake_std": 0.22,
        "throttle_mean": 0.72, "throttle_std": 0.15,
        "rpm_mean": 4800, "rpm_std": 1000,
    },
    5: {
        "label": "Aggressive",
        "speed_mean": 115, "speed_std": 30,
        "accel_mean": 3.5, "accel_std": 1.8,
        "brake_mean": 0.62, "brake_std": 0.24,
        "throttle_mean": 0.78, "throttle_std": 0.13,
        "rpm_mean": 5200, "rpm_std": 1100,
    },
}

NUM_TRIPS = 20
RECORDS_PER_TRIP = 200


def _generate_trip(driver_id: int, trip_id: int, profile: dict,
                   rng: np.random.Generator) -> pd.DataFrame:
    """Generate telemetry rows for a single trip."""
    n = RECORDS_PER_TRIP

    # Add slight per-trip variation so trips aren't identical
    trip_noise = rng.normal(0, 0.05)

    speed = rng.normal(profile["speed_mean"] * (1 + trip_noise),
                       profile["speed_std"], n)
    speed = np.clip(speed, 0, 220)

    accel = rng.normal(profile["accel_mean"] * (1 + trip_noise),
                       profile["accel_std"], n)
    accel = np.clip(accel, -8, 6)

    brake = rng.normal(profile["brake_mean"] * (1 + trip_noise),
                       profile["brake_std"], n)
    brake = np.clip(brake, 0, 1)

    throttle = rng.normal(profile["throttle_mean"] * (1 + trip_noise),
                          profile["throttle_std"], n)
    throttle = np.clip(throttle, 0, 1)

    rpm = rng.normal(profile["rpm_mean"] * (1 + trip_noise),
                     profile["rpm_std"], n)
    rpm = np.clip(rpm, 800, 7500).astype(int)

    # Introduce ~2 % missing values for realism
    for arr in [speed, accel, brake, throttle]:
        mask = rng.random(n) < 0.02
        arr[mask] = np.nan

    return pd.DataFrame({
        "driver_id": driver_id,
        "trip_id": trip_id,
        "timestamp": np.arange(n),
        "speed_kmh": np.round(speed, 2),
        "acceleration_ms2": np.round(accel, 2),
        "brake_intensity": np.round(brake, 4),
        "throttle_position": np.round(throttle, 4),
        "engine_rpm": rpm,
    })


def generate_telemetry(seed: int = 42) -> pd.DataFrame:
    """Generate the full synthetic telemetry dataset."""
    rng = np.random.default_rng(seed)
    frames = []
    for driver_id, profile in DRIVER_PROFILES.items():
        for trip_id in range(1, NUM_TRIPS + 1):
            frames.append(_generate_trip(driver_id, trip_id, profile, rng))
    df = pd.concat(frames, ignore_index=True)
    return df


def save_dataset(output_dir: str = "outputs") -> str:
    """Generate and save the dataset; return the file path."""
    os.makedirs(output_dir, exist_ok=True)
    df = generate_telemetry()
    path = os.path.join(output_dir, "telemetry_raw.csv")
    df.to_csv(path, index=False)
    print(f"[DATA] Generated {len(df):,} telemetry records → {path}")
    return path


if __name__ == "__main__":
    save_dataset()
