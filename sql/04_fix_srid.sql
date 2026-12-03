
-- flood_risk_zones was imported in UTM 43N (EPSG:32643); convert it to WGS 84 (EPSG:4326)
-- so it matches the other layers and Leaflet.

ALTER TABLE flood_risk_zones
    ALTER COLUMN geom TYPE geometry(MultiPolygon, 4326)
    USING ST_Transform(geom, 4326);

REINDEX TABLE flood_risk_zones;

-- Re-run the risk lookup for existing reports (fires the trigger).
UPDATE flood_reports SET geom = geom;

-- Check: every layer should now show 4326, and the test report should have a risk value.
SELECT f_table_name, srid, type FROM geometry_columns ORDER BY f_table_name;
SELECT id, severity, depth_cm, risk, status FROM flood_reports;
