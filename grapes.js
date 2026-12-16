// WINE³ai — Grape Varieties Explorer Application Logic

const I18N = {
  en: {
    brandTitle: "WINE³ai",
    brandSubtitle: "Grape Varieties & Terroir Explorer",
    navMap: "Wine Map",
    lblBasemap: "Reference Basemap",
    lblColorFilter: "Grape Color:",
    colorAll: "All",
    colorRed: "🔴 Red",
    colorWhite: "⚪ White",
    lblCountryFilter: "Country:",
    optCountryAll: "🌍 All Countries (57)",
    lblStyleFilter: "Wine Style:",
    optStyleAll: "All Wine Styles",
    optStyleStill: "🍷 Still Wine (Tranquilo)",
    optStyleSparkling: "🥂 Sparkling (Espumoso / Método Tradicional)",
    optStyleFortified: "🍯 Fortified & Dessert (Generoso / Dulce)",
    lblBlendFilter: "Production Type:",
    optBlendAll: "All Production Types",
    optBlendMono: "🍇 Monovarietal Focus (Single Variety)",
    optBlendCoupage: "🍷 Blends / Coupage (Assemblage)",
    lblSearchVariety: "Search Variety:",
    searchPlaceholder: "Search variety (e.g. Tempranillo, Pinot Noir...)",
    lblMatrixTitle: "Grape Varieties Catalog",
    optSortAlpha: "🔤 A-Z (Alphabetical)",
    optSortRegions: "📊 Most Appellations",
    btnMatrixExpand: "↕️ Expand Grid",
    btnMatrixCollapse: "↕️ Collapse Grid",
    noMatrixMatches: "No grape varieties match the selected filters.",
    btnClearFilters: "Reset All Filters",
    lblPopularGrapes: "Quick Select:",
    lblStatCountries: "Countries",
    lblStatRegions: "Appellations",
    lblStatMonovarietal: "Single Varietal Eligible",
    lblSynonyms: "Regional Synonyms:",
    noSynonyms: "No major synonyms recorded",
    origin: "Origin:",
    titleDonutChart: "Geographic Distribution by Country",
    subDonutChart: "Interactive share of appellations cultivating this variety",
    lblResetFilter: "Show All Countries",
    titleStylesChart: "Production Profiles & Blend Typology",
    subStylesChart: "Still vs. Sparkling vs. Fortified and Monovarietal vs. Blends",
    lblStylesTitle: "Wine Styles Distribution",
    lblLegStill: "Still Wine",
    lblLegSparkling: "Sparkling",
    lblLegFortified: "Fortified & Dessert",
    lblBlendTitle: "Blend & Varietal Focus",
    lblLegMono: "Single Varietal (Monovarietal)",
    lblLegBlend: "Traditional Blends (Coupage)",
    lblBenchmarkTitle: "Benchmark Appellations:",
    titleMapSection: "Geospatial Distribution Map",
    subMapSection: "Interactive locations of all authorized wine appellations cultivating this grape",
    lblPillCultivated: "📍 Cultivated Area",
    titleTableSection: "Authorized Appellations Directory",
    subTableSection: "Detailed list of wine regions, legal requirements, and wine styles",
    tableFilterPlaceholder: "Filter appellations or country...",
    appellationsFound: "Appellations",
    thCountry: "Country",
    thAppellation: "Appellation",
    thCategory: "Classification",
    thRegion: "Territory / Basin",
    thRole: "Presence & Requirement",
    thStyles: "Wine Styles",
    thActions: "Explore",
    btnViewMap: "🗺️ Zoom Map",
    btnPliego: "📄 Specs (PDF)",
    lblClearBoundary: "Clear boundary",
    lblActiveBoundary: "Active Boundary",
    btnOpenWineMap: "🗺️ Open in Wine Map",
    redBadge: "🔴 Red Variety",
    whiteBadge: "⚪ White Variety",
    noRegionsFound: "No appellations found for this selection.",
    lblTabPeriodic: "WINE³ Periodic Table",
    lblTabCatalog: "Full Catalog",
    badgePeriodicCount: "81 Elements · 9×9",
    badgeCatalogCount: "712 Varieties",
    lblAromaFilterTitle: "Le Nez du Vin Sensory Filter:",
    optAromaAll: "✨ All Aromas (54 descriptors)",
    lblClearAroma: "Clear Aroma",
    lblPeriodicMainTitle: "The Periodic Table of Wine & Terroir",
    lblPeriodicDesc: "Atomic 9×9 Matrix (81 Elements = 3 Macro-Styles × 3 Macro-Climates) calibrated with the 54 Aromas of Le Nez du Vin. Click any chemical element to trigger its terroir and geospatial analysis.",
    lblHeroAromas: "👃 Key Aromas (Le Nez du Vin):",
    noAromasRecorded: "Sensory aroma profile in calibration",
    aromaShowing: "Showing varieties expressing aroma: ",
    btnAromaReset: "Show all grapes",
    lblAnatomyTitle: "How to read each tile in the Periodic Table?",
    lblToggleAnatomyHide: "✕ Hide Guide",
    lblToggleAnatomyShow: "👁️ Show Guide"
  },
  es: {
    brandTitle: "WINE³ai",
    brandSubtitle: "Explorador de Variedades de Uva y Terruño",
    navMap: "Mapa",
    lblBasemap: "Mapa de referencia",
    lblColorFilter: "Color de Uva:",
    colorAll: "Todas",
    colorRed: "🔴 Tinta",
    colorWhite: "⚪ Blanca",
    lblCountryFilter: "País:",
    optCountryAll: "🌍 Todos los Países (57)",
    lblStyleFilter: "Estilo de Vino:",
    optStyleAll: "Todos los Estilos",
    optStyleStill: "🍷 Vino Tranquilo",
    optStyleSparkling: "🥂 Espumoso (Método Tradicional)",
    optStyleFortified: "🍯 Generoso y Dulce",
    lblBlendFilter: "Tipo de Elaboración:",
    optBlendAll: "Todos los Tipos",
    optBlendMono: "🍇 Enfoque Monovarietal (Varietales)",
    optBlendCoupage: "🍷 Mezclas / Ensamblajes (Coupage)",
    lblSearchVariety: "Buscar Variedad:",
    searchPlaceholder: "Buscar variedad (ej. Tempranillo, Pinot Noir...)",
    lblMatrixTitle: "Catálogo de Variedades",
    optSortAlpha: "🔤 A-Z (Alfabético)",
    optSortRegions: "📊 Mayor Presencia",
    btnMatrixExpand: "↕️ Expandir Matriz",
    btnMatrixCollapse: "↕️ Reducir Matriz",
    noMatrixMatches: "No se encontraron variedades con los filtros seleccionados.",
    btnClearFilters: "Restablecer Filtros",
    lblPopularGrapes: "Selección Rápida:",
    lblStatCountries: "Países",
    lblStatRegions: "Denominaciones",
    lblStatMonovarietal: "Aptitud Monovarietal",
    lblSynonyms: "Sinónimos Regionales:",
    noSynonyms: "Sin sinónimos principales registrados",
    origin: "Origen:",
    titleDonutChart: "Distribución Geográfica por País",
    subDonutChart: "Porcentaje interactivo de denominaciones que cultivan esta variedad",
    lblResetFilter: "Mostrar Todos los Países",
    titleStylesChart: "Perfiles de Producción y Tipología de Mezcla",
    subStylesChart: "Vino tranquilo vs. espumoso vs. generoso y monovarietales vs. ensamblajes",
    lblStylesTitle: "Distribución de Estilos de Vino",
    lblLegStill: "Vino Tranquilo",
    lblLegSparkling: "Espumoso",
    lblLegFortified: "Generoso y Dulce",
    lblBlendTitle: "Enfoque de Elaboración",
    lblLegMono: "Monovarietal (Varietal)",
    lblLegBlend: "Mezcla Tradicional (Coupage)",
    lblBenchmarkTitle: "Denominaciones Emblemáticas:",
    titleMapSection: "Mapa de Distribución Geoespacial",
    subMapSection: "Localización interactiva de las denominaciones oficiales donde está autorizada",
    lblPillCultivated: "📍 Zona de Cultivo",
    titleTableSection: "Directorio de Denominaciones Autorizadas",
    subTableSection: "Relación detallada de zonas vitivinícolas, requisitos legales y estilos",
    tableFilterPlaceholder: "Filtrar por denominación o país...",
    appellationsFound: "Denominaciones",
    thCountry: "País",
    thAppellation: "Denominación",
    thCategory: "Clasificación",
    thRegion: "Territorio / Cuenca",
    thRole: "Presencia y Requisito",
    thStyles: "Estilos de Vino",
    thActions: "Explorar",
    btnViewMap: "🗺️ Ver en Mapa",
    btnPliego: "📄 Pliego (PDF)",
    lblClearBoundary: "Quitar límite",
    lblActiveBoundary: "Límite Activo",
    btnOpenWineMap: "🗺️ Ver en Mapa General",
    redBadge: "🔴 Variedad Tinta",
    whiteBadge: "⚪ Variedad Blanca",
    noRegionsFound: "No se encontraron denominaciones para esta selección.",
    lblTabPeriodic: "Tabla Periódica WINE³",
    lblTabCatalog: "Catálogo Completo",
    badgePeriodicCount: "81 Elementos · 9×9",
    badgeCatalogCount: "712 Variedades",
    lblAromaFilterTitle: "Filtro Sensorial Le Nez du Vin:",
    optAromaAll: "✨ Todos los Aromas (54 descriptores)",
    lblClearAroma: "Quitar Aroma",
    lblPeriodicMainTitle: "Tabla Periódica del Vino y Terruño",
    lblPeriodicDesc: "Matriz Atómica 9×9 (81 Elementos = 3 Macro-Estilos × 3 Macro-Climas) calibrada con los 54 Aromas de Le Nez du Vin. Haz clic en un elemento químico para activar su análisis y mapa geoespacial.",
    lblHeroAromas: "👃 Descriptores Aromáticos (Le Nez du Vin):",
    noAromasRecorded: "Perfil sensorial en calibración",
    aromaShowing: "Mostrando variedades con aroma a: ",
    btnAromaReset: "Ver todas las uvas",
    lblAnatomyTitle: "¿Cómo leer cada casilla de la Tabla Periódica?",
    lblToggleAnatomyHide: "✕ Ocultar Guía",
    lblToggleAnatomyShow: "👁️ Mostrar Guía"
  }
};

const BASEMAP_STYLES = {
  voyager: 'https://basemaps.cartocdn.com/gl/voyager-gl-style/style.json',
  positron: 'https://basemaps.cartocdn.com/gl/positron-gl-style/style.json',
  dark: 'https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json',
  satellite: {
    version: 8,
    sources: {
      'esri-satellite': {
        type: 'raster',
        tiles: ['https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}'],
        tileSize: 256
      }
    },
    layers: [{ id: 'esri-sat', type: 'raster', source: 'esri-satellite' }]
  },
  topo: {
    version: 8,
    sources: {
      'opentopo': {
        type: 'raster',
        tiles: ['https://tile.opentopomap.org/{z}/{x}/{y}.png'],
        tileSize: 256
      }
    },
    layers: [{ id: 'opentopo-layer', type: 'raster', source: 'opentopo' }]
  }
};

const PALETTE = [
  '#991B1B', '#D97706', '#2563EB', '#059669', '#7C3AED',
  '#DB2777', '#EA580C', '#0891B2', '#4F46E5', '#65A30D',
  '#475569', '#B45309', '#047857', '#6D28D9', '#BE185D'
];

