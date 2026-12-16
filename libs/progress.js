/* WINE³ai — progreso de estudio local (flashcards y examen).
 * Se guarda en localStorage['wine3ai_progress'] y emite el evento 'wine3ai:progress'.
 * En la app SebastIAnus, js/app-shell.js lo sincroniza con la cuenta del usuario.
 *   { v: 1, cards: { <id>: { seen, last } }, exam: { <id>: { ok, ko, last } }, updated }
 */
(function (root) {
  'use strict';
  var KEY = 'wine3ai_progress';
  function read() {
    try { var d = JSON.parse(localStorage.getItem(KEY) || 'null'); if (d && d.v === 1) { return d; } } catch (e) { /* noop */ }
    return { v: 1, cards: {}, exam: {}, updated: 0 };
  }
  function write(d) {
    d.updated = Date.now();
    try { localStorage.setItem(KEY, JSON.stringify(d)); } catch (e) { return; }
    try { root.dispatchEvent(new CustomEvent('wine3ai:progress', { detail: d })); } catch (e) { /* noop */ }
  }
  root.WINE3AI_PROGRESS = {
    KEY: KEY,
    get: read,
    cardSeen: function (id) {
      if (!id) { return; }
      var d = read(), c = d.cards[id] || { seen: 0 };
      c.seen++; c.last = Date.now(); d.cards[id] = c; write(d);
    },
    examAnswer: function (id, correct) {
      if (!id) { return; }
      var d = read(), e = d.exam[id] || { ok: 0, ko: 0 };
      if (correct) { e.ok++; } else { e.ko++; }
      e.last = Date.now(); d.exam[id] = e; write(d);
    },
    /** Une el progreso remoto con el local (gana el mayor recuento y la fecha más reciente). */
    merge: function (remote) {
      if (!remote || remote.v !== 1) { return read(); }
      var d = read();
      ['cards', 'exam'].forEach(function (k) {
        Object.keys(remote[k] || {}).forEach(function (id) {
          var a = d[k][id] || {}, b = remote[k][id], m = {};
          Object.keys(Object.assign({}, a, b)).forEach(function (f) { m[f] = Math.max(a[f] || 0, b[f] || 0); });
          d[k][id] = m;
        });
      });
      write(d);
      return d;
    }
  };
})(window);
