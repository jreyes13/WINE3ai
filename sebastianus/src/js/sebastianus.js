/* SebastIAnus — portada de la app: chat con el saber de WINE³ai, lectura de etiquetas y de cartas.
 * Regla del proyecto: todo texto que devuelve un modelo se pinta con textContent, nunca innerHTML.
 */
(function () {
  'use strict';

  var SB = window.SB, K = window.WineKnowledge, API = window.SBApi;
  var lang = SB.lang();
  var history = [];          // [{role:'user'|'model', text}] — sólo se envía si no hay sesión
  var conversationId = null; // con sesión, el historial vive en el servidor
  var busy = false;

  var I18N = {
    es: {
      subtitle: 'Sumiller de WINE³ai', hello: '¡Hola! Soy SebastIAnus.',
      intro: 'Pregúntame de vino: respondo apoyándome en la enciclopedia, las uvas, las denominaciones y los productores de WINE³ai. También leo etiquetas y cartas de vinos con la cámara.',
      scanLabel: 'Leer etiqueta', scanLabelHint: 'Productor, añada, D.O. y avisos', scanMenu: 'Leer carta',
      scanMenuHint: 'Elige el mejor vino para tu plato', try: 'Prueba a preguntar', placeholder: 'Pregunta a SebastIAnus…',
      tabMap: 'Mapa', tabGrapes: 'Uvas', tabStudy: 'Estudio', tabMore: 'Más',
      sources: 'Fuentes WINE³ai', offline: 'No puedo conectar con el modelo ahora mismo. Esto es lo que dice WINE³ai sin conexión:',
      thinking: 'SebastIAnus está pensando…', reading: 'Leyendo la imagen…', related: 'Relacionado en WINE³ai',
      producer: 'Productor', wine: 'Vino', vintage: 'Añada', appellation: 'Denominación', country: 'País', grapes: 'Uvas',
      confidence: 'Confianza', warnings: 'Avisos', menuTitle: 'Leer la carta de vinos', menuDish: '¿Qué vas a comer? (opcional)',
      menuDishPh: 'p. ej. cordero asado, sushi, quesos azules…', menuShoot: 'Fotografiar la carta', menuPicks: 'Mi recomendación',
      menuFound: 'Vinos detectados', more: 'Más de WINE³ai', share: 'Compartir', openModule: 'Abrir en WINE³ai',
      noCamera: 'No se pudo obtener la imagen.', error: 'Algo ha fallado', exam: 'Examen tipo test', iconic: 'Productores icónicos',
      radar: 'Radar de vinos', tools: 'Herramientas clásicas de SebastIAnus', privacy: 'Privacidad y avisos',
      account: 'Tu cuenta', signIn: 'Iniciar sesión', signInWhy: 'Con tu cuenta guardas Mi bodega, tus conversaciones y tu progreso de estudio en todos tus dispositivos, y tienes más consultas al día.',
      email: 'Tu email', sendCode: 'Enviarme un código', codeSent: 'Te hemos enviado un código de 6 dígitos a', code: 'Código', verify: 'Entrar',
      orWith: 'o continúa con', apple: 'Continuar con Apple', google: 'Continuar con Google', signOut: 'Cerrar sesión',
      deleteAccount: 'Eliminar mi cuenta', deleteConfirm: '¿Seguro? Se borrarán tu cuenta, Mi bodega, tus conversaciones y tu progreso. No se puede deshacer.',
      cellar: 'Mi bodega', history: 'Mis conversaciones', newChat: 'Nueva conversación', saveCellar: 'Guardar en Mi bodega', saved: 'Guardado ✓',
      emptyCellar: 'Aún no has guardado vinos. Lee una etiqueta o una carta y pulsa «Guardar en Mi bodega».', emptyHistory: 'Aún no tienes conversaciones guardadas.',
      notes: 'Notas de cata', rating: 'Puntuación (0-100)', save: 'Guardar', remove: 'Eliminar', queries: 'Consultas hoy', loginToSave: 'Inicia sesión para guardar.',
      loginCta: 'Iniciar sesión para seguir',
      voice: 'Elige tu sumiller', voiceWhy: 'Cambia el tono y el trato; los datos y el rigor son los mismos.', shareVoice: 'Compartir este sumiller'
    },
    en: {
      subtitle: 'WINE³ai sommelier', hello: "Hi! I'm SebastIAnus.",
      intro: "Ask me about wine: I answer using WINE³ai's encyclopedia, grapes, appellations and producers. I can also read wine labels and wine lists with the camera.",
      scanLabel: 'Read a label', scanLabelHint: 'Producer, vintage, appellation and warnings', scanMenu: 'Read a wine list',
      scanMenuHint: 'Pick the best wine for your dish', try: 'Try asking', placeholder: 'Ask SebastIAnus…',
      tabMap: 'Map', tabGrapes: 'Grapes', tabStudy: 'Study', tabMore: 'More',
      sources: 'WINE³ai sources', offline: "I can't reach the model right now. Here's what WINE³ai says offline:",
      thinking: 'SebastIAnus is thinking…', reading: 'Reading the image…', related: 'Related in WINE³ai',
      producer: 'Producer', wine: 'Wine', vintage: 'Vintage', appellation: 'Appellation', country: 'Country', grapes: 'Grapes',
      confidence: 'Confidence', warnings: 'Warnings', menuTitle: 'Read the wine list', menuDish: 'What are you eating? (optional)',
      menuDishPh: 'e.g. roast lamb, sushi, blue cheese…', menuShoot: 'Photograph the list', menuPicks: 'My recommendation',
      menuFound: 'Wines found', more: 'More from WINE³ai', share: 'Share', openModule: 'Open in WINE³ai',
      noCamera: 'Could not get the image.', error: 'Something went wrong', exam: 'Multiple-choice exam', iconic: 'Iconic producers',
      radar: 'Wine radar', tools: "SebastIAnus's classic tools", privacy: 'Privacy & notices',
      account: 'Your account', signIn: 'Sign in', signInWhy: 'With an account you keep My cellar, your conversations and your study progress across devices, and get more questions per day.',
      email: 'Your email', sendCode: 'Email me a code', codeSent: 'We sent a 6-digit code to', code: 'Code', verify: 'Sign in',
      orWith: 'or continue with', apple: 'Continue with Apple', google: 'Continue with Google', signOut: 'Sign out',
      deleteAccount: 'Delete my account', deleteConfirm: 'Are you sure? Your account, My cellar, conversations and progress will be deleted. This cannot be undone.',
      cellar: 'My cellar', history: 'My conversations', newChat: 'New conversation', saveCellar: 'Save to My cellar', saved: 'Saved ✓',
      emptyCellar: 'No wines yet. Read a label or a wine list and tap "Save to My cellar".', emptyHistory: 'No saved conversations yet.',
      notes: 'Tasting notes', rating: 'Score (0-100)', save: 'Save', remove: 'Delete', queries: 'Questions today', loginToSave: 'Sign in to save.',
      loginCta: 'Sign in to continue',
      voice: 'Choose your sommelier', voiceWhy: 'It changes the tone and manner; facts and rigour stay the same.', shareVoice: 'Share this sommelier'
    }
  };
  var SUGGEST = {
    es: ['¿Qué es el velo de flor?', 'Diferencias entre Rioja y Ribera del Duero', '¿Qué vino con un cordero asado?',
      '¿Cómo es la Garnacha en boca?', 'Háblame de Vega Sicilia', '¿Qué es la fermentación maloláctica?'],
    en: ['What is flor yeast?', 'Rioja vs Ribera del Duero', 'Which wine with roast lamb?',
      'What does Grenache taste like?', 'Tell me about Vega Sicilia', 'What is malolactic fermentation?']
  };
  var MODULE_FOR = { art: 'winepedia.html', card: 'flashcards.html', grape: 'grapes.html', prod: 'iconic.html', reg: 'map.html', pair: 'sebastianus.html' };

  var $ = function (id) { return document.getElementById(id); };
  var P = window.WINE3AI_PERSONA;
  function pName() { return P ? P.info().name : 'SebastIAnus'; }
  // Los textos dicen «SebastIAnus»; se muestra el nombre de la voz elegida
  var t = function (k) { return String(I18N[lang][k] || I18N.es[k] || k).replace(/SebastIAnus/g, pName()); };
  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) { e.className = cls; }
    if (text != null) { e.textContent = text; }
    return e;
  }
  function scrollDown() { var c = $('chat'); c.scrollTop = c.scrollHeight; }

  // ------------------------------------------------------------------ idioma
  function applyLang() {
    document.documentElement.lang = lang;
    document.querySelectorAll('[data-i18n]').forEach(function (n) { n.textContent = t(n.getAttribute('data-i18n')); });
    $('ask-input').placeholder = t('placeholder');
    $('lang-btn').textContent = lang === 'es' ? 'EN' : 'ES';
    var box = $('suggestions');
    box.textContent = '';
    SUGGEST[lang].forEach(function (q) {
      var b = el('button', 'chip', q);
      b.type = 'button';
      b.addEventListener('click', function () { ask(q); });
      box.appendChild(b);
    });
  }

  // ------------------------------------------------------------------ voz
  function applyPersona() {
    if (!P) { return; }
    var p = P.info();
    $('persona-btn').textContent = p.emoji;
    $('persona-name').textContent = p.name;
    document.title = p.name + ' · WINE³ai';
    applyLang();
  }
  function openPersona() {
    if (!P) { return; }
    openSheet('SebastIAnus', t('voice'), function (body) {
      body.appendChild(el('p', 'text-sm text-slate-400', t('voiceWhy')));
      P.IDS.forEach(function (id) {
        var p = P.LIST[id], txt = P.text(id, lang), on = id === P.get();
        var b = btn('sheet-link w-full text-left mt-2' + (on ? ' ring-1 ring-amber-400/60' : ''), '', function () {
          API.setPersona(id).catch(function () {});
          SB.haptic('LIGHT'); closeSheet();
        });
        b.setAttribute('aria-pressed', on ? 'true' : 'false');
        b.appendChild(el('span', 'text-2xl', p.emoji));
        var col = el('span', 'flex flex-col');
        col.appendChild(el('span', 'text-white font-semibold', p.name + ' · ' + txt.role));
        col.appendChild(el('span', 'text-xs text-slate-400', txt.desc));
        b.appendChild(col);
        body.appendChild(b);
      });
      body.appendChild(btn('w-full mt-5 py-2 text-sm text-slate-400 underline', '↗ ' + t('shareVoice'), function () {
        var url = 'https://sebastianus.jreyes13.net/?voz=' + P.get();
        SB.share(pName(), url).catch(function () {});
      }));
    });
  }

  // ------------------------------------------------------------------ red
  function post(body, timeoutMs) {
    var mode = body.mode; delete body.mode;
    return API.call(mode, body, timeoutMs);
  }
  /** Error con botón de «Iniciar sesión» cuando se agota el cupo anónimo. */
  function errorBox(container, err) {
    container.appendChild(el('div', 'text-amber-300', err.message));
    if (err.status === 429 && !API.signedIn()) {
      var b = el('button', 'mt-3 px-4 py-2 rounded-xl bg-wine-700 text-white text-sm font-semibold', t('loginCta'));
      b.type = 'button'; b.addEventListener('click', openAccount);
      container.appendChild(b);
    }
  }

  // ------------------------------------------------------------------ burbujas
  function hideWelcome() { $('welcome').classList.add('hidden'); }
  function userBubble(text) { hideWelcome(); $('messages').appendChild(el('div', 'bubble-user', text)); scrollDown(); }
  function botBubble() {
    var wrap = el('div', 'bubble-bot');
    var typing = el('div', 'typing flex items-center gap-1');
    typing.appendChild(el('span')); typing.appendChild(el('span')); typing.appendChild(el('span'));
    var lbl = el('small', 'ml-2 text-slate-400 text-xs', t('thinking'));
    typing.appendChild(lbl);
    wrap.appendChild(typing);
    $('messages').appendChild(wrap);
    scrollDown();
    return {
      el: wrap,
      status: function (s) { lbl.textContent = s; },
      clear: function () { wrap.textContent = ''; },
    };
  }
  function sourceChips(container, results, title) {
    if (!results.length) { return; }
    container.appendChild(el('p', 'mt-3 text-[11px] uppercase tracking-widest text-slate-500 font-mono', title || t('sources')));
    var row = el('div', 'bubble-meta');
    results.forEach(function (r, i) {
      var b = el('button', 'src-chip', '[' + (i + 1) + '] ' + K.title(r.doc, lang));
      b.type = 'button';
      b.addEventListener('click', function () { openDoc(r.doc); });
      row.appendChild(b);
    });
    container.appendChild(row);
  }
  function shareButton(container, title, text) {
    var b = el('button', 'mt-3 text-xs text-slate-400 underline underline-offset-4', '↗ ' + t('share'));
    b.type = 'button';
    b.addEventListener('click', function () { SB.share(title, text).catch(function () {}); });
    container.appendChild(b);
  }

  // ------------------------------------------------------------------ chat con conocimiento
  function ask(q) {
    q = String(q || '').trim();
    if (!q || busy) { return; }
    busy = true; $('ask-send').disabled = true;
    SB.haptic('LIGHT');
    userBubble(q);
    var bot = botBubble();
    var results = [];
    K.load().then(function () {
      results = K.search(q, 6);
      var hist = API.signedIn() ? [] : history.slice(-6).map(function (h) { return { role: h.role, text: h.text.slice(0, 600) }; });
      return post({ mode: 'ask', message: q, context: K.context(results, lang, 6000), history: hist, conversation_id: conversationId });
    }).then(function (j) {
      if (j.conversation_id) { conversationId = j.conversation_id; }
      bot.clear();
      bot.el.appendChild(el('div', '', j.text));
      // muestra primero las fuentes citadas [n]; si no cita ninguna, las tres más relevantes
      var cited = [];
      String(j.text).replace(/\[(\d+)\]/g, function (_, n) { var r = results[n - 1]; if (r && cited.indexOf(r) < 0) { cited.push(r); } });
      sourceChips(bot.el, cited.length ? cited : results.slice(0, 3));
      shareButton(bot.el, 'SebastIAnus', q + '\n\n' + j.text);
      history.push({ role: 'user', text: q }, { role: 'model', text: j.text });
    }).catch(function (err) {
      bot.clear();
      if (err && [400, 404, 413, 429, 503].indexOf(err.status) >= 0) {   // límite de uso, cupo o petición inválida
        errorBox(bot.el, err);
      } else {
        bot.el.appendChild(el('div', 'text-slate-300', t('offline')));
      }
      results.slice(0, 3).forEach(function (r) {
        var box = el('div', 'mt-3 pick');
        box.appendChild(el('p', 'text-[11px] font-mono text-amber-400', K.label(r.doc, lang)));
        box.appendChild(el('p', 'font-semibold text-white mt-0.5', K.title(r.doc, lang)));
        box.appendChild(el('p', 'text-sm text-slate-300 mt-1', K.text(r.doc, lang).slice(0, 320) + '…'));
        box.addEventListener('click', function () { openDoc(r.doc); });
        bot.el.appendChild(box);
      });
    }).finally(function () { busy = false; $('ask-send').disabled = false; scrollDown(); });
  }

  // ------------------------------------------------------------------ hoja inferior
  function openSheet(kicker, title, fill) {
    $('sheet-kicker').textContent = kicker || '';
    $('sheet-title').textContent = title || '';
    var body = $('sheet-body');
    body.textContent = '';
    fill(body);
    $('sheet').classList.remove('hidden');
  }
  function closeSheet() { $('sheet').classList.add('hidden'); }
  function openDoc(doc) {
    openSheet(K.label(doc, lang), K.title(doc, lang), function (body) {
      body.appendChild(el('p', 'whitespace-pre-wrap', K.text(doc, lang)));
      var a = el('a', 'sheet-link mt-2', '→ ' + t('openModule'));
      a.href = MODULE_FOR[doc.t] || 'winepedia.html';
      body.appendChild(a);
    });
  }

  // ------------------------------------------------------------------ cámara
  function downscale(dataUrl, maxSide) {
    return new Promise(function (resolve) {
      var img = new Image();
      img.onload = function () {
        var s = Math.min(1, maxSide / Math.max(img.width, img.height));
        var c = document.createElement('canvas');
        c.width = Math.round(img.width * s); c.height = Math.round(img.height * s);
        c.getContext('2d').drawImage(img, 0, 0, c.width, c.height);
        resolve(c.toDataURL('image/jpeg', 0.85));
      };
      img.onerror = function () { resolve(dataUrl); };
      img.src = dataUrl;
    });
  }
  function getImage() {
    var Camera = SB.plugins.Camera;
    if (SB.native && Camera) {
      return Camera.getPhoto({
        resultType: 'dataUrl', source: 'PROMPT', quality: 80, width: 1600, correctOrientation: true,
        promptLabelHeader: 'SebastIAnus', promptLabelPhoto: lang === 'es' ? 'Elegir de la fototeca' : 'From photo library',
        promptLabelPicture: lang === 'es' ? 'Hacer foto' : 'Take photo', promptLabelCancel: lang === 'es' ? 'Cancelar' : 'Cancel'
      }).then(function (p) { return downscale(p.dataUrl, 1600); });
    }
    return new Promise(function (resolve, reject) {
      var input = $('file-fallback');
      input.value = '';
      input.onchange = function () {
        var f = input.files && input.files[0];
        if (!f) { return reject(new Error('cancel')); }
        var fr = new FileReader();
        fr.onload = function () { downscale(fr.result, 1600).then(resolve); };
        fr.onerror = reject;
        fr.readAsDataURL(f);
      };
      input.click();
    });
  }
  function thumb(container, dataUrl) {
    var img = el('img', 'w-24 h-24 object-cover rounded-xl border border-white/10 mb-3');
    img.src = dataUrl; img.alt = '';
    container.appendChild(img);
  }

  // ------------------------------------------------------------------ etiqueta
  function scanLabel() {
    if (busy) { return; }
    getImage().then(function (dataUrl) {
      busy = true;
      hideWelcome();
      var bot = botBubble(); bot.status(t('reading'));
      return post({ mode: 'label', image: dataUrl }, 90000).then(function (j) {
        var d = j.data || {};
        bot.clear();
        thumb(bot.el, dataUrl);
        var dl = el('dl', 'kv');
        [['producer', d.producer], ['wine', d.wine_name], ['vintage', d.vintage], ['appellation', d.appellation],
          ['country', d.country], ['grapes', (d.grapes || []).join(', ')],
          ['confidence', typeof d.confidence === 'number' ? Math.round(d.confidence * 100) + ' %' : '']].forEach(function (row) {
          if (!row[1]) { return; }
          dl.appendChild(el('dt', '', t(row[0])));
          dl.appendChild(el('dd', '', row[1]));
        });
        bot.el.appendChild(dl);
        (d.warnings || []).forEach(function (w) { bot.el.appendChild(el('div', 'warn mt-3', '⚠ ' + w)); });
        // enlaza la etiqueta con el saber de WINE³ai: denominación, uvas y productor
        return K.load().then(function () {
          var q = [d.appellation, d.producer, (d.grapes || []).join(' ')].filter(Boolean).join(' ');
          saveButton(bot.el, { producer: d.producer, wine_name: d.wine_name, vintage: d.vintage, appellation: d.appellation,
            country: d.country, grapes: d.grapes || [] }, 'label');
          sourceChips(bot.el, q ? K.search(q, 5) : [], t('related'));
          shareButton(bot.el, 'SebastIAnus', [d.producer, d.wine_name, d.vintage, d.appellation].filter(Boolean).join(' · '));
          history.push({ role: 'model', text: 'Etiqueta leída: ' + JSON.stringify(d) });
        });
      }).catch(function (err) {
        bot.clear(); errorBox(bot.el, err);
      });
    }).catch(function (err) {
      if (err && err.message && !/cancel/i.test(err.message)) { alert(t('noCamera')); }
    }).finally(function () { busy = false; scrollDown(); });
  }

  // ------------------------------------------------------------------ carta de vinos
  function scanMenu() {
    if (busy) { return; }
    openSheet('SebastIAnus', t('menuTitle'), function (body) {
      body.appendChild(el('label', 'block text-xs text-slate-400 font-mono', t('menuDish')));
      var dish = el('input', 'w-full mt-2 rounded-xl bg-white/5 border border-white/10 px-4 py-3 text-white');
      dish.placeholder = t('menuDishPh'); dish.maxLength = 200;
      body.appendChild(dish);
      var go = el('button', 'w-full mt-3 py-3.5 rounded-2xl bg-gradient-to-r from-wine-700 to-wine-600 text-white font-semibold', '📷 ' + t('menuShoot'));
      go.type = 'button';
      go.addEventListener('click', function () { var d = dish.value.trim(); closeSheet(); readMenu(d); });
      body.appendChild(go);
    });
  }
  function readMenu(dish) {
    getImage().then(function (dataUrl) {
      busy = true;
      if (dish) { userBubble('🍽 ' + dish); } else { hideWelcome(); }
      var bot = botBubble(); bot.status(t('reading'));
      return post({ mode: 'menu', image: dataUrl, dish: dish }, 90000).then(function (j) {
        var d = j.data || {};
        bot.clear();
        thumb(bot.el, dataUrl);
        bot.el.appendChild(el('p', 'text-[11px] uppercase tracking-widest text-amber-400 font-mono', t('menuPicks')));
        (d.picks || []).forEach(function (p, i) {
          var box = el('div', 'pick mt-2');
          box.appendChild(el('p', 'font-semibold text-white', (i + 1) + '. ' + p.name + (p.price ? ' · ' + p.price : '')));
          box.appendChild(el('p', 'text-sm text-slate-300 mt-1', p.reason));
          saveButton(box, { wine_name: p.name, price: p.price, reason: p.reason }, 'menu');
          bot.el.appendChild(box);
        });
        if (d.advice) { bot.el.appendChild(el('p', 'mt-3 text-slate-200', d.advice)); }
        if ((d.wines || []).length) {
          bot.el.appendChild(el('p', 'mt-3 text-xs text-slate-500', t('menuFound') + ': ' + d.wines.length));
        }
        return K.load().then(function () {
          sourceChips(bot.el, K.search((dish || '') + ' maridaje pairing ' + (d.picks || []).map(function (p) { return p.name; }).join(' '), 4), t('related'));
          shareButton(bot.el, 'SebastIAnus', (d.picks || []).map(function (p) { return p.name + ' — ' + p.reason; }).join('\n'));
        });
      }).catch(function (err) {
        bot.clear(); errorBox(bot.el, err);
      });
    }).catch(function (err) {
      if (err && err.message && !/cancel/i.test(err.message)) { alert(t('noCamera')); }
    }).finally(function () { busy = false; scrollDown(); });
  }

  // ------------------------------------------------------------------ cuenta
  function btn(cls, text, onClick) {
    var b = el('button', cls, text); b.type = 'button';
    if (onClick) { b.addEventListener('click', onClick); }
    return b;
  }
  var BTN = 'w-full mt-3 py-3.5 rounded-2xl font-semibold';
  function accountBadge() {
    var u = API.user();
    $('account-btn').textContent = u ? '👤 ' + (u.name || (u.email || '').split('@')[0] || '✓') : '👤';
  }
  function busyBtn(b, on) { b.disabled = on; b.style.opacity = on ? '.5' : ''; }
  function openAccount() {
    var u = API.user();
    openSheet('SebastIAnus', u ? t('account') : t('signIn'), function (body) {
      if (u) { return accountView(body, u); }
      body.appendChild(el('p', 'text-slate-300', t('signInWhy')));
      var msg = el('p', 'text-sm text-amber-300 mt-2 hidden');
      // Apple primero en iOS (exigencia de Apple cuando hay otros logins sociales)
      var social = [];
      if (API.socialAvailable.apple) { social.push(btn(BTN + ' bg-white text-black', t('apple'), function () { go(this, API.apple()); })); }
      if (API.socialAvailable.google) { social.push(btn(BTN + ' bg-white/10 text-white border border-white/15', t('google'), function () { go(this, API.google()); })); }
      social.forEach(function (b) { body.appendChild(b); });
      if (social.length) { body.appendChild(el('p', 'text-center text-xs text-slate-500 font-mono mt-4', t('orWith') + ' email')); }
      var email = el('input', 'w-full mt-3 rounded-xl bg-white/5 border border-white/10 px-4 py-3 text-white');
      email.type = 'email'; email.autocomplete = 'email'; email.placeholder = t('email'); email.setAttribute('inputmode', 'email');
      body.appendChild(email);
      var send = btn(BTN + ' bg-gradient-to-r from-wine-700 to-wine-600 text-white', t('sendCode'), function () {
        var b = this; busyBtn(b, true); msg.classList.add('hidden');
        API.emailStart(email.value.trim()).then(function () { codeStep(body, email.value.trim().toLowerCase()); })
          .catch(function (e) { msg.textContent = e.message; msg.classList.remove('hidden'); }).finally(function () { busyBtn(b, false); });
      });
      body.appendChild(send);
      body.appendChild(msg);
      var legal = el('a', 'block text-center text-xs text-slate-500 underline mt-4', t('privacy'));
      legal.href = 'privacy.html';
      body.appendChild(legal);
      function go(b, promise) {
        busyBtn(b, true); msg.classList.add('hidden');
        promise.then(function () { closeSheet(); SB.haptic('MEDIUM'); })
          .catch(function (e) { if (!/cancel/i.test(e.message || '')) { msg.textContent = e.message; msg.classList.remove('hidden'); } })
          .finally(function () { busyBtn(b, false); });
      }
    });
  }
  function codeStep(body, email) {
    body.textContent = '';
    body.appendChild(el('p', 'text-slate-300', t('codeSent') + ' ' + email));
    var code = el('input', 'w-full mt-3 rounded-xl bg-white/5 border border-white/10 px-4 py-3 text-white text-center text-2xl tracking-[.5em] font-mono');
    code.inputMode = 'numeric'; code.autocomplete = 'one-time-code'; code.maxLength = 6; code.placeholder = '••••••';
    body.appendChild(code);
    var msg = el('p', 'text-sm text-amber-300 mt-2 hidden');
    var ok = btn(BTN + ' bg-gradient-to-r from-wine-700 to-wine-600 text-white', t('verify'), function () {
      var b = this; busyBtn(b, true);
      API.emailVerify(email, code.value).then(function () { closeSheet(); SB.haptic('MEDIUM'); })
        .catch(function (e) { msg.textContent = e.message; msg.classList.remove('hidden'); }).finally(function () { busyBtn(b, false); });
    });
    body.appendChild(ok); body.appendChild(msg);
    code.addEventListener('input', function () { if (code.value.replace(/\D/g, '').length === 6) { ok.click(); } });
    code.focus();
  }
  function accountView(body, u) {
    body.appendChild(el('p', 'text-white font-semibold', u.name || u.email || '—'));
    if (u.email && u.name && u.name !== u.email) { body.appendChild(el('p', 'text-sm text-slate-400', u.email)); }
    body.appendChild(el('p', 'text-xs text-slate-500 font-mono', (u.providers || []).join(' · ')));
    var quota = el('p', 'text-xs text-slate-400 font-mono mt-2', '');
    body.appendChild(quota);
    API.refresh().then(function (j) { if (j.quota) { quota.textContent = t('queries') + ': ' + j.quota.used + ' / ' + j.quota.limit; } }).catch(function () {});
    [['🍾', t('cellar'), openCellar], ['💬', t('history'), openHistory], ['✚', t('newChat'), function () { closeSheet(); newChat(); }]].forEach(function (m) {
      var a = el('button', 'sheet-link w-full text-left mt-2'); a.type = 'button';
      a.appendChild(el('span', 'text-xl', m[0])); a.appendChild(el('span', '', m[1]));
      a.addEventListener('click', m[2]);
      body.appendChild(a);
    });
    body.appendChild(btn(BTN + ' bg-white/5 text-white border border-white/10', t('signOut'), function () {
      API.logout().then(function () { closeSheet(); newChat(); });
    }));
    body.appendChild(btn('w-full mt-6 py-2 text-sm text-rose-400 underline', t('deleteAccount'), function () {
      if (!confirm(t('deleteConfirm'))) { return; }
      API.deleteAccount().then(function () { closeSheet(); newChat(); }).catch(function (e) { alert(e.message); });
    }));
  }

  // ------------------------------------------------------------------ Mi bodega
  function saveButton(container, wine, source) {
    var b = btn('mt-3 px-3 py-2 rounded-xl bg-amber-500/10 border border-amber-500/30 text-amber-200 text-xs font-semibold', '🍾 ' + t('saveCellar'), function () {
      if (!API.signedIn()) { openAccount(); return; }
      busyBtn(b, true);
      API.call('cellar.save', { wine: wine, source: source }).then(function () { b.textContent = t('saved'); SB.haptic('LIGHT'); })
        .catch(function (e) { busyBtn(b, false); alert(e.message); });
    });
    container.appendChild(b);
  }
  function wineTitle(w) { return [w.producer, w.wine_name].filter(Boolean).join(' · ') || '—'; }
  function openCellar() {
    if (!API.signedIn()) { openAccount(); return; }
    openSheet('SebastIAnus', t('cellar'), function (body) {
      body.appendChild(el('p', 'text-slate-400 text-sm', '…'));
      API.call('cellar.list').then(function (j) {
        body.textContent = '';
        if (!j.items.length) { body.appendChild(el('p', 'text-slate-400', t('emptyCellar'))); return; }
        j.items.forEach(function (it) {
          var w = it.wine || {};
          var row = el('button', 'sheet-link w-full text-left mt-2 flex-col items-start'); row.type = 'button';
          row.appendChild(el('span', 'font-semibold', wineTitle(w) + (w.vintage ? ' ' + w.vintage : '')));
          row.appendChild(el('span', 'text-xs text-slate-400', [w.appellation, w.price, it.rating != null ? '★ ' + it.rating : ''].filter(Boolean).join(' · ')));
          if (it.notes) { row.appendChild(el('span', 'text-xs text-slate-300 mt-1', it.notes.slice(0, 120))); }
          row.addEventListener('click', function () { editWine(it); });
          body.appendChild(row);
        });
      }).catch(function (e) { body.textContent = ''; body.appendChild(el('p', 'text-amber-300', e.message)); });
    });
  }
  function editWine(it) {
    var w = it.wine || {};
    openSheet(t('cellar'), wineTitle(w), function (body) {
      var info = [w.vintage, w.appellation, w.country, (w.grapes || []).join(', '), w.price].filter(Boolean).join(' · ');
      if (info) { body.appendChild(el('p', 'text-sm text-slate-400', info)); }
      if (w.reason) { body.appendChild(el('p', 'text-sm text-slate-300', w.reason)); }
      body.appendChild(el('label', 'block text-xs text-slate-400 font-mono mt-2', t('rating')));
      var rating = el('input', 'w-full mt-1 rounded-xl bg-white/5 border border-white/10 px-4 py-3 text-white');
      rating.type = 'number'; rating.setAttribute('aria-label', t('rating')); rating.min = 0; rating.max = 100; rating.value = it.rating != null ? it.rating : '';
      body.appendChild(rating);
      body.appendChild(el('label', 'block text-xs text-slate-400 font-mono mt-2', t('notes')));
      var notes = el('textarea', 'w-full mt-1 rounded-xl bg-white/5 border border-white/10 px-4 py-3 text-white');
      notes.rows = 4; notes.setAttribute('aria-label', t('notes')); notes.maxLength = 4000; notes.value = it.notes || '';
      body.appendChild(notes);
      body.appendChild(btn(BTN + ' bg-gradient-to-r from-wine-700 to-wine-600 text-white', t('save'), function () {
        API.call('cellar.save', { id: it.id, wine: w, notes: notes.value, rating: rating.value === '' ? null : Number(rating.value) })
          .then(openCellar).catch(function (e) { alert(e.message); });
      }));
      body.appendChild(btn('w-full mt-4 py-2 text-sm text-rose-400 underline', t('remove'), function () {
        API.call('cellar.delete', { id: it.id }).then(openCellar).catch(function (e) { alert(e.message); });
      }));
    });
  }

  // ------------------------------------------------------------------ conversaciones
  function newChat() {
    conversationId = null; history = [];
    $('messages').textContent = '';
    $('welcome').classList.remove('hidden');
  }
  function openHistory() {
    if (!API.signedIn()) { openAccount(); return; }
    openSheet('SebastIAnus', t('history'), function (body) {
      body.appendChild(btn('sheet-link w-full text-left', '✚ ' + t('newChat'), function () { closeSheet(); newChat(); }));
      API.call('conversations.list').then(function (j) {
        if (!j.items.length) { body.appendChild(el('p', 'text-slate-400 mt-3', t('emptyHistory'))); return; }
        j.items.forEach(function (c) {
          var row = el('div', 'flex items-center gap-2 mt-2');
          var open = btn('sheet-link flex-1 text-left flex-col items-start', '', function () { loadConversation(c.id); });
          open.appendChild(el('span', 'font-semibold', c.title));
          open.appendChild(el('span', 'text-xs text-slate-500 font-mono', String(c.updated_at).slice(0, 16)));
          row.appendChild(open);
          row.appendChild(btn('w-10 h-10 rounded-xl bg-white/5 text-slate-400', '🗑', function () {
            API.call('conversations.delete', { id: c.id }).then(function () { row.remove(); if (conversationId === c.id) { newChat(); } });
          }));
          body.appendChild(row);
        });
      }).catch(function (e) { body.appendChild(el('p', 'text-amber-300 mt-3', e.message)); });
    });
  }
  function loadConversation(id) {
    API.call('conversations.get', { id: id }).then(function (j) {
      closeSheet(); newChat(); hideWelcome();
      conversationId = id;
      return K.load().catch(function () {}).then(function () {
        j.messages.forEach(function (m) {
          if (m.role === 'user') { $('messages').appendChild(el('div', 'bubble-user', m.text)); return; }
          var b = el('div', 'bubble-bot'); b.appendChild(el('div', '', m.text));
          var docs = (m.sources || []).map(function (s) { var d = K.byKey(s.id); return d ? { doc: d } : null; }).filter(Boolean);
          sourceChips(b, docs);
          $('messages').appendChild(b);
        });
        scrollDown();
      });
    }).catch(function (e) { alert(e.message); });
  }
  // ------------------------------------------------------------------ más módulos
  function openMore() {
    openSheet('WINE³ai', t('more'), function (body) {
      [['#cellar', '🍾', t('cellar')], ['#history', '💬', t('history')], ['exam.html', '📝', t('exam')], ['iconic.html', '🏛️', t('iconic')], ['radar.html', '📡', t('radar')],
        ['sebastianus.html', '🧪', t('tools')], ['privacy.html', 'ⓘ', t('privacy')]].forEach(function (m) {
        var a = el('a', 'sheet-link');
        a.href = m[0];
        if (m[0] === '#cellar') { a.addEventListener('click', function (e) { e.preventDefault(); openCellar(); }); }
        if (m[0] === '#history') { a.addEventListener('click', function (e) { e.preventDefault(); openHistory(); }); }
        a.appendChild(el('span', 'text-xl', m[1]));
        a.appendChild(el('span', '', m[2]));
        body.appendChild(a);
      });
    });
  }

  // ------------------------------------------------------------------ arranque
  document.addEventListener('DOMContentLoaded', function () {
    applyLang();
    $('lang-btn').addEventListener('click', function () { lang = lang === 'es' ? 'en' : 'es'; SB.setLang(lang); applyLang(); });
    $('ask-form').addEventListener('submit', function (e) {
      e.preventDefault();
      var v = $('ask-input').value; $('ask-input').value = ''; $('ask-input').style.height = '';
      ask(v);
    });
    $('ask-input').addEventListener('keydown', function (e) {
      if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); $('ask-form').requestSubmit(); }
    });
    $('ask-input').addEventListener('input', function () { this.style.height = ''; this.style.height = Math.min(this.scrollHeight, 140) + 'px'; });
    $('scan-label').addEventListener('click', scanLabel);
    $('scan-menu').addEventListener('click', scanMenu);
    $('more-btn').addEventListener('click', openMore);
    $('account-btn').addEventListener('click', openAccount);
    $('persona-btn').addEventListener('click', openPersona);
    window.addEventListener('wine3ai:persona', applyPersona);
    applyPersona();
    window.addEventListener('sebastianus:auth', accountBadge);
    API.ready().then(function () { accountBadge(); if (API.signedIn()) { API.refresh().catch(function () {}); } });
    document.querySelectorAll('[data-close]').forEach(function (n) { n.addEventListener('click', closeSheet); });
    K.load().catch(function () { /* se reintenta al preguntar */ });
    if (SB.native && SB.plugins.SplashScreen) { SB.plugins.SplashScreen.hide().catch(function () {}); }
  });
})();
