# Ernakulam Flood Risk Web GIS: design of the dashboard

This file explains how the web dashboard looks and why: the pages, the layout, the colours, the fonts and the map styling. Everything here comes from the actual code in `frontend/`:

| File | What it controls |
|---|---|
| `frontend/css/style.css` | All colours, fonts, spacing and component styles (one shared stylesheet) |
| `frontend/js/common.js` | Map colours (risk, severity, zones), base maps, WMS layers, popups, legends |
| `frontend/index.html` | Public map page |
| `frontend/admin.html` | Admin dashboard |
| `frontend/report.html` | Mobile report form |
| `frontend/manifest.json` | App name, theme colour and icons for the installable phone app |

No CSS framework (Bootstrap, Tailwind and so on) is used. The only outside library is **Leaflet 1.9.4** (loaded from unpkg) for the maps. This keeps the pages light, so they load quickly on a phone with weak signal during a flood.

---

## 1. The three pages

| Page | Who uses it | Layout |
|---|---|---|
| **Map** (`index.html`) | Public | Blue header bar, then a full-screen map. Panels float on top of the map. |
| **Report flooding** (`report.html`) | Residents, on a phone | Blue header, then one narrow card (max 520 px wide) with a numbered form. |
| **Admin** (`admin.html`) | Administrator | Login card first. After login: stat tiles, then map and report table side by side, then the zone section. |

All three pages share the same header: the page title on the left and links (Map, Report, Admin) on the right. The link of the current page is underlined (`.active`).

---

## 2. Colours

The basic colours are defined once as CSS variables at the top of `style.css`, so they can be changed in one place.

| Variable | Colour | Used for |
|---|---|---|
| `--accent` | `#0b6aa2` (deep blue) | Header bar, main buttons, links, selected severity button, safe route line, phone app theme colour |
| `--bg` | `#f6f7f9` (very light grey) | Page background |
| `--panel` | `#ffffff` (white) | Cards, stat tiles, tables |
| `--text` | `#1d2430` (near black) | Normal text |
| `--muted` | `#5d6675` (grey) | Labels, notes, small headings in panels |
| `--border` | `#dde1e7` (light grey) | Borders of cards, inputs and table rows |
| `--ok` | `#1e8449` (green) | Verify button, "verified" badge, success message |
| `--danger` | `#c0392b` (red) | Reject button, "rejected" badge, error message |
| `--warn` | `#b9770e` (amber) | Resolve button, "resolved" badge |

**Why blue as the main colour:** blue is linked with water and is calm. The red, orange and yellow shades are left for the flood risk itself, so the warning colours on the map are not confused with the buttons and header.

### 2.1 Flood risk colours (QGIS risk zones)

Defined in `common.js` as `RISK_COLORS` and used in the legend, popups and the GeoServer SLD style:

| Class | Name | Colour |
|---|---|---|
| 1 | Low | `#1a9850` green |
| 2 | Moderate | `#fee08b` light yellow |
| 3 | High | `#fc8d59` orange |
| 4 | Very High | `#d73027` red |
| 5 | Extreme | `#7f0000` dark red |

This is a "traffic light" scale (green, then yellow, then red), based on the ColorBrewer RdYlGn palette. Anyone can read it without training: green is safe and dark red is the most dangerous.

### 2.2 ML flood probability

The probability layer runs from light blue to dark red. Its legend is drawn as a gradient bar from 20% to 100%:

`#c6dbef` → `#6baed6` → `#fd8d3c` → `#e31a1c` → `#67000d`

Low probabilities stay pale blue (water but not danger), and the colour turns red only where flooding is very likely.

### 2.3 Report severity colours

`SEVERITY_COLORS` in `common.js` colours the report markers:

| Severity | Colour |
|---|---|
| low | `#3498db` blue |
| medium | `#f1c40f` yellow |
| high | `#e67e22` orange |
| severe | `#8e44ad` purple |

Purple is used for "severe" on purpose, so a report marker never looks like a red risk zone underneath it.

### 2.4 Zone colours (share of people at risk)

`ZONE_CLASSES` in `common.js` colours the 69 zones by the percentage of people living in the predicted flood area:

