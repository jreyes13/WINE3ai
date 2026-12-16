#!/usr/bin/env node
/**
 * SebastIAnus — empaquetador de la web de WINE³ai para la app (Capacitor)
 * ======================================================================
 * Copia la web estática de la raíz del repo a sebastianus/www y la deja lista para
 * funcionar SIN CONEXIÓN dentro de iOS/Android:
 *   - Tailwind compilado (sustituye al CDN), fuentes y MapLibre/Leaflet en local.
 *   - Portada propia de SebastIAnus (sebastianus/src) y capa común app-shell.js.
 *   - Índice de conocimiento (knowledge/index.json) para el chat con WINE³ai.
 *
 * Uso:  cd sebastianus && npm run build      (luego: npx cap sync)
 * La raíz del repo sigue siendo la fuente de verdad: no edites nada en www/.
 */
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const MOBILE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.dirname(MOBILE);
const WWW = path.join(MOBILE, 'www');
const NM = path.join(MOBILE, 'node_modules');

// Clientes OAuth de Google (proyecto de Google Cloud de WINE³ai). Los client IDs no son secretos: viajan en la app.
// El servidor acepta además el de Android (google_audiences en sebastianus.config.php). Se pueden sustituir por entorno.
const GOOGLE_WEB_CLIENT_ID = process.env.SEBASTIANUS_GOOGLE_WEB_CLIENT_ID ?? '361163525456-c03e8q4j7uuopkmdg6t37j68nnsde4gm.apps.googleusercontent.com';
const GOOGLE_IOS_CLIENT_ID = process.env.SEBASTIANUS_GOOGLE_IOS_CLIENT_ID ?? '361163525456-cn4cqdd3ji420q9hsllcnhppdapbfgvk.apps.googleusercontent.com';

const PAGES = ['map.html', 'grapes.html', 'winepedia.html', 'flashcards.html', 'exam.html',
  'iconic.html', 'radar.html', 'sebastianus.html'];
const ROOT_FILES = ['app.js', 'grapes.js', 'grapes.css', 'style.css'];
const DATA_SKIP = new Set(['wine_regions.geojson', 'wine_regions.min.geojson', 'world_climate_zones.geojson',
  'iconic_producers.json']);
const FONTS = {
  cinzel: [500, 600, 700, 800, 900],
  'jetbrains-mono': [400, 600, 700],
  'plus-jakarta-sans': [300, 400, 500, 600, 700, 800],
  inter: [400, 500, 600, 700, 800],
};
const VENDOR = {
  'https://unpkg.com/maplibre-gl@4.7.1/dist/': 'vendor/maplibre-gl-4/',
  'https://unpkg.com/maplibre-gl@3.6.2/dist/': 'vendor/maplibre-gl-3/',
  'https://unpkg.com/leaflet@1.9.4/dist/': 'vendor/leaflet/',
};

const log = (...a) => console.log('·', ...a);
const cp = (src, dst) => { fs.mkdirSync(path.dirname(dst), { recursive: true }); fs.copyFileSync(src, dst); };
function cpDir(src, dst, filter = () => true) {
  for (const e of fs.readdirSync(src, { withFileTypes: true })) {
    const s = path.join(src, e.name), d = path.join(dst, e.name);
    if (!filter(s, e)) continue;
    if (e.isDirectory()) cpDir(s, d, filter); else cp(s, d);
  }
}

// ---------------------------------------------------------------- 1. Copia de la web
fs.rmSync(WWW, { recursive: true, force: true });
fs.mkdirSync(WWW, { recursive: true });
for (const f of [...PAGES, ...ROOT_FILES]) cp(path.join(ROOT, f), path.join(WWW, f));
cpDir(path.join(ROOT, 'libs'), path.join(WWW, 'libs'));
cpDir(path.join(ROOT, 'assets'), path.join(WWW, 'assets'),
  (s, e) => !(e.isDirectory() && e.name === 'brand') && !s.endsWith('.bak'));
for (const f of fs.readdirSync(path.join(ROOT, 'data'))) {
  const full = path.join(ROOT, 'data', f);
  if (fs.statSync(full).isFile() && /\.(js|json)$/.test(f) && !DATA_SKIP.has(f)) cp(full, path.join(WWW, 'data', f));
}
log('web copiada');

