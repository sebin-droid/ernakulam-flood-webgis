-- Run this while connected to the "ernakulam_flood" database.

CREATE EXTENSION IF NOT EXISTS postgis;

-- Module 3: community flood reports submitted from the mobile interface
CREATE TABLE IF NOT EXISTS flood_reports (
    id            SERIAL PRIMARY KEY,
    reporter_name VARCHAR(100),
    phone         VARCHAR(20),
    description   TEXT,
    depth_cm      INTEGER CHECK (depth_cm >= 0),
    severity      VARCHAR(10) NOT NULL CHECK (severity IN ('low', 'medium', 'high', 'severe')),
    photo_path    VARCHAR(255),
    status        VARCHAR(10) NOT NULL DEFAULT 'pending'
                  CHECK (status IN ('pending', 'verified', 'rejected', 'resolved')),
    admin_note    TEXT,
    risk          INTEGER,                      -- filled automatically from flood_risk_zones
    created_at    TIMESTAMP NOT NULL DEFAULT now(),
    verified_at   TIMESTAMP,
    geom          GEOMETRY(Point, 4326) NOT NULL
);

CREATE INDEX IF NOT EXISTS flood_reports_geom_idx   ON flood_reports USING GIST (geom);
CREATE INDEX IF NOT EXISTS flood_reports_status_idx ON flood_reports (status);

-- Module 4: admin accounts for the dashboard
CREATE TABLE IF NOT EXISTS admins (
    id            SERIAL PRIMARY KEY,
    username      VARCHAR(50) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    created_at    TIMESTAMP NOT NULL DEFAULT now()
);