const ALL_COUNTRIES = [
  { key: 'Alemania', en: 'Germany', es: 'Alemania', flag: '🇩🇪' },
  { key: 'Argelia', en: 'Algeria', es: 'Argelia', flag: '🇩🇿' },
  { key: 'Argentina', en: 'Argentina', es: 'Argentina', flag: '🇦🇷' },
  { key: 'Armenia', en: 'Armenia', es: 'Armenia', flag: '🇦🇲' },
  { key: 'Australia', en: 'Australia', es: 'Australia', flag: '🇦🇺' },
  { key: 'Austria', en: 'Austria', es: 'Austria', flag: '🇦🇹' },
  { key: 'Azerbaiyán', en: 'Azerbaijan', es: 'Azerbaiyán', flag: '🇦🇿' },
  { key: 'Bélgica', en: 'Belgium', es: 'Bélgica', flag: '🇧🇪' },
  { key: 'Bolivia', en: 'Bolivia', es: 'Bolivia', flag: '🇧🇴' },
  { key: 'Bosnia y Herzegovina', en: 'Bosnia and Herzegovina', es: 'Bosnia y Herzegovina', flag: '🇧🇦' },
  { key: 'Brasil', en: 'Brazil', es: 'Brasil', flag: '🇧🇷' },
  { key: 'Bulgaria', en: 'Bulgaria', es: 'Bulgaria', flag: '🇧🇬' },
  { key: 'Canadá', en: 'Canada', es: 'Canadá', flag: '🇨🇦' },
  { key: 'Chile', en: 'Chile', es: 'Chile', flag: '🇨🇱' },
  { key: 'China', en: 'China', es: 'China', flag: '🇨🇳' },
  { key: 'Colombia', en: 'Colombia', es: 'Colombia', flag: '🇨🇴' },
  { key: 'Chipre', en: 'Cyprus', es: 'Chipre', flag: '🇨🇾' },
  { key: 'Croacia', en: 'Croatia', es: 'Croacia', flag: '🇭🇷' },
  { key: 'Dinamarca', en: 'Denmark', es: 'Dinamarca', flag: '🇩🇰' },
  { key: 'Eslovaquia', en: 'Slovakia', es: 'Eslovaquia', flag: '🇸🇰' },
  { key: 'Eslovenia', en: 'Slovenia', es: 'Eslovenia', flag: '🇸🇮' },
  { key: 'España', en: 'Spain', es: 'España', flag: '🇪🇸' },
  { key: 'Estados Unidos', en: 'United States', es: 'Estados Unidos', flag: '🇺🇸' },
  { key: 'Francia', en: 'France', es: 'Francia', flag: '🇫🇷' },
  { key: 'Georgia', en: 'Georgia', es: 'Georgia', flag: '🇬🇪' },
  { key: 'Grecia', en: 'Greece', es: 'Grecia', flag: '🇬🇷' },
  { key: 'Hungría', en: 'Hungary', es: 'Hungría', flag: '🇭🇺' },
  { key: 'India', en: 'India', es: 'India', flag: '🇮🇳' },
  { key: 'Israel', en: 'Israel', es: 'Israel', flag: '🇮🇱' },
  { key: 'Italia', en: 'Italy', es: 'Italia', flag: '🇮🇹' },
  { key: 'Japón', en: 'Japan', es: 'Japón', flag: '🇯🇵' },
  { key: 'Líbano', en: 'Lebanon', es: 'Líbano', flag: '🇱🇧' },
  { key: 'Luxemburgo', en: 'Luxembourg', es: 'Luxemburgo', flag: '🇱🇺' },
  { key: 'Macedonia del Norte', en: 'North Macedonia', es: 'Macedonia del Norte', flag: '🇲🇰' },
  { key: 'Malta', en: 'Malta', es: 'Malta', flag: '🇲🇹' },
  { key: 'Marruecos', en: 'Morocco', es: 'Marruecos', flag: '🇲🇦' },
  { key: 'México', en: 'Mexico', es: 'México', flag: '🇲🇽' },
  { key: 'Moldavia', en: 'Moldova', es: 'Moldavia', flag: '🇲🇩' },
  { key: 'Montenegro', en: 'Montenegro', es: 'Montenegro', flag: '🇲🇪' },
  { key: 'Nueva Zelanda', en: 'New Zealand', es: 'Nueva Zelanda', flag: '🇳🇿' },
  { key: 'Países Bajos', en: 'Netherlands', es: 'Países Bajos', flag: '🇳🇱' },
  { key: 'Perú', en: 'Peru', es: 'Perú', flag: '🇵🇪' },
  { key: 'Polonia', en: 'Poland', es: 'Polonia', flag: '🇵🇱' },
  { key: 'Portugal', en: 'Portugal', es: 'Portugal', flag: '🇵🇹' },
  { key: 'Reino Unido', en: 'United Kingdom', es: 'Reino Unido', flag: '🇬🇧' },
  { key: 'República Checa', en: 'Czech Republic', es: 'República Checa', flag: '🇨🇿' },
  { key: 'Rumanía', en: 'Romania', es: 'Rumanía', flag: '🇷🇴' },
  { key: 'Serbia', en: 'Serbia', es: 'Serbia', flag: '🇷🇸' },
  { key: 'Sudáfrica', en: 'South Africa', es: 'Sudáfrica', flag: '🇿🇦' },
  { key: 'Suecia', en: 'Sweden', es: 'Suecia', flag: '🇸🇪' },
  { key: 'Suiza', en: 'Switzerland', es: 'Suiza', flag: '🇨🇭' },
  { key: 'Tailandia', en: 'Thailand', es: 'Tailandia', flag: '🇹🇭' },
  { key: 'Túnez', en: 'Tunisia', es: 'Túnez', flag: '🇹🇳' },
  { key: 'Turquía', en: 'Turkey', es: 'Turquía', flag: '🇹🇷' },
  { key: 'Ucrania', en: 'Ukraine', es: 'Ucrania', flag: '🇺🇦' },
  { key: 'Uruguay', en: 'Uruguay', es: 'Uruguay', flag: '🇺🇾' },
  { key: 'Vietnam', en: 'Vietnam', es: 'Vietnam', flag: '🇻🇳' }
];

let currentLang = 'en';
let allGrapes = [];
let selectedGrapeObj = null;
let activeCountryFilter = null;
let map = null;

// Periodic Table & Aroma Engine State
let activeViewMode = 'periodic'; // 'periodic' | 'catalog'
let activeAromaFilter = 'all';

// Option A: Dynamic full region polygon loading & caching
let fullRegionsPromise = null;
let fullRegionsIndex = null;
let activeRegionPolygon = null;
let activeMapPopup = null;

// Initialize Application
async function initApplication() {
  try {
    initMap();
  } catch (err) {
    console.warn("MapLibre init notice:", err);
  }
  await loadGrapeData();
  populateCountryFilter();
  populateAromaFilter();
  setupEventListeners();
  renderPeriodicTable();
  renderVarietyMatrix();
  selectGrape('Tempranillo');

  // Background preload full boundary geometries in idle time (does not block initial load)
  setTimeout(() => {
    ensureFullRegionsLoaded().catch(err => console.warn("Background preload info:", err));
  }, 600);
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', initApplication);
} else {
  initApplication();
}

function initMap() {
  map = new maplibregl.Map({
    container: 'grape-map',
    style: BASEMAP_STYLES.dark,
    center: [10.0, 47.0],
    zoom: 4.2
  });

  map.addControl(new maplibregl.NavigationControl({ showCompass: true }), 'top-right');
}

async function loadGrapeData() {
  if (typeof window.GRAPE_VARIETIES_DATA !== 'undefined' && window.GRAPE_VARIETIES_DATA) {
    allGrapes = window.GRAPE_VARIETIES_DATA;
  } else {
    try {
      const resp = await fetch('data/grape_varieties.json');
      allGrapes = await resp.json();
    } catch (e) {
      console.error("Could not load grape varieties json:", e);
    }
  }
}

function populateCountryFilter() {
  const select = document.getElementById('country-filter');
  if (!select) return;
  const currentVal = select.value || 'all';
  select.innerHTML = '';

  const optAll = document.createElement('option');
  optAll.value = 'all';
  optAll.id = 'opt-country-all';
  optAll.textContent = I18N[currentLang].optCountryAll;
  select.appendChild(optAll);

  const sorted = [...ALL_COUNTRIES].sort((a, b) => {
    const nameA = currentLang === 'es' ? a.es : a.en;
    const nameB = currentLang === 'es' ? b.es : b.en;
    return nameA.localeCompare(nameB);
  });

  sorted.forEach(c => {
    const opt = document.createElement('option');
    opt.value = c.key;
    const name = currentLang === 'es' ? c.es : c.en;
    opt.textContent = `${c.flag} ${name}`;
    select.appendChild(opt);
  });

  select.value = currentVal;
}

function getFilteredGrapes() {
  const colorFilter = document.querySelector('#color-filter-group .seg-btn.active')?.dataset.color || 'all';
  const countryFilter = document.getElementById('country-filter')?.value || 'all';
  const styleFilter = document.getElementById('style-filter')?.value || 'all';
  const blendFilter = document.getElementById('blend-filter')?.value || 'all';
  const searchQuery = (document.getElementById('grape-search')?.value || '').toLowerCase().trim();

  return allGrapes.filter(g => {
    // 1. Color filter
    if (colorFilter !== 'all' && g.color !== colorFilter) {
      return false;
    }

    // 2. Country filter
    if (countryFilter !== 'all') {
      const matchCountry = g.countries_breakdown && g.countries_breakdown.some(c => 
        c.country === countryFilter || c.country_es === countryFilter || c.country_en === countryFilter
      );
      if (!matchCountry) return false;
    }

    // 3. Style filter
    if (styleFilter !== 'all') {
      if (!g.styles_breakdown || (g.styles_breakdown[styleFilter] || 0) === 0) {
        return false;
      }
    }

    // 4. Blend filter
    if (blendFilter !== 'all') {
      if (!g.blend_breakdown || (g.blend_breakdown[blendFilter] || 0) === 0) {
        return false;
      }
    }

    // 5. Search query
    if (searchQuery) {
      const matchName = g.name.toLowerCase().includes(searchQuery);
      const matchSyn = g.synonyms && g.synonyms.some(s => s.toLowerCase().includes(searchQuery));
      if (!matchName && !matchSyn) return false;
    }

    return true;
  });
}

function renderVarietyMatrix() {
  const container = document.getElementById('variety-matrix-grid');
  const counter = document.getElementById('matrix-counter');
  if (!container) return;

  const filtered = getFilteredGrapes();
  const t = I18N[currentLang];

  if (counter) {
    counter.textContent = currentLang === 'es'
      ? `Mostrando ${filtered.length} de ${allGrapes.length} variedades`
      : `Showing ${filtered.length} of ${allGrapes.length} varieties`;
  }

  container.innerHTML = '';

  if (filtered.length === 0) {
    const empty = document.createElement('div');
    empty.className = 'matrix-empty-state';
    empty.innerHTML = `
      <p>${t.noMatrixMatches}</p>
      <button type="button" class="btn-clear-filters" id="btn-matrix-clear">${t.btnClearFilters}</button>
    `;
    container.appendChild(empty);
    document.getElementById('btn-matrix-clear')?.addEventListener('click', resetAllFilters);
    return;
  }

  // Sort: Alphabetical (A-Z) by default, or by presence in appellations
  const sortMode = document.getElementById('matrix-sort-select')?.value || 'alpha';
  const sorted = [...filtered].sort((a, b) => {
    if (sortMode === 'regions') {
      if (b.total_regions !== a.total_regions) {
        return b.total_regions - a.total_regions;
      }
    }
    return a.name.localeCompare(b.name, currentLang, { sensitivity: 'base' });
  });

  sorted.forEach(g => {
    const btn = document.createElement('button');
    const isSelected = selectedGrapeObj && (selectedGrapeObj.name.toLowerCase() === g.name.toLowerCase() || selectedGrapeObj.id === g.id);
    btn.className = `variety-card ${g.color} ${isSelected ? 'active' : ''}`;
    btn.dataset.name = g.name;

    const flags = (g.countries_breakdown || []).slice(0, 3).map(c => c.flag).join(' ');
    const regLabel = currentLang === 'es' ? 'reg.' : 'reg.';

    btn.innerHTML = `
      <div class="vcard-top">
        <span class="vcard-color-dot ${g.color}"></span>
        <span class="vcard-name" title="${g.name}">${g.name}</span>
      </div>
      <div class="vcard-meta">
        <span class="vcard-regions">${g.total_regions} ${regLabel}</span>
        <span class="vcard-flags" title="${(g.countries_breakdown || []).map(c => c.country).join(', ')}">${flags}</span>
      </div>
    `;

    btn.addEventListener('click', () => {
      selectGrape(g.name);
    });

    container.appendChild(btn);
  });
}

function resetAllFilters() {
  document.querySelectorAll('#color-filter-group .seg-btn').forEach(b => {
    b.classList.toggle('active', b.dataset.color === 'all');
  });
  const countrySelect = document.getElementById('country-filter');
  if (countrySelect) countrySelect.value = 'all';
  const styleSelect = document.getElementById('style-filter');
  if (styleSelect) styleSelect.value = 'all';
  const blendSelect = document.getElementById('blend-filter');
  if (blendSelect) blendSelect.value = 'all';
  const searchInput = document.getElementById('grape-search');
  if (searchInput) searchInput.value = '';
  activeCountryFilter = null;

  renderVarietyMatrix();
  if (allGrapes.length > 0) {
    selectGrape('Tempranillo');
  }
}

function selectGrape(grapeName) {
  const match = allGrapes.find(g => g.name.toLowerCase() === grapeName.toLowerCase() || g.id === grapeName.toLowerCase());
  if (!match) return;

  selectedGrapeObj = match;
  clearActivePolygon(false);

  const countrySelect = document.getElementById('country-filter');
  if (countrySelect && countrySelect.value !== 'all') {
    activeCountryFilter = countrySelect.value;
  } else {
    activeCountryFilter = null;
  }

  renderHeroCard();
  renderDonutChart();
  renderStylesChart();
  updateMapRegions();
  renderTable();

  // Highlight active variety card in matrix and periodic table
  document.querySelectorAll('.variety-card').forEach(c => {
    c.classList.toggle('active', c.dataset.name === selectedGrapeObj.name);
  });
  document.querySelectorAll('.periodic-tile').forEach(tile => {
    const isAct = tile.dataset.name?.toLowerCase() === selectedGrapeObj.name.toLowerCase() ||
                  tile.dataset.id === selectedGrapeObj.id;
    tile.classList.toggle('active', isAct);
  });
}

