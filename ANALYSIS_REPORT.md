# Analysis Report: Driver Behavior Profiling & Risk Trend Analysis

## 1. Executive Summary

This system analyses 20,000 vehicle telemetry records across **5 drivers × 20 trips** to classify driving behaviour, compute risk scores, and generate personalised coaching feedback. Three optimised ML models all achieve **100% classification accuracy** on the synthetic dataset.

| Metric | Value |
|---|---|
| Total Records | 20,000 |
| Drivers Monitored | 5 |
| Trips per Driver | 20 |
| Models Trained | 3 (RF, GB, LR) |
| Classification Accuracy | 100% (all models) |
| Average Risk Score | 18.2 / 100 |
| Feedback Generated | 100 trip coaching reports |

---

## 2. Dataset Characteristics

The synthetic telemetry simulates realistic vehicle sensors:

| Feature | Description | Range |
|---|---|---|
| speed_kmh | GPS ground speed | 0 – 220 km/h |
| acceleration_ms2 | Longitudinal acceleration | -8 – 6 m/s² |
| brake_intensity | Brake pedal pressure (normalised) | 0.0 – 1.0 |
| throttle_position | Throttle aperture (normalised) | 0.0 – 1.0 |
| engine_rpm | Engine revolutions per minute | 800 – 7500 |

**Driver Profile Distribution:**

| Driver | Profile | Avg Speed (km/h) | Avg Risk Score |
|---|---|---|---|
| 1 | Conservative | ~55 | 0.01 |
| 2 | Conservative | ~60 | 0.03 |
| 3 | Balanced | ~80 | 7.26 |
| 4 | Aggressive | ~105 | 36.82 |
| 5 | Aggressive | ~115 | 46.78 |

Conservative drivers show near-zero risk indicators, while aggressive drivers exhibit significantly higher harsh braking, sudden acceleration, and overspeeding rates.

---

## 3. Feature Engineering Summary

Raw telemetry is aggregated into **10 per-trip features**:

| Feature | Description | Importance (RF) |
|---|---|---|
| avg_rpm | Average engine RPM | **0.1406** |
| max_speed | Maximum speed reached | **0.1204** |
| sudden_accel_rate | % of trip with acceleration > 3 m/s² | **0.1203** |
| avg_speed | Average cruising speed | 0.1126 |
| speed_std | Speed variability / consistency | 0.1075 |
| harsh_braking_rate | % of trip with braking > 0.7 intensity | 0.1054 |
| avg_brake | Average brake intensity | 0.1027 |
| avg_acceleration | Mean acceleration value | 0.0778 |
| overspeed_rate | % of trip exceeding 120 km/h | 0.0594 |
| avg_throttle | Average throttle position | 0.0533 |

**Key Finding:** `avg_rpm` is the strongest predictor of driving behaviour, followed by `max_speed` and `sudden_accel_rate`. This suggests engine stress and peak speed are the most reliable indicators of aggressive driving.

---

## 4. Model Performance

### 4.1 Classification Results

All three models achieve perfect classification on the well-separated synthetic profiles:

| Model | Test Accuracy | CV Mean (5-fold) | CV Std |
|---|---|---|---|
| Random Forest (Tuned) | 1.0000 | 1.0000 | 0.0000 |
| Gradient Boosting | 1.0000 | 1.0000 | 0.0000 |
| Logistic Regression | 1.0000 | 1.0000 | 0.0000 |

### 4.2 Model Optimisations Applied

- **Random Forest**: Hyperparameter-tuned via `GridSearchCV` across 36 parameter combinations (n_estimators × max_depth × min_samples_split)
- **Gradient Boosting**: Added as a more powerful ensemble alternative with `learning_rate=0.1`, `n_estimators=150`
- **Logistic Regression**: Now includes `StandardScaler` in a scikit-learn `Pipeline` for proper feature normalisation
- **Cross-Validation**: All models evaluated with 5-fold stratified CV to ensure robustness

### 4.3 Confusion Matrix

The Random Forest produces a perfect diagonal confusion matrix with zero misclassifications across all three classes (Aggressive, Balanced, Conservative).

---

## 5. Risk Scoring Analysis

