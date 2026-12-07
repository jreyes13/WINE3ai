/* SebastIAnus — buscador local sobre el saber de WINE³ai (BM25, sin conexión).
 * Índice generado por sebastianus/build.mjs en knowledge/index.json:
 *   docs[] = { t: tipo, id, ti: título ES, te: título EN, k: claves, es: texto ES, en: texto EN }
 */
(function (root) {
  'use strict';

  var TYPE_LABEL = {
    art: { es: 'WINEp3dIA', en: 'WINEp3dIA' },
    card: { es: 'Ficha de estudio', en: 'Study card' },
    grape: { es: 'Uva', en: 'Grape' },
    prod: { es: 'Productor icónico', en: 'Iconic producer' },
    reg: { es: 'Denominación', en: 'Appellation' },
    pair: { es: 'Regla de maridaje', en: 'Pairing rule' }
  };
  var STOP = {};
  ('de la el en y a los las del que se con por un una para es al lo como su sus mas más o u ' +
   'the of and in to a is for on with as by an or be are what which how why vino vinos wine wines ' +
   'qué que cual cuál cómo como me mi te tu este esta esto ese esa hay ser son tiene tienen sobre entre')
    .split(' ').forEach(function (w) { STOP[w] = 1; });

  function norm(s) {
    return String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '');
  }
  function tokens(s) {
    var out = [];
    norm(s).split(/[^a-z0-9]+/).forEach(function (w) {
      if (w.length < 3 || STOP[w]) { return; }
      if (w.length > 4 && /s$/.test(w)) { w = w.slice(0, -1); }
      out.push(w);
    });
    return out;
  }

  var state = { docs: null, postings: null, lens: null, avg: 0, loading: null };

  function build(docs) {
    var postings = {}, lens = new Array(docs.length), total = 0, titles = new Array(docs.length);
    docs.forEach(function (d, i) {
      titles[i] = {};
      tokens(d.ti + ' ' + d.te).forEach(function (t) { titles[i][t] = 1; });
      var tf = {};
      var add = function (text, w) { tokens(text).forEach(function (t) { tf[t] = (tf[t] || 0) + w; }); };
      add(d.ti + ' ' + d.te, 4);
      add(d.k, 2);
      add(d.es, 1);
      if (d.en !== d.es) { add(d.en, 1); }
      var len = 0;
      Object.keys(tf).forEach(function (t) { (postings[t] = postings[t] || []).push([i, tf[t]]); len += tf[t]; });
      lens[i] = len; total += len;
    });
    state.titles = titles;
    state.docs = docs; state.postings = postings; state.lens = lens; state.avg = total / Math.max(1, docs.length);
  }

  function load() {
    if (state.docs) { return Promise.resolve(); }
    if (!state.loading) {
      state.loading = fetch('knowledge/index.json')
        .then(function (r) { if (!r.ok) { throw new Error('HTTP ' + r.status); } return r.json(); })
        .then(function (j) { build(j.docs || []); });
    }
    return state.loading;
  }

  /** Devuelve los k documentos más relevantes: [{doc, score}] */
  function search(query, k) {
    k = k || 6;
    var q = tokens(query).filter(function (t, i, a) { return a.indexOf(t) === i; });
    var N = state.docs.length, scores = {}, hits = {};
    var K1 = 1.2, B = 0.75;
    q.forEach(function (t) {
      var plist = state.postings[t];
      if (!plist) {
        // coincidencia por prefijo para palabras parciales o flexionadas
        var pref = t.slice(0, 5);
        Object.keys(state.postings).some(function (key) { if (key.indexOf(pref) === 0) { plist = state.postings[key]; return true; } return false; });
        if (!plist) { return; }
      }
      var idf = Math.log(1 + (N - plist.length + 0.5) / (plist.length + 0.5));
      plist.forEach(function (p) {
        var tf = p[1], len = state.lens[p[0]];
        scores[p[0]] = (scores[p[0]] || 0) + idf * (tf * (K1 + 1)) / (tf + K1 * (1 - B + B * len / state.avg));
        hits[p[0]] = (hits[p[0]] || 0) + 1;
        if (state.titles[p[0]][t]) { scores[p[0]] += 3 * idf; }   // la palabra está en el título
      });
    });
    // factor de coordinación: premia los documentos que cubren más palabras de la pregunta
    Object.keys(scores).forEach(function (i) { var c = hits[i] / Math.max(1, q.length); scores[i] *= 0.4 + 0.6 * c;
      var d = state.docs[i];   // fichas de entidad (uva, productor, denominación) cuyo título coincide: primero
      if ((d.t === 'grape' || d.t === 'prod' || d.t === 'reg') && q.some(function (t) { return state.titles[i][t]; })) { scores[i] *= 2; }
    });
    var ranked = Object.keys(scores).map(function (i) { return { doc: state.docs[i], score: scores[i] }; })
      .sort(function (a, b) { return b.score - a.score; });
    // diversidad: como mucho 3 documentos del mismo tipo
    var perType = {}, out = [];
    for (var i = 0; i < ranked.length && out.length < k; i++) {
      var t = ranked[i].doc.t;
      if ((perType[t] = (perType[t] || 0) + 1) <= 3) { out.push(ranked[i]); }
    }
    return out;
  }

  function title(doc, lang) { return lang === 'en' ? (doc.te || doc.ti) : doc.ti; }
  function text(doc, lang) { return lang === 'en' ? (doc.en || doc.es) : doc.es; }
  function label(doc, lang) { return (TYPE_LABEL[doc.t] || {})[lang] || doc.t; }

  /** Contexto compacto para el modelo: [{n, title, text}] con un tope total de caracteres. */
  function context(results, lang, maxChars) {
    maxChars = maxChars || 6000;
    var per = Math.floor(maxChars / Math.max(1, results.length)), out = [];
    results.forEach(function (r, i) {
      out.push({ n: i + 1, id: r.doc.t + ':' + r.doc.id, title: label(r.doc, lang) + ' · ' + title(r.doc, lang), text: text(r.doc, lang).slice(0, per) });
    });
    return out;
  }

  /** Documento por identificador «tipo:id» (para reabrir fuentes guardadas en el historial). */
  function byKey(key) {
    if (!state.docs) { return null; }
    if (!state.byKey) { state.byKey = {}; state.docs.forEach(function (d) { state.byKey[d.t + ':' + d.id] = d; }); }
    return state.byKey[key] || null;
  }

  root.WineKnowledge = { load: load, search: search, byKey: byKey, context: context, title: title, text: text, label: label,
    count: function () { return state.docs ? state.docs.length : 0; } };
})(window);