// ---------------------------------------------------------------- 2. Dependencias locales
cpDir(path.join(NM, 'maplibre-gl/dist'), path.join(WWW, 'vendor/maplibre-gl-4'), (s) => /maplibre-gl\.(js|css)$/.test(s));
cpDir(path.join(NM, 'maplibre-gl-3/dist'), path.join(WWW, 'vendor/maplibre-gl-3'), (s) => /maplibre-gl\.(js|css)$/.test(s));
cpDir(path.join(NM, 'leaflet/dist'), path.join(WWW, 'vendor/leaflet'), (s, e) => e.isDirectory() || /leaflet\.(js|css)$|\.png$/.test(s));

let fontCss = '/* Fuentes locales (Fontsource) — sustituyen a Google Fonts dentro de la app */\n';
for (const [pkg, weights] of Object.entries(FONTS)) {
  for (const w of weights) {
    const css = fs.readFileSync(path.join(NM, '@fontsource', pkg, `${w}.css`), 'utf8');
    for (const block of css.split('@font-face').slice(1)) {
      const m = block.match(/url\(\.\/files\/([^)]+?\.woff2)\)/);
      if (!m || !/-(latin|latin-ext)-/.test(m[1])) continue;
      cp(path.join(NM, '@fontsource', pkg, 'files', m[1]), path.join(WWW, 'vendor/fonts', m[1]));
      fontCss += '@font-face' + block.replace(/src:[^;]+;/, `src: url(fonts/${m[1]}) format('woff2');`);
    }
  }
}
fs.writeFileSync(path.join(WWW, 'vendor/fonts.css'), fontCss);
log('dependencias locales (mapas y fuentes)');

// ---------------------------------------------------------------- 3. Portada SebastIAnus y capa común
cpDir(path.join(MOBILE, 'src'), WWW, (s) => !s.endsWith('tailwind.in.css'));
// Configuración pública de la app (sin secretos). Para probar contra un servidor local:
//   SEBASTIANUS_API=http://127.0.0.1:8740/api/ npm run build
const APP_CONFIG = {
  api: process.env.SEBASTIANUS_API || 'https://sebastianus.jreyes13.net/api/',
  wine3aiProxy: process.env.WINE3AI_PROXY || 'https://wine3ai.jreyes13.net/api/sebastianus.php',
  googleWebClientId: GOOGLE_WEB_CLIENT_ID,
  googleIosClientId: GOOGLE_IOS_CLIENT_ID,
  appleServicesId: process.env.SEBASTIANUS_APPLE_SERVICES_ID || 'net.jreyes13.sebastianus.web',
  appleRedirectUrl: process.env.SEBASTIANUS_APPLE_REDIRECT_URL || 'https://sebastianus.jreyes13.net/',
};
fs.writeFileSync(path.join(WWW, 'js/config.js'),
  `window.SEBASTIANUS_CONFIG = ${JSON.stringify(APP_CONFIG, null, 2)};\nwindow.SEBASTIANUS_DEFAULT_API = window.SEBASTIANUS_CONFIG.wine3aiProxy;\n`);
log('API de SebastIAnus:', APP_CONFIG.api, APP_CONFIG.googleWebClientId ? '(Google configurado)' : '(Google sin configurar)');
fs.copyFileSync(path.join(WWW, 'index.html'), path.join(WWW, 'index_es.html'));

// ---------------------------------------------------------------- 4. Reescritura de HTML
const HEAD_INJECT = '\n  <link rel="stylesheet" href="vendor/tailwind.css">\n  <link rel="stylesheet" href="vendor/fonts.css">\n' +
  '  <link rel="stylesheet" href="css/app-shell.css">\n  <script src="js/config.js"></script>\n  <script src="js/app-shell.js"></script>\n' +
  '  <script src="libs/progress.js"></script>\n  <script src="libs/persona.js"></script>\n  <script src="js/api.js"></script>\n';