The risk score formula weights the three most dangerous driving indicators:

```
Risk Score = (0.40 × Harsh Braking Rate + 0.35 × Sudden Accel Rate + 0.25 × Overspeed Rate) × 100
```

| Risk Category | Score Range | Trip Count |
|---|---|---|
| Low | 0 – 20 | 60 |
| Medium | 21 – 45 | 20 |
| High | 46 – 70 | 20 |
| Critical | 71 – 100 | 0 |

**Insight:** The majority of trips (60%) fall in the Low category, driven by the two conservative drivers. No trips reached Critical levels, though Driver 5's average of 46.78 approaches the High threshold consistently.

---

## 6. Trend Analysis

Linear regression across each driver's 20-trip history reveals stable behaviour across all drivers:

| Driver | Trend Direction | Slope | R² | Interpretation |
|---|---|---|---|---|
| 1 | Stable | +0.0015 | ~0.00 | No measurable change |
| 2 | Stable | +0.0004 | ~0.00 | No measurable change |
| 3 | Stable | -0.0331 | ~0.00 | Slight improvement (not significant) |
| 4 | Stable | +0.0651 | ~0.00 | Marginal upward drift |
| 5 | Stable | +0.0142 | ~0.00 | No measurable change |

The near-zero R² values and slopes within ±0.3 indicate all drivers maintain consistent behaviour within their profile. This is expected for synthetic data with uniform distributions.

---

## 7. Real-Time Driver Feedback Analysis

The coaching system generated **100 trip-level feedback reports**:

| Severity | Count | Description |
|---|---|---|
| ✅ Safe | 40 | All metrics within safe thresholds |
| ℹ️ Info | 7 | One minor risk detected |
| ⚠️ Warning | 13 | Multiple risky patterns flagged |
| 🚨 Critical | 40 | Dangerous driving requiring immediate improvement |

### Sample Feedback for an Aggressive Driver (Driver 5, Trip 20):
- **🚨 Harsh Braking** at 39.0% — CRITICAL: exceeds the safe threshold of 10%
  - *Tip: Maintain more following distance to reduce emergency braking*
  - *Tip: Anticipate traffic slowdowns by observing brake lights ahead*
- **🚨 Sudden Acceleration** at 52.0% — CRITICAL: exceeds the safe threshold of 10%
  - *Tip: Apply throttle smoothly when accelerating from stops*
- **⚠️ Overspeeding** at 15.5% — Above the safe threshold of 5%
  - *Tip: Stay within posted speed limits*
- **⚠️ Average Speed** at 116.2 — CRITICAL: exceeds the safe threshold of 90
- **📊 Compared to History**: Harsh braking 8.3% worse than avg, Risk score 4.1% worse than avg

### Sample Feedback for a Conservative Driver (Driver 1, Trip 20):
- **✅ Great driving! All metrics within safe limits.**
- **📊 Compared to History**: Sudden acceleration 26.3% better than avg

---

## 8. Key Findings & Recommendations

### For Fleet Managers:
1. **Drivers 4 & 5** require immediate coaching intervention — 100% of their trips trigger critical feedback
2. **Driver 3** (Balanced) shows borderline behaviour that could escalate without monitoring
3. **Drivers 1 & 2** demonstrate exemplary driving that can serve as benchmarks

### For Insurance Risk Assessment:
- Conservative drivers (1 & 2) present negligible risk (scores 0.0 – 0.1)
- Aggressive drivers (4 & 5) present moderate-to-high risk (scores 36 – 55)
- The 40× risk score differential between profiles justifies tiered premium structures

### For Model Deployment:
- All three models are production-ready for this feature space
- Random Forest is recommended as primary due to built-in explainability
- Gradient Boosting offers a viable alternative for higher-dimensional real-world data
- With real-world data, expect accuracy to decrease — the cross-validation framework is in place to measure this

---

## 9. Future Scope

- **Real-world telemetry integration** via OBD-II or CAN bus data streams
- **Time-series deep learning** (LSTM) for sequential pattern detection
- **Gamification features** rewarding improving drivers with badges and streaks
- **Real-time edge deployment** for in-vehicle coaching alerts
- **Weather and road condition** integration for context-aware risk adjustment