function renderHeroCard() {
  if (!selectedGrapeObj) return;
  const g = selectedGrapeObj;
  const t = I18N[currentLang];

  const badge = document.getElementById('hero-color-badge');
  badge.textContent = g.color === 'red' ? t.redBadge : t.whiteBadge;
  badge.className = `hero-color-badge ${g.color === 'white' ? 'white-badge' : ''}`;

  document.getElementById('hero-grape-name').textContent = g.name;
  document.getElementById('hero-origin').innerHTML = `📍 ${t.origin} <span>${g.origin}</span>`;

  document.getElementById('stat-countries').textContent = g.countries_count;
  document.getElementById('stat-regions').textContent = g.total_regions;
  document.getElementById('stat-monovarietal').textContent = `${g.blend_breakdown.monovarietal_pct}%`;

  const desc = currentLang === 'es' ? g.desc_es : g.desc_en;
  document.getElementById('hero-description').textContent = desc;

  const synWrap = document.getElementById('hero-synonyms-chips');
  synWrap.innerHTML = '';
  if (g.synonyms && g.synonyms.length > 0) {
    g.synonyms.forEach(syn => {
      const sp = document.createElement('span');
      sp.className = 'syn-chip';
      sp.textContent = syn;
      synWrap.appendChild(sp);
    });
  } else {
    const sp = document.createElement('span');
    sp.className = 'syn-chip';
    sp.style.fontStyle = 'italic';
    sp.textContent = t.noSynonyms;
    synWrap.appendChild(sp);
  }

  // Render Aromas (Le Nez du Vin)
  const aromaWrap = document.getElementById('hero-aromas-chips');
  if (aromaWrap) {
    aromaWrap.innerHTML = '';
    let grapeAromas = [];

    // 1. Check in PERIODIC_TABLE_DATA first
    if (window.PERIODIC_TABLE_DATA && window.PERIODIC_TABLE_DATA.elements) {
      const ptEntry = window.PERIODIC_TABLE_DATA.elements.find(e => 
        e.id === g.id || e.name.toLowerCase() === g.name.toLowerCase()
      );
      if (ptEntry && ptEntry.aroma_ids && window.AROMAS_NEZ_DU_VIN) {
        grapeAromas = ptEntry.aroma_ids.map(num => 
          window.AROMAS_NEZ_DU_VIN.find(a => a.number === num)
        ).filter(Boolean);
      }
    }

    // 2. If still empty, check AROMAS_NEZ_DU_VIN grapes array
    if (grapeAromas.length === 0 && window.AROMAS_NEZ_DU_VIN) {
      grapeAromas = window.AROMAS_NEZ_DU_VIN.filter(a => 
        a.grapes && a.grapes.some(gr => gr === g.id || gr === g.name.toLowerCase())
      );
    }

    if (grapeAromas.length > 0) {
      grapeAromas.forEach(ar => {
        const chip = document.createElement('div');
        chip.className = 'aroma-chip';
        const aName = currentLang === 'es' ? ar.name_es : ar.name_en;
        chip.title = `${ar.family_es || ar.family}: ${ar.molecule}`;
        chip.innerHTML = `
          <span>${ar.icon}</span>
          <span class="aroma-chip-num">#${ar.number}</span>
          <span>${aName}</span>
          <span class="aroma-chip-chem">(${ar.molecule.split(',')[0]})</span>
        `;
        chip.addEventListener('click', () => {
          setAromaFilter(ar.number);
          if (activeViewMode !== 'periodic') {
            switchViewMode('periodic');
          }
          document.getElementById('periodic-table-wrapper')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
        });
        aromaWrap.appendChild(chip);
      });
    } else {
      const sp = document.createElement('span');
      sp.className = 'syn-chip';
      sp.style.fontStyle = 'italic';
      sp.textContent = t.noAromasRecorded;
      aromaWrap.appendChild(sp);
    }
  }

  // Render VIVC Genetic Pedigree & Lineage Module
  renderHeroPedigree();
}

/* ==========================================================================
   VIVC Genetic Pedigree & Lineage Tree Functions
   ========================================================================== */
function renderHeroPedigree() {
  const wrap = document.getElementById('hero-pedigree-wrap');
  if (!wrap) return;
  if (!selectedGrapeObj) {
    wrap.style.display = 'none';
    return;
  }

  const g = selectedGrapeObj;
  const pedigreeDb = window.GRAPE_PEDIGREE_DATA || {};

  // Find pedigree entry by id, name, or synonym
  const pKey = Object.keys(pedigreeDb).find(k => {
    const entry = pedigreeDb[k];
    if (k === g.id || entry.id === g.id) return true;
    if (entry.name.toLowerCase() === g.name.toLowerCase()) return true;
    if (g.name.toLowerCase().includes(entry.name.toLowerCase()) || entry.name.toLowerCase().includes(g.name.toLowerCase())) return true;
    return false;
  });

  const ped = pKey ? pedigreeDb[pKey] : null;

  if (!ped) {
    wrap.style.display = 'none';
    return;
  }

  wrap.style.display = 'block';
  wrap.innerHTML = '';

  const isEs = currentLang === 'es';
  const vivcUrl = `https://www.vivc.de/index.php?r=passport%2Fview&id=${ped.vivc_id}`;

  const card = document.createElement('div');
  card.className = 'pedigree-card';

  // Header with title and VIVC badge link
  const headEl = document.createElement('div');
  headEl.className = 'pedigree-header';
  headEl.innerHTML = `
    <div class="pedigree-title-wrap">
      <span class="pedigree-dna-icon">🧬</span>
      <div>
        <span class="pedigree-title">${isEs ? 'Linaje Genético & Pedigrí Oficial' : 'Official Genetic Lineage & Pedigree'}</span>
        <span class="pedigree-badge-type">${isEs ? ped.pedigree_type_es : ped.pedigree_type_en}</span>
      </div>
    </div>
    <a href="${vivcUrl}" target="_blank" rel="noopener noreferrer" class="vivc-passport-btn" title="${isEs ? 'Abrir pasaporte oficial en el catálogo internacional VIVC (Julius Kühn-Institut)' : 'Open official passport in VIVC international catalogue (Julius Kühn-Institut)'}">
      <span>VIVC #${ped.vivc_id}</span>
      <span class="vivc-arrow">↗</span>
    </a>
  `;
  card.appendChild(headEl);

  // Tree container
  const treeEl = document.createElement('div');
  treeEl.className = 'pedigree-tree-container';

  if (ped.parent1 && ped.parent2) {
    const parentsRow = document.createElement('div');
    parentsRow.className = 'pedigree-parents-row';

    const p1Card = createParentCard(ped.parent1, isEs ? 'PROGENITOR 1 (MADRE)' : 'PARENT 1 (MATERNAL)', isEs);
    const crossNode = document.createElement('div');
    crossNode.className = 'pedigree-cross-symbol';
    crossNode.innerHTML = `<span>✕</span><div class="cross-sub">${isEs ? 'Cruce Natural' : 'Natural Cross'}</div>`;
    const p2Card = createParentCard(ped.parent2, isEs ? 'PROGENITOR 2 (PADRE)' : 'PARENT 2 (PATERNAL)', isEs);

    parentsRow.appendChild(p1Card);
    parentsRow.appendChild(crossNode);
    parentsRow.appendChild(p2Card);
    treeEl.appendChild(parentsRow);

    // Connector arrow
    const arrowEl = document.createElement('div');
    arrowEl.className = 'pedigree-down-connector';
    arrowEl.innerHTML = '<span>↓</span>';
    treeEl.appendChild(arrowEl);

    // Child node (Current Grape)
    const childNode = document.createElement('div');
    childNode.className = 'pedigree-child-node';
    childNode.innerHTML = `
      <div class="pchild-badge">${isEs ? 'VARIEDAD RESULTANTE' : 'RESULTING VARIETY'}</div>
      <div class="pchild-name">★ ${ped.name} <span class="pchild-dot ${ped.color}"></span></div>
      <div class="pchild-meta">${ped.country_origin} · ${ped.species}</div>
    `;
    treeEl.appendChild(childNode);
  } else {
    // Ancestral founder grape (e.g. Pinot Noir, Cabernet Franc, Garnacha, Albariño)
    const founderNode = document.createElement('div');
    founderNode.className = 'pedigree-founder-node';
    founderNode.innerHTML = `
      <div class="founder-badge">👑 ${isEs ? 'VARIEDAD ANCESTRAL FUNDADORA' : 'ANCESTRAL FOUNDER VARIETY'}</div>
      <div class="founder-name">★ ${ped.name} <span class="pchild-dot ${ped.color}"></span></div>
      <div class="founder-desc">${isEs ? 'Pilar genético milenario domesticado de Vitis vinifera sin progenitores cruzados conocidos en los registros modernos.' : 'Millenary foundational genetic pillar of Vitis vinifera with no known crossed parents in modern registries.'}</div>
    `;
    treeEl.appendChild(founderNode);
  }

  card.appendChild(treeEl);

  // Mutations and Offspring (if any)
  if ((ped.mutations && ped.mutations.length > 0) || (ped.offspring && ped.offspring.length > 0)) {
    const relativesWrap = document.createElement('div');
    relativesWrap.className = 'pedigree-relatives-grid';

    if (ped.mutations && ped.mutations.length > 0) {
      const mutBox = document.createElement('div');
      mutBox.className = 'relative-box mutations-box';
      const mutItems = ped.mutations.map(m => `
        <div class="relative-item">
          <span class="rel-badge mut">${isEs ? 'Mutación Somática' : 'Somatic Mutation'}</span>
          <strong>${m.name}</strong> 
          <span class="rel-meta">(${m.year ? m.year + ' · ' : ''}${isEs ? m.place_es : m.place_en || ''}${m.vivc_id ? ' · VIVC #' + m.vivc_id : ''})</span>
          ${m.note_es ? `<div class="rel-note">${isEs ? m.note_es : m.note_en}</div>` : ''}
        </div>
      `).join('');
      mutBox.innerHTML = `
        <div class="rel-box-title">🌱 ${isEs ? 'Variantes y Mutaciones Clonales' : 'Clonal Variants & Mutations'}:</div>
        <div class="rel-box-content">${mutItems}</div>
      `;
      relativesWrap.appendChild(mutBox);
    }

    if (ped.offspring && ped.offspring.length > 0) {
      const offBox = document.createElement('div');
      offBox.className = 'relative-box offspring-box';
      const offItems = ped.offspring.map(o => `
        <span class="offspring-chip" ${o.vivc_id ? `title="VIVC #${o.vivc_id}"` : ''}>
          🌿 ${o.name}
        </span>
      `).join('');
      offBox.innerHTML = `
        <div class="rel-box-title">🌾 ${isEs ? 'Descendencia y Cruces Notables' : 'Notable Offspring & Crosses'}:</div>
        <div class="rel-box-chips">${offItems}</div>
      `;
      relativesWrap.appendChild(offBox);
    }

    card.appendChild(relativesWrap);
  }

  // Discovery / Ampelographic note
  const discoveryText = isEs ? ped.discovery_es : ped.discovery_en;
  if (discoveryText) {
    const noteEl = document.createElement('div');
    noteEl.className = 'pedigree-discovery-note';
    noteEl.innerHTML = `
      <span class="discovery-icon">🔬</span>
      <div class="discovery-text">
        <strong>${isEs ? 'Evidencia de Marcadores SSR & ADN:' : 'SSR DNA Markers Evidence:'}</strong> 
        ${discoveryText}
      </div>
    `;
    card.appendChild(noteEl);
  }

  wrap.appendChild(card);
}

