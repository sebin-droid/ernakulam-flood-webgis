// Shared settings for all pages.

const STUDY_AREA_BOUNDS = [[10.03, 76.17], [10.31, 76.69]];

const RISK_COLORS = { 1: '#1a9850', 2: '#fee08b', 3: '#fc8d59', 4: '#d73027', 5: '#7f0000' };
const RISK_LABELS = { 1: 'Low', 2: 'Moderate', 3: 'High', 4: 'Very High', 5: 'Extreme' };
const SEVERITY_COLORS = { low: '#3498db', medium: '#f1c40f', high: '#e67e22', severe: '#8e44ad' };

function baseLayers() {
  return {
    'OpenStreetMap': L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 19,
      attribution: '&copy; OpenStreetMap contributors',
    }),
    'Satellite (Esri)': L.tileLayer(
      'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
      { maxZoom: 19, attribution: 'Tiles &copy; Esri' }
    ),
  };
}

function wmsLayer(name, opacity = 1, workspace = 'geonode') {
  // Every workspace goes through the backend proxy, so phones and https links only need the one address
  return L.tileLayer.wms(`/geoserver/${workspace}/wms`, {
    layers: `${workspace}:${name}`,
    format: 'image/png',
    transparent: true,
    opacity,
  });
}

function reportMarker(feature, latlng) {
  return L.circleMarker(latlng, {
    radius: 8,
    color: '#fff',
    weight: 2,
    fillColor: SEVERITY_COLORS[feature.properties.severity] || '#555',
    fillOpacity: 0.95,
    bubblingMouseEvents: false,  // clicking a report should not also trigger the map's click handler
  });
}

function escapeHtml(s) {
  return String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

function formatProbability(p) {
  return p == null ? '–' : `${Math.round(p * 100)}%`;
}

function reportPopup(p) {
  const risk = p.risk ? `${p.risk} – ${RISK_LABELS[p.risk]}` : 'outside zones';
  return `
    <b>Report #${p.id}</b> (${escapeHtml(p.status)})<br>
    Severity: <b>${escapeHtml(p.severity)}</b><br>
    Water depth: ${p.depth_cm ?? '–'} cm<br>
    Mapped flood risk: ${risk}<br>
    ML flood probability: ${formatProbability(p.ml_probability)}<br>
    ${p.description ? escapeHtml(p.description) + '<br>' : ''}
    <small>${new Date(p.created_at).toLocaleString()}</small>
    ${p.photo_url ? `<img class="popup-photo" src="${p.photo_url}" alt="Flood photo">` : ''}
  `;
}

// ---------- Zone-wise exposure (main map and admin dashboard), data from GET /api/zones ----------
const ZONE_CLASSES = [[30, '#7f0000', '> 30%'], [15, '#d73027', '15–30%'], [5, '#fc8d59', '5–15%'],
                      [1, '#fee08b', '1–5%'], [-1, '#1a9850', '< 1%']];
const shareAtRisk = z => (z.people ? 100 * z.people_future / z.people : 0);
const zoneColor = pct => ZONE_CLASSES.find(([min]) => pct > min)[1];
const num = v => Math.round(v || 0).toLocaleString();

// Plain-language risk level for a zone, from the share of its people in the predicted flood area
const ZONE_LEVELS = [[30, 'Very high'], [15, 'High'], [5, 'Medium'], [1, 'Low'], [-1, 'Very low']];

function zonePopup(z) {
  const pct = shareAtRisk(z);
  const level = ZONE_LEVELS.find(([min]) => pct > min)[1];
  const oneIn = pct >= 1 ? ` (about 1 in ${Math.round(100 / pct)})` : '';
  return `<b>${escapeHtml(z.name)}</b><br>
    Flood risk: <b style="color:${zoneColor(pct)}">${level}</b><br>
    People living here: ${num(z.people)}<br>
    People who may be flooded: <b>${num(z.people_future)}</b>${oneIn}<br>
    Buildings in danger area: ${num(z.buildings_gis_high)}<br>
    Roads in danger area: ${Math.round(z.roads_gis_high_km || 0)} km`;
}

function zonesLayer(data = null) {
  return L.geoJSON(data, {
    style: f => ({ color: '#444', weight: 1, fillColor: zoneColor(shareAtRisk(f.properties)), fillOpacity: 0.55 }),
    onEachFeature: (f, layer) => layer.bindPopup(zonePopup(f.properties)),
    bubblingMouseEvents: false,  // a click on a zone shows its numbers, not the map's point lookup
  });
}

function zoneLegend() {
  const legend = L.control({ position: 'bottomright' });
  legend.onAdd = () => {
    const div = L.DomUtil.create('div', 'legend');
    div.innerHTML = '<h4>Zones: people at risk</h4>' +
      ZONE_CLASSES.map(([, c, label]) => `<i style="background:${c}"></i>${label}`).join('<br>');
    return div;
  };
  return legend;
}
