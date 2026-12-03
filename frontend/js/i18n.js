// English / Malayalam text for the report form. Malayalam should be checked by a native speaker.
const TEXT = {
  en: {
    title: 'Report Flooding', nav_map: 'Map', nav_report: 'Report', lang_button: 'മലയാളം',
    location: '1. Your location', gps_button: '📍 Use my GPS location',
    gps_hint: 'Tap the button, or tap the map to place the marker.',
    severity: '2. How serious is it?', sev_low: 'Low', sev_medium: 'Medium', sev_high: 'High', sev_severe: 'Severe',
    depth: '3. Water depth (cm)', depth_ph: 'e.g. 30 (knee ≈ 50)',
    photo: '4. Photo', description: '5. Description', description_ph: 'e.g. Road near the market is under water',
    name: 'Your name (optional)', phone: 'Phone (optional)', submit: 'Submit report', sending: 'Sending…',
    need_location: 'Please set your location first.',
    need_severity: 'Please choose how serious the flooding is.',
    thanks: 'Thank you! Report #{id} was sent and will be checked by an admin.',
    saved_offline: 'No network. Your report is saved on this phone and will be sent automatically when you are back online.',
    queued_sent: '{n} saved report(s) were sent.',
    getting_location: 'Getting your location…',
    risk_zone: 'Flood risk zone', probability: 'predicted flood probability',
  },
  ml: {
    title: 'വെള്ളപ്പൊക്കം റിപ്പോർട്ട് ചെയ്യുക', nav_map: 'മാപ്പ്', nav_report: 'റിപ്പോർട്ട്', lang_button: 'English',
    location: '1. നിങ്ങളുടെ സ്ഥലം', gps_button: '📍 എന്റെ GPS ലൊക്കേഷൻ ഉപയോഗിക്കുക',
    gps_hint: 'ബട്ടൺ അമർത്തുക, അല്ലെങ്കിൽ മാപ്പിൽ തൊട്ട് സ്ഥലം അടയാളപ്പെടുത്തുക.',
    severity: '2. എത്ര ഗുരുതരമാണ്?', sev_low: 'കുറവ്', sev_medium: 'ഇടത്തരം', sev_high: 'കൂടുതൽ', sev_severe: 'അതിരൂക്ഷം',
    depth: '3. വെള്ളത്തിന്റെ ആഴം (സെ.മീ)', depth_ph: 'ഉദാ: 30 (മുട്ടോളം ≈ 50)',
    photo: '4. ഫോട്ടോ', description: '5. വിവരണം', description_ph: 'ഉദാ: ചന്തയ്ക്കടുത്തുള്ള റോഡ് വെള്ളത്തിനടിയിലാണ്',
    name: 'നിങ്ങളുടെ പേര് (നിർബന്ധമില്ല)', phone: 'ഫോൺ (നിർബന്ധമില്ല)', submit: 'റിപ്പോർട്ട് അയയ്ക്കുക', sending: 'അയയ്ക്കുന്നു…',
    need_location: 'ആദ്യം നിങ്ങളുടെ സ്ഥലം തിരഞ്ഞെടുക്കുക.',
    need_severity: 'വെള്ളപ്പൊക്കം എത്ര ഗുരുതരമാണെന്ന് തിരഞ്ഞെടുക്കുക.',
    thanks: 'നന്ദി! റിപ്പോർട്ട് #{id} അയച്ചു. അഡ്മിൻ പരിശോധിക്കും.',
    saved_offline: 'നെറ്റ്‌വർക്ക് ഇല്ല. റിപ്പോർട്ട് ഈ ഫോണിൽ സേവ് ചെയ്തു; നെറ്റ്‌വർക്ക് തിരികെ വരുമ്പോൾ തനിയെ അയയ്ക്കും.',
    queued_sent: 'സേവ് ചെയ്ത {n} റിപ്പോർട്ട് അയച്ചു.',
    getting_location: 'സ്ഥലം കണ്ടെത്തുന്നു…',
    risk_zone: 'വെള്ളപ്പൊക്ക സാധ്യതാ മേഖല', probability: 'പ്രവചിച്ച വെള്ളപ്പൊക്ക സാധ്യത',
  },
};

let lang = 'en';
try { lang = localStorage.getItem('lang') === 'ml' ? 'ml' : 'en'; } catch (e) { /* storage blocked */ }

function t(key, vars = {}) {
  return (TEXT[lang][key] || TEXT.en[key] || key).replace(/\{(\w+)\}/g, (_, k) => vars[k] ?? '');
}

function applyLanguage() {
  document.documentElement.lang = lang;
  document.querySelectorAll('[data-i18n]').forEach(el => { el.textContent = t(el.dataset.i18n); });
  document.querySelectorAll('[data-i18n-ph]').forEach(el => { el.placeholder = t(el.dataset.i18nPh); });
  document.title = t('title');
}

function toggleLanguage() {
  lang = lang === 'en' ? 'ml' : 'en';
  try { localStorage.setItem('lang', lang); } catch (e) { /* storage blocked */ }
  applyLanguage();
}