function createParentCard(parent, roleLabel, isEs) {
  const card = document.createElement('div');
  const matchInDb = allGrapes.find(g => 
    (parent.id && (g.id === parent.id || g.name.toLowerCase() === parent.name.toLowerCase())) ||
    g.name.toLowerCase() === parent.name.toLowerCase()
  );

  card.className = `pedigree-parent-card ${parent.color} ${matchInDb ? 'clickable' : ''}`;
  card.title = matchInDb 
    ? (isEs ? `Haz clic para explorar ${parent.name} en el mapa y catálogo` : `Click to explore ${parent.name} in map and catalog`)
    : `${parent.name} (${parent.vivc_id ? 'VIVC #' + parent.vivc_id : ''})`;

  const origin = isEs ? parent.origin_es : parent.origin_en;
  card.innerHTML = `
    <div class="pparent-role">${roleLabel}</div>
    <div class="pparent-main">
      <span class="pparent-flag">${parent.flag || '🍇'}</span>
      <span class="pparent-name">${parent.name}</span>
      <span class="pparent-dot ${parent.color}"></span>
    </div>
    <div class="pparent-meta">
      <span>${origin || ''}</span>
      ${parent.vivc_id ? `<span class="pparent-vivc">VIVC #${parent.vivc_id}</span>` : ''}
    </div>
    ${matchInDb ? `<div class="pparent-hint">${isEs ? '👆 Clic para seleccionar variedad' : '👆 Click to select variety'}</div>` : ''}
  `;

  if (matchInDb) {
    card.addEventListener('click', () => {
      selectGrape(matchInDb.name);
      document.getElementById('grape-hero-card')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    });
  }

  return card;
}

/* Donut Chart SVG Rendering */
function renderDonutChart() {
  if (!selectedGrapeObj) return;
  const g = selectedGrapeObj;
  const t = I18N[currentLang];

  const svg = document.getElementById('donut-svg');
  svg.innerHTML = '';

  const legend = document.getElementById('donut-legend');
  legend.innerHTML = '';

  const total = g.total_regions;
  document.getElementById('donut-center-count').textContent = total;
  document.getElementById('donut-center-label').textContent = t.appellationsFound;

  const btnReset = document.getElementById('btn-reset-country-filter');
  btnReset.style.display = activeCountryFilter ? 'inline-flex' : 'none';

  const radius = 110;
  const strokeWidth = 38;
  const cx = 160;
  const cy = 160;
  const circumference = 2 * Math.PI * radius;

  let currentOffset = 0;

  g.countries_breakdown.forEach((item, index) => {
    const color = PALETTE[index % PALETTE.length];
    const pct = item.percentage / 100;
    const strokeDasharray = `${pct * circumference} ${(1 - pct) * circumference}`;
    const strokeDashoffset = -currentOffset;
    currentOffset += pct * circumference;

    const circle = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
    circle.setAttribute('cx', cx);
    circle.setAttribute('cy', cy);
    circle.setAttribute('r', radius);
    circle.setAttribute('fill', 'transparent');
    circle.setAttribute('stroke', color);
    circle.setAttribute('stroke-width', strokeWidth);
    circle.setAttribute('stroke-dasharray', strokeDasharray);
    circle.setAttribute('stroke-dashoffset', strokeDashoffset);
    circle.setAttribute('class', 'donut-slice');

    const countryName = currentLang === 'es' ? item.country_es : item.country_en;
    const title = document.createElementNS('http://www.w3.org/2000/svg', 'title');
    title.textContent = `${item.flag} ${countryName}: ${item.count} (${item.percentage}%)`;
    circle.appendChild(title);

    circle.addEventListener('click', () => {
      toggleCountryFilter(item.country);
    });

    svg.appendChild(circle);

    // Legend Row
    const row = document.createElement('div');
    row.className = `legend-row ${activeCountryFilter === item.country ? 'active' : ''}`;
    row.innerHTML = `
      <div class="legend-left">
        <span class="color-dot" style="background: ${color}"></span>
        <span>${item.flag} ${countryName}</span>
      </div>
      <span class="legend-pct">${item.percentage}% (${item.count})</span>
    `;
    row.addEventListener('click', () => {
      toggleCountryFilter(item.country);
    });
    legend.appendChild(row);
  });
}

function toggleCountryFilter(country) {
  const countrySelect = document.getElementById('country-filter');
  if (activeCountryFilter === country) {
    activeCountryFilter = null;
    if (countrySelect) countrySelect.value = 'all';
  } else {
    activeCountryFilter = country;
    if (countrySelect) countrySelect.value = country;
  }
  renderVarietyMatrix();
  renderDonutChart();
  updateMapRegions();
  renderTable();
}

function renderStylesChart() {
  if (!selectedGrapeObj) return;
  const g = selectedGrapeObj;
  const t = I18N[currentLang];
  const total = g.total_regions || 1;

  const still = g.styles_breakdown.still || 0;
  const sparkling = g.styles_breakdown.sparkling || 0;
  const fortified = g.styles_breakdown.fortified_sweet || 0;

  const stillPct = Math.round((still / total) * 100);
  const sparkPct = Math.round((sparkling / total) * 100);
  const fortPct = Math.max(0, 100 - stillPct - sparkPct);

  document.getElementById('seg-still').style.width = `${stillPct}%`;
  document.getElementById('seg-sparkling').style.width = `${sparkPct}%`;
  document.getElementById('seg-fortified').style.width = `${fortPct}%`;

  document.getElementById('styles-meta').textContent = 
    `${t.lblLegStill}: ${still} (${stillPct}%) | ${t.lblLegSparkling}: ${sparkling} (${sparkPct}%) | ${t.lblLegFortified}: ${fortified} (${fortPct}%)`;

  const monoPct = g.blend_breakdown.monovarietal_pct || 0;
  const blendPct = g.blend_breakdown.blend_pct || 0;

  document.getElementById('seg-mono').style.width = `${monoPct}%`;
  document.getElementById('seg-blend').style.width = `${blendPct}%`;

  document.getElementById('blend-meta').textContent = 
    `${t.lblLegMono}: ${monoPct}% | ${t.lblLegBlend}: ${blendPct}%`;

  // Benchmark text highlight
  const benchmarkWrap = document.getElementById('lbl-benchmark-desc');
  const benchmarkRegions = g.regions.filter(r => r.pct && r.pct >= 70).slice(0, 4);
  if (benchmarkRegions.length > 0) {
    const listNames = benchmarkRegions.map(r => `${r.name} (${r.pct}%)`).join(', ');
    benchmarkWrap.textContent = listNames;
  } else {
    benchmarkWrap.textContent = g.regions.slice(0, 3).map(r => `${r.name} (${r.country})`).join(', ');
  }
}

/* Option A: Hybrid Vector Polygons Loader & MapLibre Integration */
async function ensureFullRegionsLoaded() {
  if (fullRegionsIndex) return fullRegionsIndex;
  if (!fullRegionsPromise) {
    fullRegionsPromise = (async () => {
      let data = null;
      if (typeof WINE_REGIONS_DATA !== 'undefined' && WINE_REGIONS_DATA) {
        data = WINE_REGIONS_DATA;
      } else if (typeof window !== 'undefined' && typeof window.WINE_REGIONS_DATA !== 'undefined' && window.WINE_REGIONS_DATA) {
        data = window.WINE_REGIONS_DATA;
      } else if (typeof SPAIN_WINE_DATA !== 'undefined' && SPAIN_WINE_DATA) {
        data = SPAIN_WINE_DATA;
      } else if (typeof window !== 'undefined' && typeof window.SPAIN_WINE_DATA !== 'undefined' && window.SPAIN_WINE_DATA) {
        data = window.SPAIN_WINE_DATA;
      } else {
        try {
          const resp = await fetch('data/wine_regions.min.geojson');
          if (resp.ok) {
            data = await resp.json();
          }
        } catch (e) {
          console.warn("GeoJSON fetch deferred or fallback required:", e);
        }
        if (!data) {
          await new Promise((resolve) => {
            const script = document.createElement('script');
            script.src = 'data/wine_regions.min.js';
            script.onload = resolve;
            script.onerror = resolve;
            document.head.appendChild(script);
          });
          if (typeof WINE_REGIONS_DATA !== 'undefined' && WINE_REGIONS_DATA) {
            data = WINE_REGIONS_DATA;
          } else if (typeof window !== 'undefined' && typeof window.WINE_REGIONS_DATA !== 'undefined') {
            data = window.WINE_REGIONS_DATA;
          } else if (typeof SPAIN_WINE_DATA !== 'undefined' && SPAIN_WINE_DATA) {
            data = SPAIN_WINE_DATA;
          } else if (typeof window !== 'undefined' && typeof window.SPAIN_WINE_DATA !== 'undefined') {
            data = window.SPAIN_WINE_DATA;
          }
        }
      }

      const byId = new Map();
      const byName = new Map();
      if (data && data.features) {
        for (let i = 0; i < data.features.length; i++) {
          const f = data.features[i];
          if (f.properties) {
            if (f.properties.id) byId.set(f.properties.id, f);
            if (f.properties.name) byName.set(f.properties.name.toLowerCase().trim(), f);
          }
        }
      }
      fullRegionsIndex = { byId, byName };
      return fullRegionsIndex;
    })();
  }
  return fullRegionsPromise;
}

function extendBoundsWithGeom(bounds, geom) {
  if (!geom || !geom.coordinates) return;
  const coords = geom.coordinates;
  if (geom.type === 'Polygon') {
    for (let r = 0; r < coords.length; r++) {
      for (let p = 0; p < coords[r].length; p++) {
        bounds.extend(coords[r][p]);
      }
    }
  } else if (geom.type === 'MultiPolygon') {
    for (let m = 0; m < coords.length; m++) {
      for (let r = 0; r < coords[m].length; r++) {
        for (let p = 0; p < coords[m][r].length; p++) {
          bounds.extend(coords[m][r][p]);
        }
      }
    }
  } else if (geom.type === 'Point') {
    bounds.extend(coords);
  }
}

function ensurePolygonLayers() {
  if (!map) return;

  if (!map.getSource('active-region-polygon')) {
    map.addSource('active-region-polygon', {
      type: 'geojson',
      data: { type: 'FeatureCollection', features: [] }
    });
  }

  const beforeLayer = map.getLayer('grape-regions-circles') ? 'grape-regions-circles' : undefined;

  if (!map.getLayer('active-region-fill')) {
    map.addLayer({
      id: 'active-region-fill',
      type: 'fill',
      source: 'active-region-polygon',
      paint: {
        'fill-color': ['coalesce', ['get', 'color'], '#7C2D12'],
        'fill-opacity': 0.42
      }
    }, beforeLayer);
  }

  if (!map.getLayer('active-region-line')) {
    map.addLayer({
      id: 'active-region-line',
      type: 'line',
      source: 'active-region-polygon',
      paint: {
        'line-color': ['coalesce', ['get', 'color'], '#7C2D12'],
        'line-width': 2.8,
        'line-opacity': 0.95
      }
    }, beforeLayer);
  }
}

async function highlightAndZoomToRegion(regionId, regionName, centroid) {
  if (!map) return;

  // Smooth scroll towards the map if not in full view
  const mapCard = document.querySelector('.map-section-card');
  if (mapCard) {
    mapCard.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }

  // Find region in current grape variety list
  const regObj = selectedGrapeObj?.regions.find(r => 
    r.id === regionId || (r.name && r.name.toLowerCase() === (regionName || '').toLowerCase())
  );

  const badge = document.getElementById('active-polygon-badge');
  const badgeName = document.getElementById('active-polygon-name');
  if (badge && badgeName) {
    badgeName.textContent = regionName || regObj?.name || regionId;
    badge.style.display = 'inline-flex';
  }

  ensurePolygonLayers();

  const idx = await ensureFullRegionsLoaded();
  let feature = null;
  if (idx) {
    if (regionId && idx.byId.has(regionId)) {
      feature = idx.byId.get(regionId);
    } else if (regionName && idx.byName.has(regionName.toLowerCase().trim())) {
      feature = idx.byName.get(regionName.toLowerCase().trim());
    } else if (regObj && idx.byName.has(regObj.name.toLowerCase().trim())) {
      feature = idx.byName.get(regObj.name.toLowerCase().trim());
    }
  }

  const regionColor = regObj?.color || feature?.properties?.color || (selectedGrapeObj?.color === 'red' ? '#991B1B' : '#D97706');

  if (feature && feature.geometry) {
    activeRegionPolygon = feature;
    const polyGeojson = {
      type: 'FeatureCollection',
      features: [{
        type: 'Feature',
        geometry: feature.geometry,
        properties: {
          id: feature.properties?.id || regionId,
          name: feature.properties?.name || regionName,
          color: regionColor
        }
      }]
    };
    if (map.getSource('active-region-polygon')) {
      map.getSource('active-region-polygon').setData(polyGeojson);
    }

    const bounds = new maplibregl.LngLatBounds();
    extendBoundsWithGeom(bounds, feature.geometry);

    if (!bounds.isEmpty()) {
      map.fitBounds(bounds, {
        padding: { top: 60, bottom: 60, left: 60, right: 60 },
        duration: 1200,
        maxZoom: 11.5
      });
    } else if (centroid) {
      map.flyTo({ center: centroid, zoom: 9.5, duration: 1000 });
    }
  } else {
    if (map.getSource('active-region-polygon')) {
      map.getSource('active-region-polygon').setData({ type: 'FeatureCollection', features: [] });
    }
    if (centroid) {
      map.flyTo({ center: centroid, zoom: 9.5, duration: 1000 });
    }
  }

  let popupCoords = centroid;
  if (!popupCoords && feature && feature.geometry) {
    const b = new maplibregl.LngLatBounds();
    extendBoundsWithGeom(b, feature.geometry);
    if (!b.isEmpty()) {
      popupCoords = b.getCenter().toArray();
    }
  }
  if (popupCoords) {
    showRegionPopup(regObj, feature, popupCoords);
  }
}

function showRegionPopup(regObj, feature, coords) {
  if (!map) return;
  if (activeMapPopup) {
    activeMapPopup.remove();
  }

  const t = I18N[currentLang];
  const name = regObj?.name || feature?.properties?.name || 'Region';
  const country = regObj?.country || feature?.properties?.country || '';
  const countryFlag = regObj?.country_flag || '🌍';
  const category = regObj?.category || feature?.properties?.category || '';
  const role = regObj?.role || 'Authorized';
  const color = regObj?.color || feature?.properties?.color || '#7C2D12';
  const styles = regObj?.styles ? regObj.styles.map(s => {
    if (s === 'still') return '🍷 Still';
    if (s === 'sparkling') return '🥂 Sparkling';
    if (s === 'fortified_sweet') return '🍯 Fortified';
    return s;
  }).join(' • ') : '';
  const pliego = regObj?.pliego || feature?.properties?.pliego;

  const html = `
    <div class="grape-popup-content">
      <div class="popup-top">
        <span class="popup-cat" style="background: ${color}">${category}</span>
        <span class="popup-country">${countryFlag} ${country}</span>
      </div>
      <h4 class="popup-title">${name}</h4>
      <div class="popup-role-box">
        <span class="popup-role-badge">${role}</span>
        ${styles ? `<div class="popup-styles">${styles}</div>` : ''}
      </div>
      <div class="popup-actions">
        <a href="index.html?do=${encodeURIComponent(name)}" target="_blank" class="btn-popup-action">
          ${t.btnOpenWineMap || '🗺️ Open in Wine Map'}
        </a>
        ${pliego ? `
          <a href="https://github.com/jreyes13/wine_world_wide/blob/main/${encodeURI(pliego)}" target="_blank" rel="noopener noreferrer" class="btn-popup-action secondary">
            ${t.btnPliego}
          </a>
        ` : ''}
      </div>
    </div>
  `;

  activeMapPopup = new maplibregl.Popup({ closeButton: true, closeOnClick: false, offset: 12 })
    .setLngLat(coords)
    .setHTML(html)
    .addTo(map);
}

function clearActivePolygon(refit = true) {
  activeRegionPolygon = null;
  const badge = document.getElementById('active-polygon-badge');
  if (badge) badge.style.display = 'none';

  if (map && map.getSource('active-region-polygon')) {
    map.getSource('active-region-polygon').setData({ type: 'FeatureCollection', features: [] });
  }

  if (activeMapPopup) {
    activeMapPopup.remove();
    activeMapPopup = null;
  }

  if (refit && map && selectedGrapeObj) {
    fitToAllGrapeRegions();
  }
}

function fitToAllGrapeRegions() {
  if (!map || !selectedGrapeObj) return;
  let regions = selectedGrapeObj.regions;
  if (activeCountryFilter) {
    regions = regions.filter(r => r.country === activeCountryFilter);
  }
  if (regions.length > 0) {
    const bounds = new maplibregl.LngLatBounds();
    regions.forEach(r => {
      if (r.centroid) bounds.extend(r.centroid);
    });
    if (!bounds.isEmpty()) {
      map.fitBounds(bounds, { padding: 60, maxZoom: 8, duration: 1000 });
    }
  }
}

/* MapLibre GeoJSON Points Update */
function updateMapRegions() {
  if (!map || !selectedGrapeObj) return;

  let regions = selectedGrapeObj.regions;
  if (activeCountryFilter) {
    regions = regions.filter(r => r.country === activeCountryFilter);
  }

  // Apply secondary filters
  const colorFilter = document.querySelector('.seg-btn.active').dataset.color;
  const styleFilter = document.getElementById('style-filter').value;
  const blendFilter = document.getElementById('blend-filter').value;

  if (styleFilter !== 'all') {
    regions = regions.filter(r => r.styles.includes(styleFilter));
  }
  if (blendFilter !== 'all') {
    regions = regions.filter(r => r.blend_type === blendFilter);
  }

  const features = regions.map(r => ({
    type: 'Feature',
    geometry: {
      type: 'Point',
      coordinates: r.centroid
    },
    properties: {
      id: r.id,
      name: r.name,
      country: r.country,
      country_flag: r.country_flag,
      category: r.category,
      region: r.region,
      role: r.role,
      pct: r.pct || '',
      color: selectedGrapeObj.color === 'red' ? '#991B1B' : '#D97706'
    }
  }));

  const geojson = {
    type: 'FeatureCollection',
    features: features
  };

  ensurePolygonLayers();

  if (map.getSource('grape-regions')) {
    map.getSource('grape-regions').setData(geojson);
  } else {
    map.addSource('grape-regions', {
      type: 'geojson',
      data: geojson
    });

    map.addLayer({
      id: 'grape-regions-circles',
      type: 'circle',
      source: 'grape-regions',
      paint: {
        'circle-radius': [
          'interpolate', ['linear'], ['zoom'],
          3, 6,
          6, 12,
          10, 18
        ],
        'circle-color': ['get', 'color'],
        'circle-opacity': 0.85,
        'circle-stroke-width': 2,
        'circle-stroke-color': '#FFFFFF'
      }
    });

    // Map Click and Popups: clicking circle marker highlights polygon & zooms
    map.on('click', 'grape-regions-circles', (e) => {
      if (!e.features.length) return;
      const f = e.features[0];
      const p = f.properties;
      highlightAndZoomToRegion(p.id, p.name, f.geometry.coordinates);
    });

    // Clicking polygon fill triggers zoom and popup
    map.on('click', 'active-region-fill', (e) => {
      if (!e.features.length) return;
      const f = e.features[0];
      const p = f.properties;
      highlightAndZoomToRegion(p.id, p.name, [e.lngLat.lng, e.lngLat.lat]);
    });

    map.on('mouseenter', 'grape-regions-circles', () => {
      map.getCanvas().style.cursor = 'pointer';
    });
    map.on('mouseleave', 'grape-regions-circles', () => {
      map.getCanvas().style.cursor = '';
    });
    map.on('mouseenter', 'active-region-fill', () => {
      map.getCanvas().style.cursor = 'pointer';
    });
    map.on('mouseleave', 'active-region-fill', () => {
      map.getCanvas().style.cursor = '';
    });
  }

  // Zoom to fit bounds of regions only if no polygon is actively isolated
  if (!activeRegionPolygon && features.length > 0) {
    const bounds = new maplibregl.LngLatBounds();
    features.forEach(f => bounds.extend(f.geometry.coordinates));
    map.fitBounds(bounds, { padding: 60, maxZoom: 8, duration: 1000 });
  }
}

/* Appellations Directory Table */
function renderTable() {
  if (!selectedGrapeObj) return;
  const tbody = document.getElementById('regions-table-body');
  tbody.innerHTML = '';
  const t = I18N[currentLang];

  let regions = selectedGrapeObj.regions;

  if (activeCountryFilter) {
    regions = regions.filter(r => r.country === activeCountryFilter);
  }

  const colorFilter = document.querySelector('.seg-btn.active').dataset.color;
  const styleFilter = document.getElementById('style-filter').value;
  const blendFilter = document.getElementById('blend-filter').value;

  if (styleFilter !== 'all') {
    regions = regions.filter(r => r.styles.includes(styleFilter));
  }
  if (blendFilter !== 'all') {
    regions = regions.filter(r => r.blend_type === blendFilter);
  }

  const query = document.getElementById('table-filter-input').value.toLowerCase().trim();
  if (query) {
    regions = regions.filter(r => 
      r.name.toLowerCase().includes(query) || 
      r.country.toLowerCase().includes(query) ||
      (r.country_en && r.country_en.toLowerCase().includes(query)) ||
      r.region.toLowerCase().includes(query)
    );
  }

  document.getElementById('table-counter-badge').textContent = `${regions.length} ${t.appellationsFound}`;

  if (regions.length === 0) {
    const tr = document.createElement('tr');
    tr.innerHTML = `<td colspan="7" style="text-align: center; color: var(--text-muted); padding: 2rem;">${t.noRegionsFound}</td>`;
    tbody.appendChild(tr);
    return;
  }

  regions.forEach(r => {
    const tr = document.createElement('tr');
    const countryName = currentLang === 'es' ? r.country_es : r.country_en;
    const isBenchmark = r.pct && r.pct >= 75;
    const isDominant = r.pct && r.pct >= 50 && r.pct < 75;

    let roleBadgeClass = 'td-role-tag';
    if (isBenchmark) roleBadgeClass += ' benchmark';
    else if (isDominant) roleBadgeClass += ' dominant';

    const stylesBadges = r.styles.map(s => {
      if (s === 'still') return '🍷 Still';
      if (s === 'sparkling') return '🥂 Sparkling';
      if (s === 'fortified_sweet') return '🍯 Fortified';
      return s;
    }).join(' • ');

    tr.innerHTML = `
      <td><strong>${r.country_flag} ${countryName}</strong></td>
      <td><strong>${r.name}</strong></td>
      <td><span class="td-cat-badge" style="background: ${r.color || '#7C2D12'}">${r.category}</span></td>
      <td>${r.region}</td>
      <td><span class="${roleBadgeClass}">${r.role}</span></td>
      <td><span style="font-size: 0.78rem; color: #475569;">${stylesBadges}</span></td>
      <td>
        <div class="td-actions">
          <button class="btn-table-action btn-zoom-map" data-id="${r.id}" data-name="${r.name}" data-lng="${r.centroid[0]}" data-lat="${r.centroid[1]}">
            ${t.btnViewMap}
          </button>
          ${r.pliego ? `<a href="https://github.com/jreyes13/wine3ai/blob/main/${encodeURI(r.pliego)}" target="_blank" rel="noopener noreferrer" class="btn-table-action">${t.btnPliego}</a>` : ''}
        </div>
      </td>
    `;

    tbody.appendChild(tr);
  });

  // Attach zoom buttons: highlights exact polygon boundary and fits bounds smoothly
  document.querySelectorAll('.btn-zoom-map').forEach(btn => {
    btn.addEventListener('click', (e) => {
      const btnElem = e.currentTarget;
      const id = btnElem.dataset.id;
      const name = btnElem.dataset.name;
      const lng = parseFloat(btnElem.dataset.lng);
      const lat = parseFloat(btnElem.dataset.lat);
      highlightAndZoomToRegion(id, name, [lng, lat]);
    });
  });
}

/* Event Listeners Setup */
function setupEventListeners() {
  // Boundary Clear Button
  const btnClearPoly = document.getElementById('btn-clear-polygon');
  if (btnClearPoly) {
    btnClearPoly.addEventListener('click', () => {
      clearActivePolygon(true);
    });
  }

  // View Mode Tabs (4 Modes, Rule of Three: active hides, other 3 visible)
  document.getElementById('tab-btn-periodic')?.addEventListener('click', () => {
    switchViewMode('periodic');
  });
  document.getElementById('tab-btn-catalog')?.addEventListener('click', () => {
    switchViewMode('catalog');
  });
  document.getElementById('tab-btn-aromas')?.addEventListener('click', () => {
    switchViewMode('aromas');
  });
  document.getElementById('tab-btn-countries')?.addEventListener('click', () => {
    switchViewMode('countries');
  });

  // Aroma Explorer Family Pills
  document.querySelectorAll('.aroma-fam-pill').forEach(pill => {
    pill.addEventListener('click', () => {
      document.querySelectorAll('.aroma-fam-pill').forEach(p => p.classList.remove('active'));
      pill.classList.add('active');
      renderAromasExplorer(pill.dataset.family || 'all');
    });
  });

  // Countries & Blends Country Filter
  document.getElementById('cb-country-select')?.addEventListener('change', (e) => {
    renderCountriesBars(e.target.value);
  });

  // Aroma filter select (Le Nez du Vin)
  document.getElementById('aroma-filter-select')?.addEventListener('change', (e) => {
    setAromaFilter(e.target.value);
  });

  // Clear aroma buttons
  document.getElementById('btn-clear-aroma')?.addEventListener('click', () => {
    setAromaFilter('all');
  });
  document.getElementById('btn-aroma-feedback-reset')?.addEventListener('click', () => {
    setAromaFilter('all');
  });

  // Toggle Anatomy Guide
  const btnToggleAnatomy = document.getElementById('btn-toggle-anatomy');
  if (btnToggleAnatomy) {
    btnToggleAnatomy.addEventListener('click', () => {
      const anatomyBody = document.getElementById('anatomy-body');
      const lblToggle = document.getElementById('lbl-toggle-anatomy');
      if (!anatomyBody) return;
      const isHidden = window.getComputedStyle(anatomyBody).display === 'none';
      anatomyBody.style.display = isHidden ? 'grid' : 'none';
      if (lblToggle) {
        lblToggle.textContent = isHidden
          ? (currentLang === 'es' ? '✕ Ocultar Guía' : '✕ Hide Guide')
          : (currentLang === 'es' ? '👁️ Mostrar Guía' : '👁️ Show Guide');
      }
    });
  }

  // Language Switcher
  document.getElementById('btn-lang-en').addEventListener('click', () => setLanguage('en'));
  document.getElementById('btn-lang-es').addEventListener('click', () => setLanguage('es'));

  // Dark / Light Theme Switcher
  const themeToggleBtn = document.getElementById('btn-theme-toggle');
  if (themeToggleBtn) {
    const updateThemeIcon = (theme) => {
      themeToggleBtn.innerHTML = theme === 'light' ? '☀️' : '🌙';
      themeToggleBtn.setAttribute('title', theme === 'light'
        ? (currentLang === 'es' ? 'Cambiar a modo oscuro' : 'Switch to dark mode')
        : (currentLang === 'es' ? 'Cambiar a modo claro' : 'Switch to light mode'));
    };

    const initialTheme = localStorage.getItem('theme') || localStorage.getItem('jreyes13_theme') || localStorage.getItem('wine3ai_theme') || 'dark';
    updateThemeIcon(initialTheme);

    themeToggleBtn.addEventListener('click', () => {
      const isLight = document.documentElement.getAttribute('data-theme') === 'light';
      const nextTheme = isLight ? 'dark' : 'light';
      if (nextTheme === 'light') {
        document.documentElement.setAttribute('data-theme', 'light');
      } else {
        document.documentElement.removeAttribute('data-theme');
      }
      localStorage.setItem('theme', nextTheme);
      localStorage.setItem('jreyes13_theme', nextTheme);
      localStorage.setItem('wine3ai_theme', nextTheme);
      updateThemeIcon(nextTheme);
    });
  }

  // Color Filter Segmented Buttons
  document.querySelectorAll('#color-filter-group .seg-btn').forEach(btn => {
    btn.addEventListener('click', (e) => {
      document.querySelectorAll('#color-filter-group .seg-btn').forEach(b => b.classList.remove('active'));
      e.target.classList.add('active');
      renderVarietyMatrix();
      applyPeriodicTableFilters();
      
      const filtered = getFilteredGrapes();
      if (filtered.length > 0) {
        const isStillInList = filtered.some(g => g.name === selectedGrapeObj?.name);
        if (!isStillInList) {
          selectGrape(filtered[0].name);
        } else {
          updateMapRegions();
          renderTable();
        }
      }
    });
  });

  // Country Filter Dropdown
  document.getElementById('country-filter').addEventListener('change', (e) => {
    const val = e.target.value;
    activeCountryFilter = val === 'all' ? null : val;
    renderVarietyMatrix();
    applyPeriodicTableFilters();

    const filtered = getFilteredGrapes();
    if (filtered.length > 0) {
      const isStillInList = filtered.some(g => g.name === selectedGrapeObj?.name);
      if (!isStillInList) {
        selectGrape(filtered[0].name);
      } else {
        renderDonutChart();
        updateMapRegions();
        renderTable();
      }
    }
  });

  // Wine Style Filter
  document.getElementById('style-filter').addEventListener('change', () => {
    renderVarietyMatrix();
    const filtered = getFilteredGrapes();
    if (filtered.length > 0) {
      const isStillInList = filtered.some(g => g.name === selectedGrapeObj?.name);
      if (!isStillInList) {
        selectGrape(filtered[0].name);
      } else {
        updateMapRegions();
        renderTable();
      }
    }
  });

  // Blend Focus Filter
  document.getElementById('blend-filter').addEventListener('change', () => {
    renderVarietyMatrix();
    const filtered = getFilteredGrapes();
    if (filtered.length > 0) {
      const isStillInList = filtered.some(g => g.name === selectedGrapeObj?.name);
      if (!isStillInList) {
        selectGrape(filtered[0].name);
      } else {
        updateMapRegions();
        renderTable();
      }
    }
  });

  // Table Search Filter
  document.getElementById('table-filter-input').addEventListener('input', renderTable);

  // Reset Country Filter Button (from Donut Chart area)
  document.getElementById('btn-reset-country-filter').addEventListener('click', () => {
    activeCountryFilter = null;
    const countrySelect = document.getElementById('country-filter');
    if (countrySelect) countrySelect.value = 'all';
    renderVarietyMatrix();
    renderDonutChart();
    updateMapRegions();
    renderTable();
  });

  // Matrix Grid Height Toggle
  document.getElementById('btn-matrix-toggle').addEventListener('click', () => {
    const grid = document.getElementById('variety-matrix-grid');
    const isExpanded = grid.classList.toggle('expanded');
    const t = I18N[currentLang];
    document.getElementById('btn-matrix-toggle-text').textContent = isExpanded ? t.btnMatrixCollapse : t.btnMatrixExpand;
  });

  // Matrix Sort Selector (Alphabetical vs Regions)
  document.getElementById('matrix-sort-select').addEventListener('change', renderVarietyMatrix);

  // Basemap Switcher
  document.getElementById('basemap-select').addEventListener('change', (e) => {
    const style = BASEMAP_STYLES[e.target.value];
    if (style && map) {
      map.setStyle(style);
      map.once('styledata', () => {
        updateMapRegions();
      });
    }
  });

  // Search Box (Real-time live matrix filter + Autocomplete)
  const searchInput = document.getElementById('grape-search');
  const autoList = document.getElementById('autocomplete-list');

  searchInput.addEventListener('input', (e) => {
    renderVarietyMatrix();

    const q = e.target.value.toLowerCase().trim();
    if (!q) {
      autoList.classList.remove('active');
      return;
    }

    const filtered = getFilteredGrapes();
    const matches = filtered.filter(g => 
      g.name.toLowerCase().includes(q) ||
      (g.synonyms && g.synonyms.some(s => s.toLowerCase().includes(q)))
    ).slice(0, 10);

    autoList.innerHTML = '';
    if (matches.length === 0) {
      autoList.classList.remove('active');
      return;
    }

    matches.forEach(g => {
      const item = document.createElement('div');
      item.className = 'autocomplete-item';
      item.innerHTML = `
        <div>
          <strong>${g.name}</strong> 
          <span style="font-size: 0.75rem; color: #64748B;">(${g.color === 'red' ? '🔴 Red' : '⚪ White'})</span>
        </div>
        <span style="font-size: 0.75rem; font-weight: 700; color: #7C2D12;">${g.total_regions} DOs</span>
      `;
      item.addEventListener('click', () => {
        searchInput.value = g.name;
        autoList.classList.remove('active');
        selectGrape(g.name);
      });
      autoList.appendChild(item);
    });

    autoList.classList.add('active');
  });

  document.addEventListener('click', (e) => {
    if (!e.target.closest('.search-group')) {
      autoList.classList.remove('active');
    }
  });
}

function setLanguage(lang) {
  currentLang = lang;
  document.getElementById('btn-lang-en').classList.toggle('active', lang === 'en');
  document.getElementById('btn-lang-es').classList.toggle('active', lang === 'es');

  const t = I18N[lang];

  const brandTitleEl = document.getElementById('brand-title');
  if (brandTitleEl) {
    brandTitleEl.innerHTML = `WINE<span class="brand-exp">³</span><span class="brand-ai">ai</span>`;
  }
  document.getElementById('brand-subtitle').textContent = t.brandSubtitle;
  document.getElementById('nav-map-text').textContent = t.navMap;
  document.getElementById('lbl-basemap').title = t.lblBasemap;
  document.getElementById('lbl-color-filter').textContent = t.lblColorFilter;
  document.getElementById('btn-color-all').textContent = t.colorAll;
  document.getElementById('btn-color-red').textContent = t.colorRed;
  document.getElementById('btn-color-white').textContent = t.colorWhite;

  document.getElementById('lbl-country-filter').textContent = t.lblCountryFilter;
  populateCountryFilter();

  document.getElementById('lbl-style-filter').textContent = t.lblStyleFilter;
  document.getElementById('opt-style-all').textContent = t.optStyleAll;
  document.getElementById('opt-style-still').textContent = t.optStyleStill;
  document.getElementById('opt-style-sparkling').textContent = t.optStyleSparkling;
  document.getElementById('opt-style-fortified').textContent = t.optStyleFortified;

  document.getElementById('lbl-blend-filter').textContent = t.lblBlendFilter;
  document.getElementById('opt-blend-all').textContent = t.optBlendAll;
  document.getElementById('opt-blend-mono').textContent = t.optBlendMono;
  document.getElementById('opt-blend-coupage').textContent = t.optBlendCoupage;

  document.getElementById('lbl-search-variety').textContent = t.lblSearchVariety;
  document.getElementById('grape-search').placeholder = t.searchPlaceholder;

  document.getElementById('lbl-matrix-title').textContent = t.lblMatrixTitle;
  document.getElementById('opt-sort-alpha').textContent = t.optSortAlpha;
  document.getElementById('opt-sort-regions').textContent = t.optSortRegions;
  const isExpanded = document.getElementById('variety-matrix-grid')?.classList.contains('expanded');
  document.getElementById('btn-matrix-toggle-text').textContent = isExpanded ? t.btnMatrixCollapse : t.btnMatrixExpand;

  document.getElementById('lbl-stat-countries').textContent = t.lblStatCountries;
  document.getElementById('lbl-stat-regions').textContent = t.lblStatRegions;
  document.getElementById('lbl-stat-monovarietal').textContent = t.lblStatMonovarietal;
  document.getElementById('lbl-synonyms').textContent = t.lblSynonyms;

  document.getElementById('title-donut-chart').textContent = t.titleDonutChart;
  document.getElementById('sub-donut-chart').textContent = t.subDonutChart;
  document.getElementById('lbl-reset-filter').textContent = t.lblResetFilter;

  document.getElementById('title-styles-chart').textContent = t.titleStylesChart;
  document.getElementById('sub-styles-chart').textContent = t.subStylesChart;
  document.getElementById('lbl-styles-title').textContent = t.lblStylesTitle;
  document.getElementById('lbl-leg-still').textContent = t.lblLegStill;
  document.getElementById('lbl-leg-sparkling').textContent = t.lblLegSparkling;
  document.getElementById('lbl-leg-fortified').textContent = t.lblLegFortified;

  document.getElementById('lbl-blend-title').textContent = t.lblBlendTitle;
  document.getElementById('lbl-leg-mono').textContent = t.lblLegMono;
  document.getElementById('lbl-leg-blend').textContent = t.lblLegBlend;
  document.getElementById('lbl-benchmark-title').textContent = t.lblBenchmarkTitle;

  document.getElementById('title-map-section').textContent = t.titleMapSection;
  document.getElementById('sub-map-section').textContent = t.subMapSection;
  document.getElementById('lbl-pill-cultivated').textContent = t.lblPillCultivated;
  const btnClearPoly = document.getElementById('btn-clear-polygon');
  if (btnClearPoly) btnClearPoly.title = t.lblClearBoundary;

  document.getElementById('title-table-section').textContent = t.titleTableSection;
  document.getElementById('sub-table-section').textContent = t.subTableSection;
  document.getElementById('table-filter-input').placeholder = t.tableFilterPlaceholder;

  document.getElementById('th-country').textContent = t.thCountry;
  document.getElementById('th-appellation').textContent = t.thAppellation;
  document.getElementById('th-category').textContent = t.thCategory;
  document.getElementById('th-region').textContent = t.thRegion;
  document.getElementById('th-role').textContent = t.thRole;
  document.getElementById('th-styles').textContent = t.thStyles;
  document.getElementById('th-actions').textContent = t.thActions;

  document.getElementById('footer-link-map').textContent = t.navMap;

  // Periodic Table & Aroma Elements translation
  const isEs = lang === 'es';
  const elLblTabPeriodic = document.getElementById('lbl-tab-periodic');
  if (elLblTabPeriodic) elLblTabPeriodic.textContent = isEs ? 'Tabla Periódica WINE³' : 'WINE³ Periodic Table';
  const elLblTabCatalog = document.getElementById('lbl-tab-catalog');
  if (elLblTabCatalog) elLblTabCatalog.textContent = isEs ? 'Catálogo Completo' : 'Full Catalog';
  const elLblTabAromas = document.getElementById('lbl-tab-aromas');
  if (elLblTabAromas) elLblTabAromas.textContent = isEs ? '54 Aromas' : '54 Aromas';
  const elLblTabCountries = document.getElementById('lbl-tab-countries');
  if (elLblTabCountries) elLblTabCountries.textContent = isEs ? 'Países & Blends' : 'Countries & Blends';
  const elBadgePeriodic = document.getElementById('badge-periodic-count');
  if (elBadgePeriodic) elBadgePeriodic.textContent = isEs ? '156 · 13×9+3' : '156 · 13×9+3';
  const elBadgeCatalog = document.getElementById('badge-catalog-count');
  if (elBadgeCatalog) elBadgeCatalog.textContent = isEs ? `${allGrapes.length || 718} Variedades` : `${allGrapes.length || 718} Varieties`;
  const elBadgeCountries = document.getElementById('badge-countries-count');
  if (elBadgeCountries) elBadgeCountries.textContent = isEs ? 'Regla de Tres' : 'Rule of Three';

  const setTxt = (id, txt) => { const e = document.getElementById(id); if (e) e.textContent = txt; };
  setTxt('lbl-aromas-explorer-title', isEs ? 'Atlas Sensorial · 54 Aromas de Le Nez du Vin' : 'Sensory Atlas · 54 Aromas of Le Nez du Vin');
  setTxt('lbl-aromas-explorer-sub', isEs ? 'Moléculas aromáticas y sus variedades estrella. Haz clic en cualquier uva para abrir su ficha y mapa GIS.' : 'Aromatic molecules and their star grape varieties. Click any grape to open its profile and GIS map.');
  setTxt('btn-afam-all', isEs ? 'Todos (54)' : 'All (54)');
  setTxt('btn-afam-fruity', isEs ? '🍏 Frutales' : '🍏 Fruity');
  setTxt('btn-afam-floral', isEs ? '🌸 Florales' : '🌸 Floral');
  setTxt('btn-afam-veg', isEs ? '🌿 Vegetales & Especias' : '🌿 Vegetal & Spicy');
  setTxt('btn-afam-animal', isEs ? '👞 Animales' : '👞 Animal');
  setTxt('btn-afam-roasted', isEs ? '🪵 Tostados' : '🪵 Roasted');
  setTxt('lbl-blends-title', isEs ? 'Blends Clásicos · La Regla de Tres' : 'Classic Blends · The Rule of Three');
  setTxt('lbl-blends-sub', isEs ? 'Todo gran coupage equilibra tres roles: 1) Chispa y Fruta · 2) Estructura y Crianza · 3) Estabilidad, Balance y Aroma.' : 'Every great blend balances three roles: 1) Spark & Fruit · 2) Structure & Aging · 3) Stability, Balance & Aroma.');
  setTxt('lbl-countries-top-title', isEs ? 'Países & Variedades Más Plantadas' : 'Countries & Most Planted Varieties');
  setTxt('lbl-countries-top-sub', isEs ? 'Distribución global de las variedades con mayor presencia oficial en Denominaciones de Origen (DO/AOC/DOC/AVA).' : 'Global distribution of grape varieties with the largest official presence across Appellations of Origin (DO/AOC/DOC/AVA).');

  if (activeViewMode === 'aromas') {
    const activeFam = document.querySelector('.aroma-fam-pill.active')?.dataset.family || 'all';
    renderAromasExplorer(activeFam);
  } else if (activeViewMode === 'countries') {
    renderCountriesAndBlends();
  }
  const elLblAroma = document.getElementById('lbl-aroma-filter-title');
  if (elLblAroma) elLblAroma.textContent = t.lblAromaFilterTitle;
  const elLblClearAroma = document.getElementById('lbl-clear-aroma');
  if (elLblClearAroma) elLblClearAroma.textContent = t.lblClearAroma;
  const elLblPeriodicTitle = document.getElementById('lbl-periodic-main-title');
  if (elLblPeriodicTitle) elLblPeriodicTitle.textContent = t.lblPeriodicMainTitle;
  const elLblPeriodicDesc = document.getElementById('lbl-periodic-desc');
  if (elLblPeriodicDesc) elLblPeriodicDesc.innerHTML = t.lblPeriodicDesc;
  const elLblHeroAromas = document.getElementById('lbl-hero-aromas');
  if (elLblHeroAromas) elLblHeroAromas.textContent = t.lblHeroAromas;
  const elBtnAromaReset = document.getElementById('btn-aroma-feedback-reset');
  if (elBtnAromaReset) elBtnAromaReset.textContent = t.btnAromaReset;

  const elAnatomyTitle = document.getElementById('lbl-anatomy-title');
  if (elAnatomyTitle) elAnatomyTitle.textContent = t.lblAnatomyTitle;
  const lblToggleAnatomy = document.getElementById('lbl-toggle-anatomy');
  const anatomyBody = document.getElementById('anatomy-body');
  if (lblToggleAnatomy && anatomyBody) {
    const isHidden = window.getComputedStyle(anatomyBody).display === 'none';
    lblToggleAnatomy.textContent = isHidden ? t.lblToggleAnatomyShow : t.lblToggleAnatomyHide;
  }

  populateAromaFilter();
  renderPeriodicTable();
  renderVarietyMatrix();
  renderHeroCard();
  renderDonutChart();
  renderStylesChart();
  renderTable();
}

/* ==========================================================================
   WINE³ai — Periodic Table & "Le Nez du Vin" Sensory Engine Logic
   ========================================================================== */

function switchViewMode(mode) {
  activeViewMode = mode;
  const modes = [
    { key: 'periodic', tabId: 'tab-btn-periodic', wrapId: 'periodic-table-wrapper' },
    { key: 'catalog', tabId: 'tab-btn-catalog', wrapId: 'variety-matrix-wrapper' },
    { key: 'aromas', tabId: 'tab-btn-aromas', wrapId: 'aromas-explorer-wrapper' },
    { key: 'countries', tabId: 'tab-btn-countries', wrapId: 'countries-blends-wrapper' }
  ];

  // Rule of Three: hide the currently active tab so ONLY the other 3 tabs are visible
  modes.forEach(m => {
    const isActive = m.key === mode;
    const tabEl = document.getElementById(m.tabId);
    const wrapEl = document.getElementById(m.wrapId);
    if (tabEl) {
      tabEl.classList.toggle('active', isActive);
      tabEl.style.display = isActive ? 'none' : '';
    }
    if (wrapEl) {
      wrapEl.style.display = isActive ? 'block' : 'none';
    }
  });

  if (mode === 'aromas') {
    const activeFam = document.querySelector('.aroma-fam-pill.active')?.dataset.family || 'all';
    renderAromasExplorer(activeFam);
  } else if (mode === 'countries') {
    renderCountriesAndBlends();
  }
}

function populateAromaFilter() {
  const select = document.getElementById('aroma-filter-select');
  if (!select || typeof window.AROMAS_NEZ_DU_VIN === 'undefined') return;

  const currentVal = select.value || 'all';
  select.innerHTML = '';

  const optAll = document.createElement('option');
  optAll.value = 'all';
  optAll.id = 'opt-aroma-all';
  optAll.textContent = I18N[currentLang].optAromaAll;
  select.appendChild(optAll);

  const families = [
    { key: 'fruity', label_es: '🍏 1. Notas Frutales (1-23)', label_en: '🍏 1. Fruity Notes (1-23)' },
    { key: 'floral', label_es: '🌸 2. Notas Florales (24-29)', label_en: '🌸 2. Floral Notes (24-29)' },
    { key: 'vegetal_spicy', label_es: '🌿 3. Notas Vegetales y Especiadas (30-44)', label_en: '🌿 3. Vegetal & Spicy Notes (30-44)' },
    { key: 'animal', label_es: '👞 4. Notas Animales (45-47)', label_en: '👞 4. Animal Notes (45-47)' },
    { key: 'roasted', label_es: '🪵 5. Notas Tostadas y Torrefactas (48-54)', label_en: '🪵 5. Roasted & Smoky Notes (48-54)' }
  ];

  families.forEach(fam => {
    const group = document.createElement('optgroup');
    group.label = currentLang === 'es' ? fam.label_es : fam.label_en;

    const aromas = window.AROMAS_NEZ_DU_VIN.filter(a => a.family === fam.key);
    aromas.forEach(a => {
      const opt = document.createElement('option');
      opt.value = a.number;
      const name = currentLang === 'es' ? a.name_es : a.name_en;
      opt.textContent = `${a.icon} #${a.number} ${name}`;
      group.appendChild(opt);
    });

    select.appendChild(group);
  });

  select.value = currentVal;
}