for (const page of PAGES) {
  const file = path.join(WWW, page);
  let html = fs.readFileSync(file, 'utf8');
  html = html
    .replace(/<script src="https:\/\/cdn\.tailwindcss\.com[^"]*"><\/script>\s*/g, '')
    .replace(/<script src="libs\/persona\.js[^"]*"><\/script>\s*/g, '')   // ya va en HEAD_INJECT
    .replace(/<script>\s*tailwind\.config\s*=[\s\S]*?<\/script>\s*/g, '')
    .replace(/<link rel="preconnect"[^>]*fonts\.(googleapis|gstatic)\.com[^>]*>\s*/g, '')
    .replace(/<link[^>]*href="https:\/\/fonts\.googleapis\.com\/[^"]*"[^>]*>\s*/g, '');
  for (const [from, to] of Object.entries(VENDOR)) html = html.split(from).join(to);
  html = html.replace(/<head([^>]*)>/i, (m) => m + HEAD_INJECT);
  const remote = html.match(/(?:src|href)="https?:\/\/(?:cdn|unpkg|fonts)[^"]*"/g);
  if (remote) throw new Error(`${page} aún carga recursos remotos: ${remote.join(', ')}`);
  fs.writeFileSync(file, html);
}
log('páginas reescritas para funcionar sin conexión');

