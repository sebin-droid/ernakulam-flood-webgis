-- v2 migration. Only ADDS columns and tables, so it is safe to run on the original
-- ernakulam_flood database when merging v2 into the main project.

-- #8 Reports in places the model rates as very unlikely to flood get flagged for a careful check
ALTER TABLE flood_reports ADD COLUMN IF NOT EXISTS needs_review BOOLEAN NOT NULL DEFAULT FALSE;
ALTER TABLE flood_reports ADD COLUMN IF NOT EXISTS review_reason TEXT;

-- #10 Flood shelters (schools, community halls, ...) from OpenStreetMap
CREATE TABLE IF NOT EXISTS shelters (
    id     SERIAL PRIMARY KEY,
    osm_id VARCHAR(30) UNIQUE,
    name   TEXT,
    kind   VARCHAR(30),
    risk   INTEGER,                 -- flood risk zone the shelter stands in
    geom   GEOMETRY(Point, 4326) NOT NULL
);
CREATE INDEX IF NOT EXISTS shelters_geom_idx ON shelters USING GIST (geom);

CREATE EXTENSION IF NOT EXISTS pgrouting;
