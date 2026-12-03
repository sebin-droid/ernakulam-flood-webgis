# Merging v2 into the main project

**Done on 2026-11-13.** Backups: `backups/2026-11-13/` (database dump, old `main.py`, old `frontend/`).
Differences from the steps below: shelters were copied from `ernakulam_flood_v2` instead of re-fetched,
and no admin accounts are used (login is still `ADMIN_TOKEN`). Kept for reference and for undoing:

Do these in order, after testing v2 on port 8001. Stop the main backend (port 8000) first.

1. **Back up** the main database (PowerShell):
   ```
   & "C:\Program Files\PostgreSQL\13\bin\pg_dump.exe" -U postgres -f ernakulam_flood_backup.sql ernakulam_flood
   ```
   Also copy the `backend` and `frontend` folders somewhere safe.
2. **Database** (pgAdmin Query Tool on `ernakulam_flood`): run `improvements/sql/v2_migration.sql`,
   then `improvements/sql/v2_road_graph.sql` (about 4 minutes). Both only add tables and columns.
3. **Shelters**: from `backend/` run `.venv\Scripts\python ..\improvements\web_v2\backend\fetch_shelters.py`
   after step 4 (it uses the main backend's settings once `main.py` is replaced).
4. **Code**: copy into the main project
   - `improvements/web_v2/backend/main.py`, `create_admin.py`, `fetch_shelters.py` -> `backend/`
   - `improvements/web_v2/frontend/*` -> `frontend/`
   Keep the main `backend/.env` (its `DB_NAME=ernakulam_flood`). `ADMIN_TOKEN` is no longer used.
5. **Admin account**: `cd backend` then `.venv\Scripts\python create_admin.py <username>`.
6. **Start** the main backend on port 8000 and test map, report form (English + Malayalam), admin login,
   shelters/route and the rain panel.
7. **Optional**: copy `improvements/ml_v2/outputs/flood_probability_v2.tif` to `data/processed/` and
   upload it to GeoNode like the v1 layer.

Reports made in v2 during testing stay in `ernakulam_flood_v2`; they are test data and are not copied.
To undo the merge: restore the copied folders and run `ernakulam_flood_backup.sql` into a fresh database.
