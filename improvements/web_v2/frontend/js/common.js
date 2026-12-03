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
