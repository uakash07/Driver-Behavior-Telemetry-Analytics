# Driver Behavior Profiling and Risk Trend Analysis Using Vehicle Telemetry Data

## Overview

The **Driver Behavior Profiling and Risk Trend Analysis System** is a machine learning–driven post-drive analytics platform. It processes historical vehicle telemetry data (speed, acceleration, braking, throttle, and RPM) to classify driving styles, calculate personalized risk scores, detect anomalous trips, track behavioral trends over time, and output actionable safety & fuel-efficiency coaching.

Designed to complement real-time Advanced Driver Assistance Systems (ADAS), this solution provides targeted insights for driver coaching, fleet monitoring, and insurance risk assessment.

---

## 1. System Architecture

The system operates across a sequence of well-defined stages, split into a **Python ML Pipeline Engine** and a **React Interactive Dashboard**:

1. **Synthetic Telemetry Generator** (`data/generate_dataset.py`): Simulates ~20,000 realistic drive data records for vehicles with distinct profiles (Conservative, Balanced, Aggressive).
2. **Preprocessing Pipeline** (`preprocessing/pipeline.py`): Handles missing data, cleans outliers, and normalizes continuous features using `StandardScaler`.
3. **Feature Engineering Module** (`features/engineering.py`): Converts raw timestamped telemetry into actionable, per-trip aggregated indicators (e.g., `harsh_braking_rate`, `sudden_accel_rate`, `overspeed_rate`). Includes controlled micro-noise injection (±0.02) for realistic variation.
4. **Machine Learning Classifier** (`models/classifier.py`): Trains and cross-validates three models:
   - **Random Forest** (with GridSearchCV hyperparameter tuning)
   - **Gradient Boosting Classifier**
   - **Logistic Regression** (with StandardScaler pipeline)
   - Exports **Accuracy**, **Precision**, and **Recall** for each model.
   - **Isolation Forest** anomaly detection flags multivariate outlier trips.
5. **Risk Scoring Engine** (`scoring/risk.py`): Computes a weighted risk score (0–100) per trip with four severity bands:
   - **Safe** (0–20) · **Moderate** (20–50) · **Risky** (50–80) · **Critical** (80–100)
   - Includes ±3 point realistic jitter for natural score variation.
6. **Trend Analysis** (`analysis/trends.py`): Evaluates trip-over-trip risk score progression using rolling averages and linear regression to classify trends as Improving, Stable, or Deteriorating.
7. **Actionable Coaching** (`analysis/feedback.py`): Generates personalized warnings and coaching tips automatically tailored to correct driver negligence (improving safety and fuel mileage).
8. **Explainability** (`explainability/insights.py`): Extracts Gini feature importance from the Random Forest model to clarify which behaviors most significantly impact classifications.
9. **FastAPI Backend** (`dashboard/fastapi_app.py`): Hosts the generated metrics and feedback across highly efficient, asynchronous CORS-enabled REST endpoints.
10. **Interactive React Dashboard** (`dashboard-react/`): A dark-mode, neon-highlighted, glassmorphism UI that directly consumes the API to visually present driver telemetry, trends, anomalies, and ML coaching.

---

## 2. Directory Structure

```text
Telemetry-Based Driver Behavior & Risk Profiling System/
├── main.py                      # Core orchestration CLI script (9-step pipeline)
├── requirements.txt             # Python dependencies
├── data/
│   └── generate_dataset.py      # Telemetry simulation script
├── preprocessing/
│   └── pipeline.py              # Data cleaning and normalization
├── features/
│   └── engineering.py           # Behavioral feature derivation + noise injection
├── models/
│   └── classifier.py            # RF, GB, LR classifiers + Isolation Forest anomalies
├── scoring/
│   └── risk.py                  # Weighted risk scoring + jitter + 4-band severity
├── analysis/
│   ├── trends.py                # Rolling average & linear regression trend detection
│   └── feedback.py              # Actionable coaching & mileage tips generation
├── explainability/
│   └── insights.py              # Gini feature importance extraction
├── dashboard/                   # Python Backend Server
│   ├── fastapi_app.py           # CORS-enabled FastAPI REST API endpoints
│   ├── static/                  # Legacy CSS/JS assets
│   └── templates/
│       └── index.html           # Legacy Flask template (still served at localhost:5001)
├── dashboard-react/             # Vite + React.js + TypeScript Frontend
│   ├── package.json             # JS Dependencies (recharts, lucide-react)
│   ├── index.html               # Entry HTML (browser tab title)
│   └── src/
│       ├── App.tsx              # Master component: layout, charts, tables, routing
│       └── App.css              # Dark neon glassmorphism theme & 3D shadows
└── outputs/                     # Generated ML artifacts, metrics, and CSVs
    ├── telemetry_raw.csv        # Raw generated telemetry
    ├── telemetry_clean.csv      # Preprocessed telemetry
    ├── trip_results.csv         # Final scored trips with anomaly flags
    ├── model_metrics.json       # Accuracy, Precision, Recall per model
    ├── feature_importance.json  # Ranked feature contributions
    ├── trend_summaries.json     # Per-driver trend slope & direction
    └── driver_feedback.json     # Per-trip coaching warnings & tips
```

---

## 3. Pipeline Workflow (`main.py`)

