/* SebastIAnus — capa común inyectada en todas las páginas de WINE³ai dentro de la app. */
(function () {
  'use strict';
  var DEFAULT_API = window.SEBASTIANUS_DEFAULT_API || 'https://wine3ai.jreyes13.net/api/sebastianus.php';
  var cap = window.Capacitor;
  var native = !!(cap && cap.isNativePlatform && cap.isNativePlatform());
  var api = null;
  try { api = localStorage.getItem('sebastianus_api'); } catch (e) { /* sin almacenamiento */ }
  // En el navegador local (scripts/sebastianus_dev_server.py --root sebastianus/www) se usa el proxy del propio servidor.
  var localDev = !native && /^(127\.0\.0\.1|localhost)$/.test(location.hostname);
  window.SEBASTIANUS_API = api || (localDev ? 'api/sebastianus.php' : DEFAULT_API);
  var plugins = (cap && cap.Plugins) || {};

  window.SB = {
    native: native,
    plugins: plugins,
    lang: function () {
      var stored = null;
      try { stored = localStorage.getItem('sebastianus_lang'); } catch (e) { /* noop */ }
      if (stored === 'es' || stored === 'en') { return stored; }
      return /^en/i.test(navigator.language || '') ? 'en' : 'es';
    },
    setLang: function (l) { try { localStorage.setItem('sebastianus_lang', l); } catch (e) { /* noop */ } },
    haptic: function (style) {
      if (native && plugins.Haptics) { plugins.Haptics.impact({ style: style || 'LIGHT' }).catch(function () {}); }
    },
    share: function (title, text) {
      if (native && plugins.Share) { return plugins.Share.share({ title: title, text: text, dialogTitle: title }); }
      if (navigator.share) { return navigator.share({ title: title, text: text }); }
      return Promise.reject(new Error('share no disponible'));
    }
  };

  document.addEventListener('DOMContentLoaded', function () {
    document.body.classList.add('sb-app');
    if (native && plugins.StatusBar) { plugins.StatusBar.setStyle({ style: 'DARK' }).catch(function () {}); }
    var page = location.pathname.split('/').pop() || 'index.html';
    if (page !== 'index.html' && page !== 'index_es.html' && page !== '') {
      var a = document.createElement('a');
      a.href = 'index.html';
      a.className = 'sb-home-btn';
      a.setAttribute('aria-label', 'SebastIAnus');
      a.textContent = '🍷 SebastIAnus';
      document.body.appendChild(a);
    }
  });
})();