function setAromaFilter(val) {
  activeAromaFilter = String(val);
  const select = document.getElementById('aroma-filter-select');
  if (select) select.value = val;

  const btnClear = document.getElementById('btn-clear-aroma');
  const banner = document.getElementById('aroma-feedback-banner');
  const bannerText = document.getElementById('aroma-feedback-text');
  const bannerIcon = document.getElementById('aroma-feedback-icon');

  if (val === 'all') {
    if (btnClear) btnClear.style.display = 'none';
    if (banner) banner.style.display = 'none';
  } else {
    if (btnClear) btnClear.style.display = 'inline-block';
    if (banner && window.AROMAS_NEZ_DU_VIN) {
      const aromaNum = parseInt(val, 10);
      const aroma = window.AROMAS_NEZ_DU_VIN.find(a => a.number === aromaNum);
      if (aroma) {
        banner.style.display = 'flex';
        if (bannerIcon) bannerIcon.textContent = aroma.icon;
        const aromaName = currentLang === 'es' ? aroma.name_es : aroma.name_en;
        const prefix = I18N[currentLang].aromaShowing;
        if (bannerText) {
          bannerText.innerHTML = `${prefix} <strong>${aromaName}</strong> (#${aroma.number}) — <span style="font-style:italic; opacity:0.85;">${aroma.molecule}</span>`;
        }
      }
    }
  }

  applyPeriodicTableFilters();
}

