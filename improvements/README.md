# Improvements (v2)

Built here first, then **merged into the main project on 2026-11-13** (backend, frontend and database
`ernakulam_flood`). Backups from before the merge are in `backups/2026-11-13/`. The admin login stayed
the original single password (`ADMIN_TOKEN` in `backend/.env`); #12 was removed at the owner's request.

| # | Improvement | Where | Status |
|---|---|---|---|
| 1 | Validate against an official flood map | `ml_v2` notebook, section 5b | Ready; needs `data/official_flood*.gpkg/.shp/.geojson` |
| 2 | More flood events (2018, 2019, 2021, 2024) | `gee/flood_events_multi.py` (or `.js`) + notebook section 5 | Done: leave-one-event-out ROC-AUC 0.990-0.996 vs QGIS 0.872-0.919 |
| 3 | Honest evaluation (5-fold block CV, all-pixel test, PR-AUC) | notebook section 4 | Done |
| 4 | Hyperparameter tuning | notebook 4c | Done (no gain over defaults) |
| 5 | U-Net deep learning | notebook 4d | Done |
| 6 | Uncertainty map | notebook 4e, GeoServer `flood_v2:flood_uncertainty` | Done |
| 7 | Retraining with verified reports | notebook section 6, GeoServer `flood_v2:flood_probability_v2` | Done |
| 8 | Flag reports in low-probability areas | `web_v2/backend/main.py`, admin page | Done |
| 9 | Rain early warning (Open-Meteo, IMD levels) | `/api/alerts`, map panel | Done |
| 10 | OSM shelters + safe route (pgRouting) | `web_v2/backend/fetch_shelters.py`, `/api/route-to-shelter` | Done |
| 11 | Population at risk (WorldPop) | GEE script band `pop_density` + notebook section 8 | Done: 943,200 people, 336,800 in GIS risk 4-5, 90,100 at ML probability > 0.6 |
| 12 | Real admin login (hashed passwords, sessions) | – | Removed; original single admin password kept |
| 13 | Offline reporting (PWA) | `web_v2/frontend/sw.js`, `js/offline.js`, `manifest.json` | Done |
| 14 | Malayalam report form | `web_v2/frontend/js/i18n.js` | Done; Malayalam needs a native check |
| 15 | Online deployment | `deploy/` | Files + guide; needs a server and domain |

## Run

Start the main app as before (`backend\.venv\Scripts\uvicorn main:app --reload` in `backend`, port 8000).
GeoServer (8080) and GeoNode (8081) must be running. `web_v2/` and database `ernakulam_flood_v2` are the
pre-merge test copy and are no longer needed.

## Re-run the notebook

Open `ml_v2/flood_prediction_v2.ipynb`, kernel **Python (flood-ml)**, Run All (about 10 minutes).
After it writes new `outputs/*.tif`, re-upload them to GeoServer workspace `flood_v2`.