The automated pipeline (orchestrated by `main.py`) performs 9 steps sequentially:

| Step | Module | Description |
|------|--------|-------------|
| 1 | `data/generate_dataset.py` | Generates ~20,000 raw telemetry records |
| 2 | `preprocessing/pipeline.py` | Cleans, imputes, and normalizes data |
| 3 | `features/engineering.py` | Aggregates into ~100 trips with behavioral indicators |
| 4 | `features/engineering.py` | Assigns behavior labels (Conservative / Balanced / Aggressive) |
| 5 | `models/classifier.py` | Trains RF, GB, LR models + Isolation Forest anomaly detection |
| 6 | `scoring/risk.py` | Computes weighted risk scores with 4-band severity |
| 7 | `analysis/trends.py` | Calculates rolling averages and trend slopes |
| 8 | `explainability/insights.py` | Extracts top feature importances |
| 9 | `analysis/feedback.py` | Generates personalized coaching tips per driver |

After all 9 steps, `main.py` automatically launches the **FastAPI server** on port `5001`.

---

## 4. API Endpoints (`dashboard/fastapi_app.py`)

| Method | Endpoint | Returns |
|--------|----------|---------|
| GET | `/api/drivers` | List of all drivers with avg risk, behavior, trend |
| GET | `/api/driver/{id}/trips` | All trip records for a specific driver (includes `is_anomaly`) |
| GET | `/api/driver/{id}/summary` | Aggregated summary: avg risk, behavior class, trend slope |
| GET | `/api/driver/{id}/trend` | Trip-over-trip risk trajectory with rolling average |
| GET | `/api/driver/{id}/feedback` | All coaching feedback entries for a driver |
| GET | `/api/driver/{id}/latest-feedback` | Most recent trip's coaching warnings & tips |
| GET | `/api/model-performance` | Accuracy, Precision, Recall for all 3 models |
| GET | `/api/model/feature-importance` | Ranked feature importance list |
| GET | `/api/risk-distribution` | Histogram counts for Safe / Moderate / Risky / Critical |
| GET | `/api/all-trips` | All trip records across all drivers |

---

## 5. Frontend Dashboard (`dashboard-react/`)

### Design Theme
- **Pure black** background (`#000000`)
- **Neon glow** accents (cyan `#00e5ff`, purple `#bf5af2`, red `#ff2a55`, green `#32d74b`)
- **Glassmorphism** panels with 3D neumorphic shadows
- **Smooth transitions** and hover effects

### Global Fleet View (Default)
- **KPI Cards**: Fleet size, average risk score, total trip volume
- **SHAP-Approximate Feature Importance**: Horizontal bar chart (red = danger features, yellow = moderate, blue = neutral)
- **AI Model Precision Pipelines**: Side-by-side Accuracy / Precision / Recall for Random Forest, Gradient Boosting, Logistic Regression
- **Risk Distribution Histogram**: Bar chart showing trip counts per severity band (Safe / Moderate / Risky / Critical)

### Driver Detail View (Select a Driver)
- **Telemetry Radar Chart**: Polar radar profiling the driver on Speed Control, Braking Precision, Smooth Acceleration, Consistency
- **Behavior Distribution Pie Chart**: Distribution of trip severity categories
- **AI Coaching Panel**: Personalized warnings (⚠) and safety tips (✅) with severity-coded cards
- **Risk Trajectory with Anomaly Overlay**: Smooth area chart with Isolation Forest anomaly markers (scatter dots)
- **Sortable Trip Matrix**: Click column headers to sort, filter by risk level, color-coded rows (green/red based on severity)

### Customization
- **Colors**: Edit CSS variables in `:root` at the top of `App.css`
- **Layout**: Rearrange `<div className="panel">` blocks in `App.tsx`
- **3D Shadows**: Modify or remove `box-shadow` rules in `.stat-card` / `.panel` classes

---

## 6. Execution & Deployment

### Prerequisites
- Python 3.9+
- Node.js 18+

### Installation
```bash
pip install -r requirements.txt
cd dashboard-react && npm install
```

### Terminal 1: Backend & ML Processing
```bash
python main.py
```
*Runs the 9-step pipeline and launches the FastAPI server at `http://127.0.0.1:5001`*

### Terminal 2: React Frontend
```bash
cd dashboard-react
npm run dev
```
*Launches the Vite dev server at `http://localhost:5173`*

### Headless Mode (No Dashboard)
```bash
python main.py --no-dash
```
*Runs the pipeline only without launching the server*

---

## 7. Key Technical Decisions

| Decision | Rationale |
|----------|-----------|
| **Isolation Forest** for anomaly detection | Unsupervised, multivariate — flags abnormal trips without additional labeled data |
| **±0.02 feature noise** | Prevents overly perfect classification; adds academic realism |
| **±3 risk score jitter** | Creates natural trip-to-trip variation while preserving class boundaries |
| **4-band risk severity** | Automotive industry standard (Safe / Moderate / Risky / Critical) |
| **Seeded RNGs** (seed=42, seed=7) | Ensures reproducible results across pipeline runs |
| **FastAPI over Flask** | Asynchronous I/O for high-concurrency API requests |
| **Recharts over Chart.js** | Native React integration, smoother SVG rendering, built-in Radar/Pie/Scatter support |