function getGrapeCountryFlag(countryName) {
  if (!countryName) return '🍇';
  const c = countryName.toLowerCase();
  if (c.includes('españa') || c.includes('spain')) return '🇪🇸';
  if (c.includes('francia') || c.includes('france')) return '🇫🇷';
  if (c.includes('italia') || c.includes('italy')) return '🇮🇹';
  if (c.includes('portugal')) return '🇵🇹';
  if (c.includes('alemania') || c.includes('germany')) return '🇩🇪';
  if (c.includes('austria')) return '🇦🇹';
  if (c.includes('grecia') || c.includes('greece')) return '🇬🇷';
  if (c.includes('georgia')) return '🇬🇪';
  if (c.includes('hungría') || c.includes('hungary')) return '🇭🇺';
  if (c.includes('croacia') || c.includes('croatia')) return '🇭🇷';
  if (c.includes('estados unidos') || c.includes('usa')) return '🇺🇸';
  if (c.includes('argentina')) return '🇦🇷';
  if (c.includes('chile')) return '🇨🇱';
  if (c.includes('sudáfrica') || c.includes('south africa')) return '🇿🇦';
  if (c.includes('australia')) return '🇦🇺';
  if (c.includes('nueva zelanda') || c.includes('new zealand')) return '🇳🇿';
  return '🍇';
}

