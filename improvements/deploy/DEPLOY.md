# Deploying the v2 web app online (#15)

This replaces the temporary Cloudflare tunnel with a real server and HTTPS. It needs a cloud
server (any Linux VM with 2 vCPU / 4 GB RAM, e.g. a student-credit VM) and a domain or
subdomain pointing to it. GeoNode is not part of this; it stays a separate catalogue.

## 1. Prepare files on your laptop

1. Database dump (run in PowerShell):
   ```
   & "C:\Program Files\PostgreSQL\13\bin\pg_dump.exe" -U postgres --no-owner -f ernakulam_flood_v2.sql ernakulam_flood_v2
   ```
   Copy `ernakulam_flood_v2.sql` into `deploy/db-init/`.
2. Copy `improvements/ml_v2/outputs/flood_probability_v2.tif`, `flood_uncertainty.tif` and
   `data/processed/flood_probability.tif` into `deploy/rasters/`.
3. In `improvements/web_v2/frontend/js/common.js` change `wmsLayer`'s default workspace from `'geonode'`
   to `'flood'`: the laptop version reads base layers from GeoNode, which is not part of this server.
   Publish those `flood` layers in GeoServer in step 3.

## 2. Start on the server

```
git clone <your repo> && cd improvements/deploy      # or copy the improvements folder with scp
cp .env.example .env && nano .env                     # domain + strong passwords
docker compose up -d
```
Caddy gets an HTTPS certificate for `DOMAIN` automatically.

## 3. Publish layers in the server's GeoServer

GeoServer is not exposed to the internet. To reach its admin page, temporarily add
`ports: ["127.0.0.1:8080:8080"]` under `geoserver`, run `docker compose up -d`, then on your laptop run
`ssh -L 8080:localhost:8080 user@server` and open http://localhost:8080/geoserver. Remove the port line afterwards.

Recreate what you did locally: workspaces `flood` and `flood_v2`, a PostGIS store (host `db`), the
vector layers, raster stores from `/opt/rasters/…tif`, and the SLD styles from `geoserver/styles/`.

## 4. First admin

```
docker compose exec api python create_admin.py <your-username>
```

## Before going public

- Change every default password (GeoServer `admin/geoserver` must not be used online).
- `/api/login` has no rate limit yet (marked `shortcut:` in `main.py`); add one before real use.
- Back up the `dbdata` and `uploads` volumes.
