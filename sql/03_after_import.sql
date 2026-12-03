
SELECT ST_SRID(geom) AS srid,
       ST_AsText(ST_Centroid(ST_Collect(geom))) AS centre,
       ST_Intersects(ST_Collect(geom), ST_SetSRID(ST_MakePoint(76.3525, 10.1076), 4326)) AS point_inside
FROM flood_risk_zones
GROUP BY ST_SRID(geom);