function renderPeriodicTable() {
  const grid = document.getElementById('periodic-grid');
  if (!grid || typeof window.PERIODIC_TABLE_DATA === 'undefined') return;

  grid.innerHTML = '';
  const { groups, elements, periods } = window.PERIODIC_TABLE_DATA;

  // 1. Render Top-Left Corner Header (Col 1, Row 1)
  const cornerHeader = document.createElement('div');
  cornerHeader.className = 'periodic-corner-header';
  cornerHeader.style.gridColumn = '1';
  cornerHeader.style.gridRow = '1';
  cornerHeader.innerHTML = `
    <div class="corner-label-style">${currentLang === 'es' ? 'ESTILO →' : 'STYLE →'}</div>
    <div class="corner-divider">╲</div>
    <div class="corner-label-climate">${currentLang === 'es' ? '↓ CLIMA' : '↓ CLIMATE'}</div>
  `;
  grid.appendChild(cornerHeader);

  // 2. Render Group Headers (Cols 2 to 10, Row 1)
  groups.forEach(g => {
    const colHeader = document.createElement('div');
    colHeader.className = 'periodic-col-header';
    colHeader.style.gridColumn = `${g.group + 1}`;
    colHeader.style.gridRow = '1';
    colHeader.style.setProperty('--group-col', g.color);

    const title = currentLang === 'es' ? g.title_es : g.title_en;
    const subtitle = currentLang === 'es' ? g.subtitle_es : g.subtitle_en;

    colHeader.innerHTML = `
      <div class="pcol-number">G${g.group} · ${g.macro}</div>
      <div class="pcol-title" title="${title}">${title}</div>
      <div class="pcol-subtitle">${subtitle}</div>
    `;
    grid.appendChild(colHeader);
  });

  // 3. Render Period / Climate Row Headers (Col 1, Rows 2..10 for P1..P9, Row 11 divider, Rows 12..14 for P10..P12)
  const climateColors = {
    C1: '#38bdf8', // Cool/Atlantic Cyan
    C2: '#10b981', // Temperate/Continental Emerald
    C3: '#f59e0b', // Warm/Mediterranean Amber
    S1: '#a855f7', // Alpha Series Ancestral
    S2: '#f97316', // Beta Series Volcanic
    S3: '#06b6d4'  // Gamma Series Crosses & PIWI
  };

  if (periods && Array.isArray(periods)) {
    let dividerInserted = false;
    periods.forEach(p => {
      if (p.period >= 10 && !dividerInserted) {
        dividerInserted = true;
        const divEl = document.createElement('div');
        divEl.className = 'periodic-series-divider';
        divEl.style.gridRow = '11';
        divEl.innerHTML = currentLang === 'es'
          ? '<span>⚗️ BLOQUE F · SERIES ESPECIALES DE TERRUÑO &amp; GENÉTICA (α Ancestrales &amp; Criollas · β Volcánicas &amp; Extremas · γ Cruces &amp; PIWI)</span>'
          : '<span>⚗️ F-BLOCK · SPECIAL TERROIR &amp; GENETIC SERIES (α Ancestral &amp; Heritage · β Volcanic &amp; Extreme · γ Crosses &amp; PIWI)</span>';
        grid.appendChild(divEl);
      }

      const pHeader = document.createElement('div');
      pHeader.className = 'periodic-period-header';
      pHeader.style.gridColumn = '1';
      pHeader.style.gridRow = p.period >= 10 ? `${p.period + 2}` : `${p.period + 1}`;
      const cColor = climateColors[p.macro] || '#38bdf8';
      pHeader.style.setProperty('--climate-col', cColor);

      const cName = currentLang === 'es' ? p.climate_es : p.climate_en;
      const cBadge = currentLang === 'es' ? p.badge_es : p.badge_en;

      pHeader.innerHTML = `
        <div class="pperiod-pnum">P${p.period} · ${p.macro}</div>
        <div class="pperiod-icon">${p.icon}</div>
        <div class="pperiod-name">${cName}</div>
        <div class="pperiod-badge">${cBadge}</div>
      `;
      grid.appendChild(pHeader);
    });
  }

  // 4. Render Periodic Element Tiles (Cols 2..14, Rows 2..10 & 12..14)
  elements.forEach(el => {
    const tile = document.createElement('div');
    const isSelected = selectedGrapeObj && (
      selectedGrapeObj.name.toLowerCase() === el.name.toLowerCase() ||
      selectedGrapeObj.id === el.id
    );
    tile.className = `periodic-tile ${isSelected ? 'active' : ''}`;
    tile.dataset.id = el.id;
    tile.dataset.name = el.name;
    tile.dataset.group = el.group;
    tile.dataset.period = el.period;
    tile.dataset.country = el.country || '';
    tile.dataset.color = el.color;

    // Grid coordinates: col is group + 1, row is period + 1 (or +2 after divider for P10..12)
    tile.style.gridColumn = `${el.group + 1}`;
    tile.style.gridRow = el.period >= 10 ? `${el.period + 2}` : `${el.period + 1}`;

    const groupDef = groups.find(g => g.group === el.group) || { color: '#38bdf8' };
    tile.style.setProperty('--group-color', groupDef.color);
    tile.style.setProperty('--group-glow', `${groupDef.color}66`);

    // Lookup matching grape in allGrapes to get official presence in Spain/World
    const matchGrape = allGrapes.find(g => g.name.toLowerCase() === el.name.toLowerCase() || g.id === el.id);
    let flag = getGrapeCountryFlag(el.country);
    let originHtml = '';
    if (matchGrape && matchGrape.countries_breakdown && matchGrape.countries_breakdown.length > 0) {
      flag = matchGrape.countries_breakdown[0].flag || flag;
      originHtml = `<span class="ptile-origin" title="${matchGrape.total_regions} DOs (${matchGrape.origin})">${flag} ${matchGrape.total_regions} DOs</span>`;
    } else {
      originHtml = `<span class="ptile-origin" title="${el.country}">${flag}</span>`;
    }

    // Valences HTML
    let valencesHtml = '';
    const acVal = el.acidity || 3;
    const bodyVal = el.body || Math.round(el.atomicMass);
    if (el.color === 'red') {
      const tnVal = el.tannin || 3;
      valencesHtml = `
        <span class="val-badge ac" title="Acidez / pH: ${acVal}/5">Ac:${acVal}</span>
        <span class="val-badge tn" title="Taninos: ${tnVal}/5">Tn:${tnVal}</span>
        <span class="val-badge cr" title="Cuerpo / Guarda: ${bodyVal}/5">Cp:${bodyVal}</span>
      `;
    } else if (el.group === 9 || (el.sweetness && el.sweetness > 2)) {
      const azVal = el.sweetness || 4;
      valencesHtml = `
        <span class="val-badge ac" title="Acidez: ${acVal}/5">Ac:${acVal}</span>
        <span class="val-badge az" title="Dulzura / Solera: ${azVal}/5">Az:${azVal}</span>
        <span class="val-badge cr" title="Cuerpo: ${bodyVal}/5">Cp:${bodyVal}</span>
      `;
    } else {
      valencesHtml = `
        <span class="val-badge ac" title="Acidez / Frescura: ${acVal}/5">Ac:${acVal}</span>
        <span class="val-badge cr" title="Cuerpo / Extracto: ${bodyVal}/5">Cp:${bodyVal}</span>
      `;
    }

    // Aromas icons
    let aromasHtml = '';
    if (el.aroma_ids && window.AROMAS_NEZ_DU_VIN) {
      const miniAromas = el.aroma_ids.slice(0, 3).map(num => {
        const ar = window.AROMAS_NEZ_DU_VIN.find(a => a.number === num);
        if (!ar) return '';
        const aName = currentLang === 'es' ? ar.name_es : ar.name_en;
        return `<span class="ptile-aroma-icon" title="#${ar.number} ${aName} (${ar.molecule})">${ar.icon}</span>`;
      }).join('');
      aromasHtml = `<div class="ptile-aromas">${miniAromas}</div>`;
    }

    tile.innerHTML = `
      <div class="ptile-top">
        <span class="ptile-z" title="Nº Atómico: ${el.atomicNumber}">${el.atomicNumber}</span>
        ${originHtml}
        <span class="ptile-mass" title="Masa Enológica / Cuerpo">${el.atomicMass.toFixed(1)}</span>
      </div>
      <div class="ptile-symbol-wrap">
        <div class="ptile-symbol">${el.symbol}</div>
      </div>
      <div class="ptile-name" title="${el.name}">${el.name}</div>
      <div class="ptile-valences">
        ${valencesHtml}
      </div>
      ${aromasHtml}
    `;

    tile.addEventListener('click', () => {
      selectGrape(el.name);
    });

    grid.appendChild(tile);
  });

  applyPeriodicTableFilters();
}

