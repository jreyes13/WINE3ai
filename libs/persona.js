/* WINE³ai — voz del sumiller: SebastIAnus (neutra, por defecto), SebastIAn (masculina) o SebastIAne (femenina).
 * Se guarda en localStorage['wine3ai_persona'] y emite 'wine3ai:persona'. La elige también el enlace:
 *   sebastianus.html?voz=sebastiane   (y /sebastian.html y /sebastiane.html redirigen con ?voz=…)
 * Los servidores (api/sebastianus.php, sebastianus/server/api, scripts/sebastianus_dev_server.py) reciben «persona»
 * con estos mismos identificadores y ajustan el tono; los datos y el rigor son los mismos para las tres.
 */
(function (root) {
  'use strict';
  var KEY = 'wine3ai_persona', DEFAULT = 'sebastianus';
  var LIST = {
    sebastianus: { id: 'sebastianus', name: 'SebastIAnus', emoji: '🏛️',
      es: { role: 'Voz neutra', desc: 'El tratado clásico: ciencia atemporal, objetiva y sin género.' },
      en: { role: 'Neutral voice', desc: 'The classical treatise: timeless, objective, gender-neutral science.' } },
    sebastian: { id: 'sebastian', name: 'SebastIAn', emoji: '🤵',
      es: { role: 'Voz masculina', desc: 'Mentor clásico de sala: protocolo, servicio y trato de maître.' },
      en: { role: 'Male voice', desc: 'Classic floor mentor: protocol, service and maître d’ manners.' } },
    sebastiane: { id: 'sebastiane', name: 'SebastIAne', emoji: '👩‍💼',
      es: { role: 'Voz femenina', desc: 'Head sommelier contemporánea: analítica, cata deductiva y terruño.' },
      en: { role: 'Female voice', desc: 'Contemporary head sommelier: analytical, deductive tasting and terroir.' } }
  };
  var IDS = ['sebastianus', 'sebastian', 'sebastiane'];

  function valid(id) { return Object.prototype.hasOwnProperty.call(LIST, id) ? id : null; }
  function fromUrl() {
    try {
      var q = new URLSearchParams(root.location.search);
      return valid(q.get('voz') || q.get('persona') || '');
    } catch (e) { return null; }
  }
  function stored() { try { return valid(localStorage.getItem(KEY) || ''); } catch (e) { return null; } }

  function set(id, silent) {
    id = valid(id) || DEFAULT;
    try { localStorage.setItem(KEY, id); } catch (e) { /* sin almacenamiento */ }
    // si la dirección trae ?voz=…, se actualiza para que recargar o compartir conserve la elección
    try {
      var url = new URL(root.location.href);
      if (url.searchParams.has('voz') || url.searchParams.has('persona')) {
        url.searchParams.delete('persona'); url.searchParams.set('voz', id);
        root.history.replaceState(root.history.state, '', url.toString());
      }
    } catch (e) { /* noop */ }
    if (!silent) { try { root.dispatchEvent(new CustomEvent('wine3ai:persona', { detail: id })); } catch (e) { /* noop */ } }
    return id;
  }
  function get() { return stored() || DEFAULT; }

  // Un enlace con ?voz=… fija la preferencia (quien comparte «su» sumiller)
  var u = fromUrl();
  if (u && u !== stored()) { set(u, true); }

  root.WINE3AI_PERSONA = {
    KEY: KEY, DEFAULT: DEFAULT, IDS: IDS, LIST: LIST,
    get: get,
    set: set,
    info: function (id) { return LIST[valid(id) || get()]; },
    text: function (id, lang) { var p = LIST[valid(id) || get()]; return p[lang === 'en' ? 'en' : 'es']; }
  };
})(window);