// ---------------------------------------------------------------- 5. Índice de conocimiento
function load(file, ...names) {
  const ctx = { console }; ctx.window = ctx; ctx.globalThis = ctx; vm.createContext(ctx);
  vm.runInContext(fs.readFileSync(path.join(ROOT, 'data', file), 'utf8'), ctx);
  return names.map((n) => ctx[n]);
}
const clean = (s, n = 1600) => String(s || '').replace(/<[^>]+>/g, ' ').replace(/[#*_`>]+/g, ' ').replace(/\s+/g, ' ').trim().slice(0, n);
const list = (a) => (Array.isArray(a) ? a.filter(Boolean).join(', ') : '');
const docs = [];
const [articles] = load('winepedia_articles.js', 'WINEPEDIA_ARTICLES');
for (const a of articles) docs.push({ t: 'art', id: a.id, ti: a.title_es, te: a.title_en, k: list(a.tags) + ' ' + list(a.related_grapes) + ' ' + list(a.related_regions),
  es: clean(a.summary_es + ' ' + list(a.key_takeaways_es) + ' ' + a.content_es), en: clean(a.summary_en + ' ' + list(a.key_takeaways_en) + ' ' + a.content_en) });
const [cards] = load('study_cards.js', 'STUDY_CARDS');
for (const c of cards) docs.push({ t: 'card', id: c.id, ti: clean(c.question_es, 160), te: clean(c.question_en || c.question_es, 160), k: c.category + ' ' + (c.standard || ''),
  es: clean(c.answer_es + ' ' + c.solution_es, 900), en: clean((c.answer_en || c.answer_es) + ' ' + (c.solution_en || c.solution_es), 900) });
const [grapes] = load('grape_varieties.js', 'GRAPE_VARIETIES_DATA');
for (const g of grapes) {
  const o = g.organoleptic_profile || {};
  const struct = [['Acidez', o.acidity], ['tanino', o.tannin], ['alcohol', o.alcohol], ['cuerpo', o.body]]
    .filter(([, v]) => v).map(([k, v]) => `${k} ${v}`).join('; ');
  const aromas = [o.aromas_primary, o.aromas_secondary, o.aromas_tertiary].map(list).filter(Boolean).join('; ');
  const prof = (struct ? struct + '. ' : '') + (aromas ? 'Aromas: ' + aromas + '.' : '');
  docs.push({ t: 'grape', id: g.id, ti: g.name, te: g.name, k: list(g.synonyms) + ' ' + (g.origin || '') + ' ' + g.color,
    es: clean(`${g.desc_es || ''} Origen: ${g.origin || ''}. ${prof} ${g.sommelier_note_es || ''}`), en: clean(`${g.desc_en || ''} Origin: ${g.origin || ''}. ${prof} ${g.sommelier_note_en || ''}`) });
}
const [producers] = load('iconic_producers.js', 'ICONIC_PRODUCERS');
for (const p of Object.values(producers)) {
  const t = clean(`${p.name}. ${p.region}, ${p.country}. ${p.classification || ''}. Fundada en ${p.foundation_year || '?'} (${p.founder_or_family || ''}). Variedades: ${list(p.main_varieties)}. ` +
    `Vinos: ${(p.signature_cuvees || []).map((c) => c.name + ' (' + (c.style || '') + ')').join('; ')}. Terruño: ${p.viticulture_and_terroir || ''} Elaboración: ${p.winemaking_philosophy || ''} ` +
    `Añadas legendarias: ${list(p.legendary_vintages)}. Consejo: ${p.sommelier_tip || ''}`);
  docs.push({ t: 'prod', id: p.id, ti: p.name, te: p.name, k: `${p.region} ${p.subregion || ''} ${p.country}`, es: t, en: t });
}
const regions = JSON.parse(fs.readFileSync(path.join(ROOT, 'data', 'wine_regions.min.geojson'), 'utf8'));
for (const f of regions.features) {
  const r = f.properties || {};
  const t = clean(`${r.name}: ${r.category || ''} de ${r.region || ''}${r.country ? ', ' + r.country : ''}. Uvas tintas: ${r.grapes_red || '-'}. Uvas blancas: ${r.grapes_white || '-'}. ` +
    `${r.description || r.desc_es || ''} Municipios: ${list((r.munis || []).slice(0, 25))}.`, 1200);
  docs.push({ t: 'reg', id: r.id, ti: r.name, te: r.name, k: `${r.category || ''} ${r.region || ''} ${r.country || ''}`, es: t, en: t });
}
const [pairing] = load('pairing_rules.js', 'PAIRING_RULES');
for (const [gk, group] of Object.entries(pairing || {})) {
  if (!group || typeof group !== 'object') continue;
  for (const [rk, rule] of Object.entries(group)) {
    if (!rule || typeof rule !== 'object') continue;
    const text = clean(Object.entries(rule).filter(([k]) => !/_en$/.test(k)).map(([, v]) => (typeof v === 'string' ? v : JSON.stringify(v))).join('. '), 1200);
    docs.push({ t: 'pair', id: `${gk}_${rk}`, ti: rule.name_es || rule.name || rk, te: rule.name_en || rule.name_es || rk, k: 'maridaje armonía pairing ' + gk, es: text, en: text });
  }
}
fs.mkdirSync(path.join(WWW, 'knowledge'), { recursive: true });
fs.writeFileSync(path.join(WWW, 'knowledge/index.json'), JSON.stringify({ built: new Date().toISOString(), docs }));
const counts = docs.reduce((m, d) => ((m[d.t] = (m[d.t] || 0) + 1), m), {});
log('índice de conocimiento:', JSON.stringify(counts));

// ---------------------------------------------------------------- 6. Tailwind compilado
execFileSync(path.join(NM, '.bin/tailwindcss'), ['-c', 'tailwind.config.cjs', '-i', 'src/css/tailwind.in.css',
  '-o', 'www/vendor/tailwind.css', '--minify'], { cwd: MOBILE, stdio: ['ignore', 'ignore', 'inherit'] });
log('Tailwind compilado');

// ---------------------------------------------------------------- 7. iOS: URL scheme de Google Sign-In
// El SDK de Google vuelve a la app por el client ID invertido (com.googleusercontent.apps.XXXX).
{
  const plist = path.join(MOBILE, 'ios/SebastIAnus/SebastIAnus/Info.plist');
  const iosId = GOOGLE_IOS_CLIENT_ID;
  if (iosId && fs.existsSync(plist)) {
    const scheme = iosId.split('.').reverse().join('.');
    let xml = fs.readFileSync(plist, 'utf8');
    xml = xml.replace(/\t<key>CFBundleURLTypes<\/key>\n\t<array>[\s\S]*?\n\t<\/array>\n/, '');   // regenera el bloque
    const block = `\t<key>CFBundleURLTypes</key>\n\t<array>\n\t\t<dict>\n\t\t\t<key>CFBundleURLSchemes</key>\n\t\t\t<array>\n\t\t\t\t<string>${scheme}</string>\n\t\t\t</array>\n\t\t</dict>\n\t</array>\n`;
    fs.writeFileSync(plist, xml.replace(/<dict>\n/, (m) => m + block));
    log('iOS: URL scheme de Google', scheme);
  }
}

const size = (d) => fs.readdirSync(d, { withFileTypes: true }).reduce((s, e) => s + (e.isDirectory() ? size(path.join(d, e.name)) : fs.statSync(path.join(d, e.name)).size), 0);
log(`www listo: ${(size(WWW) / 1048576).toFixed(1)} MB`);