function applyPeriodicTableFilters() {
  const tiles = document.querySelectorAll('.periodic-tile');
  if (tiles.length === 0 || typeof window.PERIODIC_TABLE_DATA === 'undefined') return;

  const colorFilter = document.querySelector('#color-filter-group .seg-btn.active')?.dataset.color || 'all';
  const countryFilter = document.getElementById('country-filter')?.value || 'all';
  const aromaFilter = activeAromaFilter;

  const aromaNum = aromaFilter === 'all' ? null : parseInt(aromaFilter, 10);

  tiles.forEach(tile => {
    const elId = tile.dataset.id;
    const elData = window.PERIODIC_TABLE_DATA.elements.find(e => e.id === elId || e.name === tile.dataset.name);
    if (!elData) return;

    let matches = true;

    // Color filter
    if (colorFilter !== 'all') {
      if (colorFilter === 'red' && elData.color !== 'red') matches = false;
      if (colorFilter === 'white' && elData.color !== 'white') matches = false;
    }

    // Country filter
    if (countryFilter !== 'all') {
      const matchGrape = allGrapes.find(g => g.name.toLowerCase() === elData.name.toLowerCase() || g.id === elData.id);
      if (matchGrape && matchGrape.countries_breakdown) {
        const inCountry = matchGrape.countries_breakdown.some(c => 
          c.country === countryFilter || c.country_es === countryFilter || c.country_en === countryFilter
        );
        if (!inCountry) matches = false;
      } else if (elData.country) {
        if (elData.country !== countryFilter) matches = false;
      }
    }

    // Aroma filter
    let hasAroma = false;
    if (aromaNum !== null) {
      if (elData.aroma_ids && elData.aroma_ids.includes(aromaNum)) {
        hasAroma = true;
      }
    }

    tile.classList.toggle('dimmed', !matches || (aromaNum !== null && !hasAroma));
    tile.classList.toggle('highlighted', matches && aromaNum !== null && hasAroma);
  });
}

/* ==========================================================================
   54 AROMAS EXPLORER & COUNTRIES / CLASSIC BLENDS (RULE OF THREE)
   ========================================================================== */
function renderAromasExplorer(familyFilter = 'all') {
  const grid = document.getElementById('aromas-explorer-grid');
  if (!grid || typeof window.AROMAS_NEZ_DU_VIN === 'undefined') return;

  const isEs = currentLang === 'es';
  const items = familyFilter === 'all'
    ? window.AROMAS_NEZ_DU_VIN
    : window.AROMAS_NEZ_DU_VIN.filter(a => a.family === familyFilter);

  grid.innerHTML = items.map(a => {
    const name = isEs ? a.name_es : a.name_en;
    const fam = isEs ? a.family_es : a.family_en;
    const chips = (a.grapes || []).map(gid => {
      const match = allGrapes.find(g =>
        g.id === gid ||
        g.id.replace(/_/g, '-') === gid.replace(/_/g, '-') ||
        g.name.toLowerCase().replace(/[^a-z0-9]/g, '') === gid.replace(/[^a-z0-9]/g, '')
      );
      const label = match ? match.name : gid.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
      return `<button type="button" class="aroma-grape-chip" data-grape="${label.replace(/"/g, '&quot;')}">${label}</button>`;
    }).join('');

    return `
      <div class="aroma-card">
        <div class="aroma-card-head">
          <div class="aroma-card-title-row">
            <span class="aroma-card-num">#${a.number}</span>
            <span class="aroma-card-icon">${a.icon}</span>
            <span class="aroma-card-name">${name}</span>
          </div>
          <span class="aroma-card-fam">${fam}</span>
        </div>
        <div class="aroma-card-mol">🧪 ${a.molecule}</div>
        <div class="aroma-card-grapes">${chips}</div>
      </div>
    `;
  }).join('');

  grid.querySelectorAll('.aroma-grape-chip').forEach(btn => {
    btn.addEventListener('click', () => {
      selectGrape(btn.dataset.grape);
      document.querySelector('.grape-hero-section')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    });
  });
}

function renderCountriesAndBlends() {
  const isEs = currentLang === 'es';

  // 1. Render Classic Blends (Rule of Three)
  const blendsGrid = document.getElementById('blends-grid');
  if (blendsGrid && typeof window.CLASSIC_BLENDS_DATA !== 'undefined') {
    blendsGrid.innerHTML = window.CLASSIC_BLENDS_DATA.map(b => {
      const region = isEs ? b.region_es : b.region_en;
      const style = isEs ? b.style_es : b.style_en;
      const intro = isEs ? b.intro_es : b.intro_en;

      const trioHtml = b.trio.map(r => {
        const tag = isEs ? r.role_tag_es : r.role_tag_en;
        const desc = isEs ? r.desc_es : r.desc_en;
        return `
          <div class="blend-role-card" data-grape="${r.searchName.replace(/"/g, '&quot;')}">
            <div class="blend-role-tag">${tag}</div>
            <div class="blend-role-grape">
              <span class="blend-role-name">${r.name}</span>
              <span class="blend-role-pct">${r.pct}</span>
            </div>
            <div class="blend-role-desc">${desc}</div>
          </div>
        `;
      }).join('');

      return `
        <div class="blend-card" style="--blend-accent: ${b.accent};">
          <div class="blend-card-head">
            <div class="blend-card-title"><span>${b.icon}</span> <span>${region}</span></div>
            <span class="blend-card-style">${style}</span>
          </div>
          <p class="blend-card-intro">${intro}</p>
          <div class="blend-trio-grid">${trioHtml}</div>
        </div>
      `;
    }).join('');

    blendsGrid.querySelectorAll('.blend-role-card').forEach(card => {
      card.addEventListener('click', () => {
        selectGrape(card.dataset.grape);
        document.querySelector('.grape-hero-section')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
      });
    });
  }

  // 2. Populate country filter dropdown in Countries & Blends
  const cbSelect = document.getElementById('cb-country-select');
  if (cbSelect && allGrapes.length > 0) {
    const prev = cbSelect.value || 'all';
    const countriesMap = new Map();
    allGrapes.forEach(g => {
      (g.countries_breakdown || []).forEach(c => {
        const key = c.country;
        const label = `${c.flag || ''} ${isEs ? (c.country_es || key) : (c.country_en || key)}`;
        if (!countriesMap.has(key)) countriesMap.set(key, label);
      });
    });
    const sortedCountries = Array.from(countriesMap.entries()).sort((a, b) => a[1].localeCompare(b[1]));
    cbSelect.innerHTML = `<option value="all">${isEs ? '🌐 Top 30 Global' : '🌐 Global Top 30'}</option>` +
      sortedCountries.map(([k, lbl]) => `<option value="${k}">${lbl}</option>`).join('');
    cbSelect.value = countriesMap.has(prev) ? prev : 'all';
  }

  renderCountriesBars(cbSelect ? cbSelect.value : 'all');
}

function renderCountriesBars(countryFilter = 'all') {
  const listEl = document.getElementById('countries-bars-list');
  if (!listEl || allGrapes.length === 0) return;
  const isEs = currentLang === 'es';

  let filtered = [...allGrapes];
  if (countryFilter !== 'all') {
    filtered = filtered.filter(g =>
      (g.countries_breakdown || []).some(c => c.country === countryFilter)
    );
    filtered.sort((a, b) => {
      const ca = (a.countries_breakdown.find(c => c.country === countryFilter) || {}).count || 0;
      const cb = (b.countries_breakdown.find(c => c.country === countryFilter) || {}).count || 0;
      return cb - ca;
    });
  } else {
    filtered.sort((a, b) => (b.total_regions || 0) - (a.total_regions || 0));
  }

  const top = filtered.slice(0, 30);
  const cColors = {
    'Francia': '#1d4ed8', 'France': '#1d4ed8',
    'España': '#dc2626', 'Spain': '#dc2626',
    'Italia': '#059669', 'Italy': '#059669',
    'Alemania': '#d97706', 'Germany': '#d97706',
    'Portugal': '#16a34a',
    'Estados Unidos': '#2563eb', 'USA': '#2563eb',
    'Austria': '#9333ea',
    'Hungría': '#0284c7', 'Hungary': '#0284c7'
  };

  listEl.innerHTML = top.map((g, idx) => {
    const dot = g.color === 'red' ? '🔴' : '🟡';
    const breakdown = g.countries_breakdown || [];
    let accum = 0;
    const segs = breakdown.slice(0, 4).map(c => {
      const pct = c.percentage || 0;
      accum += pct;
      const bg = cColors[c.country] || '#475569';
      const cname = isEs ? (c.country_es || c.country) : (c.country_en || c.country);
      const txt = pct >= 14 ? `${c.flag || ''} ${pct.toFixed(0)}%` : (pct >= 7 ? `${c.flag || ''}` : '');
      return `<div class="cb-bar-seg" style="width:${pct}%;background:${bg}" title="${cname}: ${c.count} DOs (${pct.toFixed(1)}%)">${txt}</div>`;
    }).join('');
    const rem = Math.max(0, 100 - accum);
    const remSeg = rem >= 2 ? `<div class="cb-bar-seg" style="width:${rem}%;background:#64748b" title="${isEs ? 'Otros' : 'Others'}"></div>` : '';

    return `
      <div class="cb-bar-item" data-grape="${g.name.replace(/"/g, '&quot;')}">
        <div class="cb-bar-meta">
          <div class="cb-bar-left">
            <span class="cb-bar-rank">#${idx + 1}</span>
            <span>${dot}</span>
            <span>${g.name}</span>
          </div>
          <span class="cb-bar-stat">${g.total_regions || 0} DOs · ${g.countries_count || 0} ${isEs ? 'países' : 'countries'}</span>
        </div>
        <div class="cb-bar-track">${segs}${remSeg}</div>
      </div>
    `;
  }).join('');

  listEl.querySelectorAll('.cb-bar-item').forEach(row => {
    row.addEventListener('click', () => {
      selectGrape(row.dataset.grape);
      document.querySelector('.grape-hero-section')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    });
  });
}
