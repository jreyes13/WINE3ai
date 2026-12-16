/* SebastIAnus — cliente de la API de cuentas (https://sebastianus.jreyes13.net/api/).
 * Sesión: token opaco guardado en Preferences (nativo) o localStorage (web).
 * Login: código por email, Sign in with Apple y Google (plugin @capgo/capacitor-social-login).
 */
(function (root) {
  'use strict';
  var SB = root.SB;
  var CFG = root.SEBASTIANUS_CONFIG || {};
  var BASE = (function () {
    var b = CFG.api || 'https://sebastianus.jreyes13.net/api/';
    return b.charAt(b.length - 1) === '/' ? b : b + '/';
  })();
  var TOKEN_KEY = 'sebastianus_token', USER_KEY = 'sebastianus_user';
  var Prefs = SB.native && SB.plugins.Preferences;
  var state = { token: null, user: null, ready: null };

  function lsGet(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function lsSet(k, v) { try { if (v == null) { localStorage.removeItem(k); } else { localStorage.setItem(k, v); } } catch (e) { /* noop */ } }

  function store(token, user) {
    state.token = token; state.user = user;
    lsSet(USER_KEY, user ? JSON.stringify(user) : null);
    if (Prefs) { return token ? Prefs.set({ key: TOKEN_KEY, value: token }) : Prefs.remove({ key: TOKEN_KEY }); }
    lsSet(TOKEN_KEY, token);
    return Promise.resolve();
  }

  function load() {
    if (!state.ready) {
      try { state.user = JSON.parse(lsGet(USER_KEY) || 'null'); } catch (e) { state.user = null; }
      state.ready = (Prefs ? Prefs.get({ key: TOKEN_KEY }).then(function (r) { return r.value; }) : Promise.resolve(lsGet(TOKEN_KEY)))
        .then(function (t) { state.token = t || null; if (!state.token) { state.user = null; } });
    }
    return state.ready;
  }

  function call(action, body, timeoutMs) {
    return load().then(function () {
      var ctrl = root.AbortController ? new AbortController() : null;
      var timer = ctrl ? setTimeout(function () { ctrl.abort(); }, timeoutMs || 60000) : null;
      var headers = { 'Content-Type': 'application/json' };
      if (state.token) { headers.Authorization = 'Bearer ' + state.token; }
      body = body || {};
      body.lang = SB.lang();
      if (/^(ask|label|menu)$/.test(action) && root.WINE3AI_PERSONA) { body.persona = root.WINE3AI_PERSONA.get(); }
      return fetch(BASE + '?a=' + encodeURIComponent(action), {
        method: 'POST', headers: headers, body: JSON.stringify(body), signal: ctrl ? ctrl.signal : undefined
      }).then(function (r) {
        return r.json().catch(function () { return { ok: false, error: 'HTTP ' + r.status }; }).then(function (j) {
          if (r.status === 401 && state.token && /^(me|cellar|conversations|study|account)/.test(action)) { store(null, null); emit(); }
          if (!r.ok || !j.ok) { var e = new Error(j.error || ('HTTP ' + r.status)); e.status = r.status; throw e; }
          return j;
        });
      }).finally(function () { if (timer) { clearTimeout(timer); } });
    });
  }

  function emit() { try { root.dispatchEvent(new CustomEvent('sebastianus:auth', { detail: state.user })); } catch (e) { /* noop */ } }

  function signedIn(j) {
    return store(j.token, j.user).then(function () { syncPersona(j.user); emit(); syncStudy(true); return j.user; });
  }

  // ---------------------------------------------------------------- voz (persona)
  // La cuenta manda si ya eligió una voz distinta de la neutra; si no, se sube la del dispositivo.
  function syncPersona(user) {
    var P = root.WINE3AI_PERSONA;
    if (!P || !user) { return; }
    if (user.persona && user.persona !== P.DEFAULT) { if (user.persona !== P.get()) { P.set(user.persona); } }
    else if (P.get() !== (user.persona || P.DEFAULT)) { call('account.update', { persona: P.get() }).catch(function () {}); }
  }
  function setPersona(id) {
    var P = root.WINE3AI_PERSONA;
    id = P.set(id);
    if (!state.token) { return Promise.resolve(id); }
    return call('account.update', { persona: id }).then(function (j) { if (j.user) { store(state.token, j.user); } return id; });
  }

  // ---------------------------------------------------------------- login social
  var social = null;
  function socialPlugin() {
    if (social) { return social; }
    var P = SB.plugins.SocialLogin;
    if (!P) { return null; }
    var opts = {};
    if (isIOS()) { opts.apple = {}; }   // iOS usa el Sign in with Apple nativo (audiencia = bundle ID)
    if (CFG.googleWebClientId) { opts.google = { webClientId: CFG.googleWebClientId, iOSClientId: CFG.googleIosClientId || undefined, iOSServerClientId: CFG.googleWebClientId, mode: 'online' }; }
    social = P.initialize(opts).then(function () { return P; });
    return social;
  }
  function providerLogin(provider) {
    var p = socialPlugin();
    if (!p) { return Promise.reject(new Error(SB.lang() === 'es' ? 'Inicio de sesión con ' + provider + ' no disponible aquí.' : provider + ' sign-in is not available here.')); }
    return p.then(function (P) {
      // Google: sin 'scopes' (email y profile van por defecto; en Android con BridgeActivity estándar se rechazan)
      return P.login({ provider: provider, options: provider === 'apple' ? { scopes: ['email', 'name'] } : {} });
    }).then(function (res) {
      var r = res && res.result || {};
      var idToken = r.idToken || (r.authentication && r.authentication.idToken);
      if (!idToken) { throw new Error('Sin idToken del proveedor'); }
      var name = r.profile ? [r.profile.givenName, r.profile.familyName].filter(Boolean).join(' ') : '';
      return call('auth.' + provider, { id_token: idToken, name: name, device: deviceName() });
    }).then(signedIn);
  }
  function isIOS() { return SB.native && root.Capacitor && root.Capacitor.getPlatform && root.Capacitor.getPlatform() === 'ios'; }
  function deviceName() {
    var ua = navigator.userAgent || '';
    return (SB.native ? (/iPhone|iPad/.test(ua) ? 'iOS' : 'Android') : 'Web') + ' · ' + (/(iPhone|iPad|Android [\d.]+|Macintosh|Windows)/.exec(ua) || [''])[0];
  }

  // ---------------------------------------------------------------- sincronización del estudio
  var syncTimer = null, STUDY_KEY = 'wine3ai_progress';
  function syncStudy(pullFirst) {
    var P = root.WINE3AI_PROGRESS;
    if (!state.token || !P) { return Promise.resolve(); }
    var pull = pullFirst ? call('study.get').then(function (j) {
      var it = j.items && j.items[STUDY_KEY];
      if (it) { try { P.merge(JSON.parse(it.data)); } catch (e) { /* datos remotos corruptos: se ignoran */ } }
    }) : Promise.resolve();
    return pull.then(function () {
      var items = {}; items[STUDY_KEY] = JSON.stringify(P.get());
      return call('study.save', { items: items });
    }).catch(function () { /* sin conexión: se reintenta en el próximo cambio */ });
  }
  root.addEventListener('wine3ai:progress', function () {
    clearTimeout(syncTimer);
    syncTimer = setTimeout(function () { syncStudy(false); }, 4000);
  });

  root.SBApi = {
    base: BASE,
    ready: load,
    call: call,
    user: function () { return state.user; },
    signedIn: function () { return !!state.token; },
    emailStart: function (email) { return call('auth.email.start', { email: email }); },
    emailVerify: function (email, code) { return call('auth.email.verify', { email: email, code: code, device: deviceName() }).then(signedIn); },
    apple: function () { return providerLogin('apple'); },
    google: function () { return providerLogin('google'); },
    // Apple sólo en iOS: en Android el plugin necesita un servidor de retorno y la App Store sólo lo exige en iOS
    socialAvailable: { apple: !!(SB.plugins.SocialLogin && isIOS()), google: !!(CFG.googleWebClientId && SB.plugins.SocialLogin) },
    logout: function () {
      var P = SB.plugins.SocialLogin;
      return call('auth.logout').catch(function () {}).then(function () {
        if (P) { ['apple', 'google'].forEach(function (p) { P.logout({ provider: p }).catch(function () {}); }); }
        return store(null, null);
      }).then(emit);
    },
    deleteAccount: function () { return call('account.delete', { confirm: 'DELETE' }).then(function () { return store(null, null); }).then(emit); },
    setPersona: setPersona,
    refresh: function () { return call('me').then(function (j) { if (j.user) { store(state.token, j.user); syncPersona(j.user); } else if (state.token) { store(null, null); } emit(); return j; }); },
    syncStudy: syncStudy
  };
  load().then(function () { if (state.token) { syncStudy(true); } });
})(window);