| Share of people at risk | Colour | Plain-language level in the popup |
|---|---|---|
| more than 30% | `#7f0000` | Very high |
| 15 to 30% | `#d73027` | High |
| 5 to 15% | `#fc8d59` | Medium |
| 1 to 5% | `#fee08b` | Low |
| less than 1% | `#1a9850` | Very low |

The same five colours as the risk map are used, so the user only has to learn one colour scale.

### 2.5 Other map colours

| Item | Style |
|---|---|
| Safe shelter | Green dot `#1a9850`, white outline |
| Shelter inside a risk zone | Grey dot `#7f8c8d` |
| Route to shelter | Blue line `#0b6aa2`, 6 px wide, 85% opaque |
| Zone outline | Dark grey `#444`, 1 px, fill 55% opaque |
| Rain warning box (when on) | Light orange tint `rgba(255, 220, 180, 0.6)` with orange border `#e67e22` |
| Rain days | Small coloured square per day: yellow, orange or red for IMD heavy, very heavy or extremely heavy rain |

---

## 3. Fonts and text

```css
font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
```

No web font is downloaded. The page uses the phone's or computer's own interface font: **Segoe UI** on Windows, **San Francisco** on iPhone and Mac, and **Roboto** on Android. Reasons:

- Nothing extra to download, so the page opens faster on a slow network.
- The text looks familiar on every device, like the phone's own apps.
- Malayalam text on the report form is drawn automatically with the device's own Malayalam font (for example Nirmala UI on Windows), with nothing to download.

| Element | Size and weight |
|---|---|
| Header title | `1.1rem`, bold |
| Header links | `0.95rem` |
| Normal text and form inputs | `1rem` (16 px). This size also stops iPhones zooming in when an input is tapped. |
| Form labels | `0.95rem`, weight 600 |
| Map panels and popups | `0.82rem`, weight 500 |
| Small panel headings ("BASE MAP", "LAYERS", legend titles) | `0.72rem`, bold, UPPERCASE, letter spacing `0.04em`, grey |
| Stat tile numbers | `1.6rem`, bold |
| Stat tile labels | `0.85rem`, grey |
| Tables | `0.88rem` |
| Badges | `0.78rem` |

Small uppercase grey headings separate the sections inside a panel without taking much space. The large bold numbers on the stat tiles make the key figures readable at a glance.

---

## 4. Components

### 4.1 Glass panels on the map

The layer switcher, the legends, the rain box and the popups all use the same "glass" look:

```css
background: rgba(255, 255, 255, 0.5);
backdrop-filter: blur(10px) saturate(1.4);
border: 1px solid rgba(255, 255, 255, 0.55);
border-radius: 12px;
box-shadow: 0 4px 16px rgba(0, 0, 0, 0.15);
text-shadow: 0 0 6px rgba(255, 255, 255, 0.9);
```

The panels are half see-through, so the map is still visible behind them. The blur keeps the text readable on top of busy map colours, and the soft white glow around the letters (`text-shadow`) helps further. Rounded corners and a light shadow make the panels look like they float above the map.

### 4.2 Where things sit on the public map

| Position | Element |
|---|---|
| Top left | Layer switcher ("BASE MAP" and "LAYERS" headings), zoom buttons |
| Top right | Rain forecast box |
| Bottom right | Legend (flood risk, ML probability, report severity, shelters). The zone legend appears here only while the zone layer is on. |
| Bottom left | Scale bar |

On screens narrower than 700 px the layer switcher starts collapsed, so it does not cover the map on a phone.

**Layers in the switcher:** Flood risk zones (on, 75% opacity), ML flood probability, Model uncertainty, Vulnerable roads (on), Vulnerable buildings, Rivers (on), Study area boundary, Verified flood reports (on), Shelters, and "Zones: % of people at risk". Base maps: OpenStreetMap (default) and Esri satellite imagery.

**Popups** use plain words for a common reader. A map click shows only "Flood risk at this point" with the risk class and a blue "Route to nearest safe shelter" button. A zone click shows the risk level, people living there, people who may be flooded (with "about 1 in N"), and buildings and roads in the danger area.

### 4.3 Header

A full-width bar in `--accent` blue with white text. On the report page it also has a language button (`.lang-btn`): a transparent button with a thin white border that switches between English and മലയാളം.

### 4.4 Buttons

