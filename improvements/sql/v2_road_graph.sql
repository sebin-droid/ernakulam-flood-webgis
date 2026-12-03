-- #10 Routable road network for safe evacuation routes (pgRouting).
-- Rebuilds from roads_risk; safe to re-run. Takes a few minutes.

DROP TABLE IF EXISTS road_edges, road_edges_noded, road_edges_noded_vertices_pgr CASCADE;

-- One simple LineString per row, keeping each segment's flood risk
CREATE TABLE road_edges AS
SELECT row_number() OVER ()::int AS id, risk, geom
FROM (
    SELECT risk, (ST_Dump(ST_Force2D(geom))).geom::geometry(LineString, 4326) AS geom
    FROM roads_risk
) d;
ALTER TABLE road_edges ADD PRIMARY KEY (id);
CREATE INDEX ON road_edges USING GIST (geom);

-- OSM ways are not split where they cross; node them so junctions connect
SELECT pgr_nodeNetwork('road_edges', 0.00001, 'id', 'geom');
SELECT pgr_createTopology('road_edges_noded', 0.00001, 'geom', 'id');

ALTER TABLE road_edges_noded ADD COLUMN risk INTEGER, ADD COLUMN length_m DOUBLE PRECISION, ADD COLUMN cost DOUBLE PRECISION;
UPDATE road_edges_noded n SET risk = e.risk FROM road_edges e WHERE n.old_id = e.id;
UPDATE road_edges_noded SET length_m = ST_Length(geom::geography);
-- Routing cost: a metre of very high risk road counts as 5 m, extreme as 20 m, so routes avoid them when they can
UPDATE road_edges_noded SET cost = length_m * CASE WHEN risk >= 5 THEN 20 WHEN risk = 4 THEN 5 ELSE 1 END;
CREATE INDEX ON road_edges_noded (source);
CREATE INDEX ON road_edges_noded (target);
