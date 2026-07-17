# AI-Powered Behavioral Anomaly Detection for Cybersecurity (Codename: Anti Gravity)

An intelligent, real-time security dashboard designed to replace predefined signature-based network rules. This system profiles normal user device and location behaviors, flags anomalous access patterns, scores risks dynamically, and generates localized SHAP explainability summaries.

## Core Solution Architecture

```
Access Logs ➔ Feature Engineering ➔ Behavior Profile Builder
                                            │
                               ┌────────────┴────────────┐
                               ▼                         ▼
                    Anomaly Detection          Attack Classification
                    (Isolation Forest)         (RandomForestClassifier)
                               │                         │
                               └────────────┬────────────┘
                                            ▼
                                  Explainable AI (SHAP)
                                            ▼
                                    Analyst Dashboard
```

## System Components

1. **Synthetic Logs Generator (`src/data_generator.py`)**: Simulates 100,000+ normal access events and injects cyber threat events (Brute Force attacks, Device Spoofing, and Impossible Travel sequences). It writes the generated outputs directly to the local dataset file: [data/synthetic_logs.csv](file:///c:/Users/ANKIT/Desktop/sem8/Anomaly%20Detection%20for%20Cybersecurity/data/synthetic_logs.csv).
2. **Feature Engineering Pipeline (`src/feature_engineering.py`)**: Calculates location distances (Haversine), login speeds, rollings failed-login frequencies, session duration profiles, and unrecognized browser footprints.
3. **ML Modeling (`src/anomaly_detector.py` & `src/attack_classifier.py` & `src/explainability.py`)**:
   - **Isolation Forest**: Unsupervised model fitted to baseline normal sessions to score outlier behaviors.
   - **RandomForestClassifier**: Supervised classifier to categorize outlier sessions into cyber attack categories.
   - **Explainability**: Local feature attributions mapping to human-readable insights (e.g. `New location +41% Risk`).
   - **Drift Monitoring (`src/drift_detector.py`)**: Watches rolling window anomaly ratios to alert analysts when user behaviors shift (concept drift).
4. **FastAPI Backend (`api/app.py`)**: Ingests logs, runs models, queries logs from a WAL-configured SQLite database, and exposes `/api/stream` Server-Sent Events (SSE) to broadcast live access activity.
5. **Interactive WebGL Dashboard (`frontend/`)**: Vite React dashboard featuring a 3D Earth Globe tracing travel vectors, scrolling activity streams, timeline chronologies, and SHAP attribute charts.

---

## Setup & Running Instructions

### 1. Backend Setup

Create a virtual environment, install the required python libraries, and run the pipeline training:

```bash
# Install core requirements
pip install fastapi uvicorn pydantic pydantic-settings scikit-learn pandas joblib

# Generate dataset (100,000+ records)
python src/data_generator.py

# Fit baseline profiles and train ML models
python src/train.py

# Run FastAPI Server (starts on port 8000)
python api/app.py
```

### 2. Frontend Setup

Install Node.js packages and launch the Vite development server:

```bash
# Move to frontend folder
cd frontend

# Install package dependencies
npm install

# Run Vite dev server (starts on http://localhost:5173)
npm run dev
```

---

## Technical Specifications

* **Risk Calculation Formula**:
  $$\text{Risk} = 0.35 \times \text{AnomalyScore} + 0.30 \times \text{ClassifierScore} + 0.20 \times \text{DeviceRisk} + 0.15 \times \text{GeoRisk}$$
* **Concept Drift Trigger**: A sustained rolling anomaly rate above `3%` warns analysts, and above `5%` recommends retraining.