| Class | Look | Used for |
|---|---|---|
| default `button` | Blue, white text, 6 px rounded corners | Main actions |
| `.secondary` | Light grey `#e7ecf2`, dark text | Less important actions (GPS button, Refresh, Delete) |
| `.block` | Full width, taller (14 px padding) | "Submit report" on the phone, easy to hit with a thumb |
| `.btn-ok` / `.btn-reject` / `.btn-resolve` | Green / red / amber | Verify, Reject and Resolved in the admin table |
| `.popup-btn` | Small blue button | Route button inside the map popup |

A disabled button fades to 60% opacity.

### 4.5 Report form (phone)

- One white card (`.card`): white background, 1 px border, 10 px rounded corners.
- Numbered steps (1. Your location, 2. How serious is it?, 3. Water depth, 4. Photo, 5. Description), so the user knows the order.
- A small map, 240 px tall, to tap the location.
- The severity choice is four large tap buttons in a row (`.severity-options`, CSS grid with 4 columns). The chosen one turns blue.
- Inputs are full width with 10 px padding and 16 px text.
- Messages: a green box for success (`.msg.ok`) and a red box for errors (`.msg.err`).

### 4.6 Admin dashboard

1. **Login card**: a small centred card (max 360 px) with one password field.
2. **Stat tiles** (`.stats`): a responsive grid. Each tile is at least 150 px wide and the tiles wrap to fill the row. Each shows one big number and a grey label: total reports, pending, verified, rejected, buildings at very high/extreme risk, roads at very high/extreme risk.
3. **Map and table side by side** (`.admin-grid`, two equal columns):
   - Left: the map, 520 px tall, with risk zones at 50% opacity, the ML layer, reports and the zone layer (on by default, with its legend).
   - Right: a toolbar (status filter and Refresh), then the report table. The table scrolls inside a 520 px box and its header row stays fixed (`position: sticky`). Clicking a row zooms the map to the report and highlights the row in light blue (`#eaf3fa`).
   - Status badges are small coloured pills: grey for pending, green for verified, red for rejected, amber for resolved. A report the model finds unlikely gets an extra light orange "⚠ check" tag (`.flag`).
4. **Zones at risk in a future flood** (`.zones-section`):
   - A grey note explaining the terms.
   - A second row of stat tiles with the totals.
   - A ranked table of the 69 zones, with a coloured square (`.swatch`) before each zone name. Rows highlight on hover, and clicking a row zooms the map to that zone.

On screens narrower than 900 px the map and the table stack on top of each other instead of side by side.

---

## 5. Layout and spacing

- Spacing follows a small set of steps: 4, 6, 8, 10, 12, 14 and 16 px. Page padding and the gap between dashboard blocks is 16 px, and the gap inside grids is 12 px.
- Rounded corners: 6 px for inputs and buttons, 8 to 10 px for cards, tiles and tables, 12 px for map panels.
- Content widths: report form max 520 px, admin page max 1300 px (centred), login card max 360 px.
- `box-sizing: border-box` on everything, so padding never makes a box wider than planned.

---

## 6. Phone app look (PWA)

From `manifest.json`:

| Setting | Value |
|---|---|
| App name | Ernakulam Flood Reporting (short: "Flood Report") |
| Start page | `report.html` |
| Display | `standalone` (opens full screen, without the browser bar) |
| Theme colour | `#0b6aa2`, the same blue as the header |
| Background | `#ffffff` |
| Icons | `icons/icon-192.png` and `icons/icon-512.png` |

The service worker (`sw.js`, cache `flood-report-shell-v2`) stores the page, CSS and scripts, so the form still opens without a network.

---

## 7. Small practical details

- **Cache busting:** files are linked as `css/style.css?v=20261114a` and `js/common.js?v=20261114c`. After changing a file, raise the `?v=` value so browsers load the new version instead of an old copy.
- **Scoped form styles:** the input styles apply only inside `.form-page`, `.login` and `.toolbar`. Without this they leaked into the Leaflet layer switcher and broke its checkboxes.
- **One stylesheet for all pages**, so the header, colours and buttons look the same everywhere.
- **Language:** all report form text sits in `js/i18n.js` (English and Malayalam), so the design does not change when the language is switched. The Malayalam text still needs checking by a native speaker.
