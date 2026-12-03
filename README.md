# Ernakulam Flood Risk Web GIS

Flood-risk mapping and citizen flood reporting for Ernakulam, Kerala. Course project for Web and Mobile GIS,
MSc Data Science with Geoinformatics, Digital University Kerala (November 2026).

The project predicts where floods are likely, publishes the maps through GeoServer, and runs a web app where
residents report flooding from their phones and an administrator verifies the reports.

![Flood probability maps](ml/outputs/probability_maps.png)

## Main results

- Random Forest predicts the 2018 flood extent with **ROC-AUC 0.991** (spatial test split), against
  0.877 for the classic QGIS weighted-overlay method.
- With three flood events (2018, 2019, 2024), a model trained on two events and tested on the third keeps
  **ROC-AUC 0.990–0.996**; the weighted overlay drops to 0.872–0.919.
- 5-fold spatial block cross-validation: Random Forest and XGBoost ROC-AUC 0.995 ± 0.002.
- Population at risk (WorldPop): 943,200 people in the study area, **90,100** where flood probability > 0.6.

| Model | Accuracy | F1 | ROC-AUC |
|---|---|---|---|
| Random Forest | 0.939 | 0.920 | 0.991 |
| XGBoost | 0.933 | 0.911 | 0.989 |
| CNN | 0.939 | 0.919 | 0.939 |
| ANN | 0.919 | 0.894 | 0.941 |
| Logistic Regression | 0.917 | 0.889 | 0.939 |
| QGIS weighted overlay | 0.853 | 0.818 | 0.877 |

## What the web app does

- **Public map:** flood probability, risk zones, vulnerable buildings and roads (GeoServer WMS on Leaflet).
- **Report flooding:** phone form with photo and location, works offline (PWA) and has a Malayalam version.
- **Admin dashboard:** verify or reject reports; reports in low-probability areas are flagged.
- **Rain early warning** from Open-Meteo with IMD warning levels.
- **Safe route** to the nearest OpenStreetMap shelter, computed with pgRouting.

## Stack

| Layer | Tools |
|---|---|
| Data | Google Earth Engine: Sentinel-1 SAR (flood labels), Sentinel-2, SRTM, MERIT Hydro, ESA WorldCover, CHIRPS rainfall, OpenLandMap soil, JRC surface water, WorldPop |
| Analysis | QGIS, Python, scikit-learn, XGBoost, PyTorch (ANN, CNN, U-Net), SHAP |
| Database | PostgreSQL + PostGIS + pgRouting |
| Map server | GeoServer (SLD styles in `geoserver/styles/`) |
| Backend | FastAPI (`backend/main.py`) |
| Frontend | HTML, CSS, JavaScript, Leaflet (no framework) |
| Deploy | Docker Compose (`improvements/deploy/`) |

## Repository layout

| Folder | Contents |
|---|---|
| `gee/` | Earth Engine script that builds the training dataset |
| `ml/` | Model notebook (v1) and its charts and metrics |
| `improvements/` | v2 work: more flood events, honest evaluation, U-Net, uncertainty, alerts, shelters, deploy files |
| `sql/` | PostGIS setup and queries |
| `geoserver/` | Layer styles |
| `qgis/` | QGIS project with the weighted-overlay analysis |
| `backend/`, `frontend/` | The web app |
| `report/report.pdf` | Project report |
| `Dashboard_Design.md` | Pages, layout, colours and map styling of the dashboard |

## Run locally

1. Create the PostGIS database with the scripts in `sql/` (in order) and import the layers.
2. Start GeoServer and publish the layers with the styles in `geoserver/styles/`.
3. Backend:
   ```bash
   cd backend
   python -m venv .venv && .venv\Scripts\activate
   pip install -r requirements.txt
   copy .env.example .env   # then fill in your own values
   uvicorn main:app --reload
   ```
4. Open `http://localhost:8000`.

The raster and vector data (about 250 MB) are not in the repository. Re-create them with the Earth Engine
script in `gee/` and the notebooks in `ml/` and `improvements/ml_v2/`.
