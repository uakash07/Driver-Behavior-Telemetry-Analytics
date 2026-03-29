# Driver Risk Analytics — A-to-Z Project Documentation

This document provides a complete technical roadmap for your **Telemetry Driver Behavior & Risk Profiling System**, from the core machine learning pipeline to customizing the React frontend application layout. Use this guide to easily navigate the codebase and perform layout updates securely.

---

## 1. System Architecture Overview

The system runs in two primary layers:
1. **The Machine Learning Pipeline & API Broker (Python Backend)**
2. **The Dynamic Dashboard (React/Vite Frontend)**

### Local Launch Commands
- **Start the Backend Engine & API:** 
  `python main.py`
- **Start the React Frontend Engine:** 
  `cd dashboard-react && npm run dev`

---

## 2. Python Backend Workflow (`main.py`)

The `main.py` orchestrates the entire intelligence process automatically. It processes these modules sequentially before launching the server:

1. **`data/generate_dataset.py`:** Generates thousands of multi-dimensional raw vehicle telemetry records (speed, RPM, brake intensity, acceleration).
2. **`preprocessing/pipeline.py`:** Normalizes, scales, and prepares the raw continuous telemetry for machine consumption.
3. **`features/engineering.py`:** Converts the continuous streaming timeseries into aggregated "Trip" definitions with critical behaviors flagged (e.g., Harsh Braking rates, Overspeed ratios).
4. **`models/classifier.py`:** Trains and cross-validates Gradient Boosting, Random Forest, and Logistic Regression models. Produces model accuracy and stores artifacts physically into the `outputs/` folder.
5. **`scoring/risk.py`:** Fuses the telemetry ML classifications to assign personalized risk values and hazard severity definitions.
6. **`analysis/feedback.py`:** Looks deeply into the telemetry dependencies to generate localized string warnings and coaching advice automatically tailored to correct driver negligence (improving safety and fuel mileage).

### Automatic API Hosting (`dashboard/fastapi_app.py`)
After calculating risk scores, `main.py` boots a massively efficient Uvicorn ASGI server hosting a **FastAPI Node**.
- It provides CORS-enabled endpoints located at `http://127.0.0.1:5001/api`.
- Routes such as `/api/drivers`, `/api/model/feature-importance`, and `/api/driver/{driver_id}/latest-feedback` provide the structured JSON intelligence for the React frontend directly from the `outputs/` folder.

---

## 3. Frontend Modernization Guide (`dashboard-react/`)

The React Frontend was initialized with Vite + TypeScript to present the AI output in an interactive 3D application.

### Directory Mapping
* `dashboard-react/package.json`: Holds the dependencies, including `recharts` for modeling and `lucide-react` for iconography.
* `dashboard-react/src/App.tsx`: **The master component housing all frontend layout design.**
* `dashboard-react/src/App.css`: **The master CSS document defining the color profiles, glassmorphism, and 3D shadows.**

### How to Update the Frontend Layout

If you are unhappy with the layout placement of the widgets, all HTML structurization lives directly in `dashboard-react/src/App.tsx`.

#### A. The Layout Shell
The components are broken out natively inside `return (`...`)`:
1. `header (className="header")`: Title Banner and the "DRIVERS" dropdown select selector.
2. `stats-grid (className="stats-grid")`: The container housing the top-row summary stat cards (Trips, Drivers, Avg Risk, etc.).
3. `chart-section (className="grid-2col-3-1" or "grid-2col")`: The horizontal split container holding the massive AreaChart vs the Actionable Coaching warnings.
4. `trip-logs (className="panel")`: The full-width Data Table placed at the bottom.

#### B. Rearranging the Widgets (Layout Updates)
If you wish to change where the "ML Top Features" chart appears compared to the "Risk Trend" graph:
Look around **Line 185** in `App.tsx`:
```tsx
<div className={selectedDriverId === 'all' ? "grid-2col" : "grid-2col-3-1"}>
  
  {/* Widget 1: Risk Trend Chart Panel */}
  <div className="panel">...</div>

  {/* Widget 2: Actionable ML Coaching Panel */}
  <div className="panel">...</div>

</div>
```
You can physically cut and paste the `<div className="panel">` elements into different orders. To change the width ratio between the charts, edit the grid templates found near line 160 inside `App.css` (`.grid-2col`, `.grid-2col-3-1`).

#### C. Changing the Color Palette & Theme
If you wish to shift away from the "Pure Black / Neon 3D" visual implementation, you do not need to hunt through code. Simply visit **Line 1** of `App.css`:
```css
:root {
  --bg-dark: #000000;
  --bg-card: linear-gradient(145deg, #161618, #0a0a0c);
  --text-main: #ffffff;
  --text-muted: #8e8e93;
  --accent-blue: #00e5ff;
  --accent-red: #ff2a55;
  --accent-green: #32d74b;
  ...
}
```
Swap `--bg-dark` with a warm color (like `#ffffff`), remove the linear gradients in `--bg-card` for flat white (`#f9f9f9`), and you can instantly convert the entire 3D page from a pitch black analytical interface back into a flat, bright, minimal interface!

To remove the heavy 3D shadow lifts, simply comment out the `box-shadow` rule around line `100` of `App.css`:
```css
.stat-card, .panel {
  /* Delete or comment out the block below */
  box-shadow: 
    10px 10px 20px rgba(0, 0, 0, 0.9), 
    -6px -6px 15px rgba(255, 255, 255, 0.03),
    inset 1px 1px 2px rgba(255, 255, 255, 0.08);
}
```

The system is now fully decoupled! Your powerful ML telemetry backend safely outputs data over FastAPI, allowing you to freely modify the React UI framework entirely according to your exact design layout constraints.
