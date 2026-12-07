# ESTADO.md — Dónde está el proyecto (para personas y agentes)

> Última revisión: **7 de diciembre de 2026**. Quien cambie algo de lo que aquí se cuenta, actualiza este fichero
> en el mismo cambio. Las reglas de trabajo están en [AGENTS.md](AGENTS.md); el despliegue, en
> [sebastianus/server/DEPLOY.md](sebastianus/server/DEPLOY.md); la app, en [sebastianus/README.md](sebastianus/README.md).
> Este fichero no se publica en la web (el despliegue usa una lista blanca de ficheros).

## 1. Resumen

| Pieza | Estado |
|---|---|
| Router LLM (`scripts/llm.py`: LM Studio + Gemini), verificación con fuentes, mapa ligero | ✅ Commit `6c6ff49` en la rama `mejoras/llm-gemini-lmstudio` (sin merge ni push) |
| App SebastIAnus (`sebastianus/`, Capacitor 9, iOS + Android + web) | ✅ Compila en iOS y Android · commit `cad69da` |
| `wine3ai.jreyes13.net` (web + proxy anónimo `api/sebastianus.php`) | ✅ Desplegado y respondiendo con Gemini |
| `sebastianus.jreyes13.net` (app web + API de cuentas + MySQL) | ✅ Desplegado; preguntas a la IA funcionando |
| Login por email | ⚠️ Funciona, pero los correos pueden ir a spam (ver §5) |
| Login con Google | ⚠️ Configurado (clientes Web, iOS y Android); el selector de cuentas de Google abre en iOS y Android, falta completar un login real |
| Login con Apple | ⚠️ Código listo (sólo iOS); falta activarlo en el App ID y firmar |
| Publicación en App Store / Google Play | ❌ Pendiente |

Todo está commiteado en la rama `mejoras/llm-gemini-lmstudio` (`6c6ff49` y `cad69da`), **sin merge a `main` ni push**.
**No hagas merge ni push sin que lo pida el usuario.**

## 2. Arquitectura en producción

- VPS de IONOS con Plesk Obsidian, Ubuntu 22.04, IP `212.227.90.9`. DNS en IONOS (no en Plesk).
- SSH: `ssh -i ~/.ssh/id_ionos_vps root@jreyes13.net`. Los ficheros web pertenecen a `jreyes169:psaserv`.
- Secretos en `/var/www/vhosts/jreyes13.net/private/` (fuera de cualquier webroot, permisos 640):
  - `wine3ai_gemini.key`: clave de Gemini del proxy anónimo, en una sola línea.
  - `sebastianus.config.php`: base de datos, `gemini_api_key`, `gemini_model`, `secret`, `mail_from` e IDs de Google.

| Dominio | Webroot | PHP | Qué hay |
|---|---|---|---|
| `wine3ai.jreyes13.net` | `/var/www/vhosts/jreyes13.net/wine3ai/` | 8.3 FPM | La web de la raíz del repo y `api/sebastianus.php`, sin cuentas |
| `sebastianus.jreyes13.net` | `/var/www/vhosts/jreyes13.net/sebastianus/` | 8.3 FPM | `sebastianus/www/` en la raíz y `sebastianus/server/api/` en `api/` |

- Base de datos MariaDB `sebastianus`, con usuario `sebastianus` y 8 tablas (`sebastianus/server/schema.sql`).
- Certificado Let's Encrypt de `sebastianus` válido hasta el 7 de marzo de 2027, con redirección a HTTPS.
- Logs de errores: `/var/www/vhosts/system/<dominio>/logs/error_log`. Busca `[sebastianus-proxy]` o `[sebastianus]`.
- El WAF (ModSecurity/COMODO) responde 403 a un POST sin cuerpo. La app siempre envía cuerpo; para probar con curl, usa `-d '{}'`.
- nginx corta las peticiones a los **60 s**.
- **Nombres**: el producto se llama **SebastIAnus** en todas partes: la página `sebastianus.html`, el endpoint
  `api/sebastianus.php` y el servidor local `scripts/sebastianus_dev_server.py`. Los nombres antiguos siguen funcionando
  por compatibilidad:
  - `/sebastian.html` redirige con un 301 (`.htaccess` de la raíz);
  - `api/sebastian.php` se reescribe internamente a `api/sebastianus.php`, para que los POST sigan llegando (`api/.htaccess`).

  No crees ficheros nuevos con el nombre antiguo.
- **Estructura de la app (renombrada por el usuario el 7 de diciembre de 2026; no vuelvas a los nombres antiguos ni crees enlaces)**:
  - `sebastianus/` (antes `mobile/`);
  - iOS: `sebastianus/ios/SebastIAnus/SebastIAnus.xcodeproj`, con el target y esquema `SebastIAnus` y las fuentes en `ios/SebastIAnus/SebastIAnus/`;
  - Android: el proyecto de Gradle `sebastianus/SebastIAnus/` (`rootProject.name = 'SebastIAnus'`) con el módulo estándar `:app`
    (APK `sebastianus/SebastIAnus/app/build/outputs/apk/debug/app-debug.apk`). Capacitor lo encuentra por `android.path` en `capacitor.config.json`.

  Capacitor 9 tiene fijas en su código las rutas `ios/App/App` y `App.xcodeproj`. Para que `npx cap …` respete
  los nombres de iOS, `sebastianus/tools/patch-capacitor.mjs` las cambia en `node_modules/@capacitor/cli` (lo ejecuta el `postinstall`
  de npm). Si al actualizar Capacitor el script falla, adáptalo; nunca renombres las carpetas.
- **Identidad (decisión del usuario, 7 de diciembre de 2026)**: **SebastIAnus** es el nombre principal y la voz neutra.
  **SebastIAn** es la variante masculina y **SebastIAne**, la femenina: la «Tríada Canónica» de ROADMAP.md, Fase 5.
  Cambian el tono y el trato, pero no los datos.
- **Voces (implementado)**:
  - `libs/persona.js` guarda la voz en `localStorage['wine3ai_persona']` y la lee de `?voz=`.
  - La web `sebastianus.html` tiene un selector bajo el título.
  - En la app se elige con el botón del avatar, en la cabecera.
  - Con cuenta, la voz se guarda en `users.persona` mediante `account.update`.
  - `/sebastian.html` y `/sebastiane.html` redirigen (302) a `sebastianus.html?voz=…`.
  - Los tres servidores aceptan `persona` (`sebastianus`, `sebastian` o `sebastiane`) y la devuelven en la respuesta.
    Si llega un valor no válido, usan la neutra.
  - Los textos de presentación de cada voz son idénticos en `api/sebastianus.php`, `sebastianus/server/api/lib/gemini.php` y
    `scripts/sebastianus_dev_server.py` (`PERSONAS`). Si cambias uno, cambia los tres.

## 3. IA en producción (Gemini)

- Ambos servidores prueban los modelos en orden y pasan al siguiente si reciben 429, 5xx o 404, o si no hay respuesta a tiempo:
  `gemini-3.5-flash` → `gemini-flash-latest` → `gemini-3.5-flash-lite` → `gemini-flash-lite-latest`.
  Cada intento espera como mucho 30 s, y el conjunto no pasa de 50 s. El código está en `api/sebastianus.php` (`MODELS`) y en
  `sebastianus/server/api/lib/gemini.php` (`GEMINI_FALLBACKS`). `gemini_model` de la configuración va primero.
- Comprobado el 7 de diciembre de 2026:

  | Modelos | Resultado con la clave actual |
  |---|---|
  | `gemini-3.5-flash` (sirve `gemini-3.6-flash`), `gemini-3.5-flash-lite`, `gemini-flash-lite-latest` | Responden (200) |
  | `gemini-flash-latest`, `gemini-3.7-flash`, `gemini-3.8-flash` | Saturados (503) |
  | `gemini-2.5-*` | Retirados (404) |
  | `gemini-omni-*` | Sin cuota (429) |
- **La clave está en el nivel gratuito de Google AI Studio.** Los límites son por proyecto y modelo, y algunos usuarios
  reportan unas 20 peticiones al día en los *flash*. Los cupos diarios se reinician a las 9:00 (hora de España).
  Las cifras reales están en AI Studio → Usage / Rate limits.
  En el nivel gratuito, Google puede usar las peticiones para mejorar sus productos. **Antes de abrir la app al público,
  hay que activar la facturación** (nivel 1) y una alerta de presupuesto, y revisar `privacy.html`.
- Cupos propios: proxy anónimo con 30 consultas por hora por IP y 800 al día en total; sebastianus con 10 al día sin cuenta y 150 con cuenta.
- Claude (API de Anthropic) es una alternativa posible como proveedor de reserva. Se paga por uso, aparte de la suscripción, y no está implementado.

## 4. Cómo probar ahora desde el móvil

1. **App web**: abre `https://sebastianus.jreyes13.net/` en Safari o Chrome. Para instalarla, usa «Añadir a pantalla de inicio».
   - Sin cuenta: preguntas (10 al día), foto de una etiqueta y foto de una carta.
   - Con cuenta (por email): revisa también la carpeta de spam. Después prueba Mi bodega, Historial, el progreso de estudio
     y, al final, Cuenta → Borrar cuenta.
2. **Web de conocimiento**: abre `https://wine3ai.jreyes13.net/sebastianus.html`, y también las flashcards y el examen.
3. **App nativa de Android**: `sebastianus/SebastIAnus/app/build/outputs/apk/debug/app-debug.apk` apunta a producción.
   Instálala por USB (`adb install -r …`) o copiando el APK al teléfono.
4. **App nativa en el iPhone**: abre `sebastianus/ios/SebastIAnus/SebastIAnus.xcodeproj` en Xcode (target y esquema **SebastIAnus**), elige tu equipo en Signing y ejecútala en el teléfono. En Android Studio abre la carpeta `sebastianus/SebastIAnus` (proyecto **SebastIAnus**, módulo `app`).
   El botón de Apple necesita la cuenta de pago de Apple Developer y la capacidad «Sign in with Apple» activada en el App ID.

Si algo falla, mira el `error_log` del dominio (§2).

## 5. Pendiente

### Lo tiene que hacer el usuario, porque requiere claves o consolas

- [ ] **Correo (DNS de IONOS)**. Ahora los códigos salen del VPS, pero:
  - El SPF (`v=spf1 include:_spf-eu.ionos.com ~all`) no incluye el VPS. Hay que añadir `ip4:212.227.90.9`.
  - Plesk firma con DKIM, pero el registro `default._domainkey.jreyes13.net` **no está publicado** en el DNS de IONOS. Saca el valor en el servidor:
    `openssl rsa -in /etc/domainkeys/jreyes13.net/default -pubout | grep -v '^-' | tr -d '\n'`
    y crea en IONOS un TXT con nombre `default._domainkey` y valor `v=DKIM1; k=rsa; p=<ese valor>`.
  - El DNS inverso de `212.227.90.9` apunta a `vinoduero.eu`. Valora cambiarlo (en el panel de IONOS) o configurar el envío por un relay SMTP.
  - Opcional: un registro DMARC (`_dmarc`, `v=DMARC1; p=none; rua=mailto:…`).
- [x] **Google OAuth**: clientes Web (`…c03e8q4j…`), iOS (`…cn4cqdd3…`) y Android (`…adjsu4eh…`) creados en el proyecto `361163525456`.
  Los tres están en `google_audiences` del servidor; los IDs Web e iOS son los valores por defecto de `sebastianus/build.mjs`
  (públicos; se pueden sobrescribir con `SEBASTIANUS_GOOGLE_WEB_CLIENT_ID` y `SEBASTIANUS_GOOGLE_IOS_CLIENT_ID`).
  Los JSON descargados están en `sebastianus/SebastIAnus/google/`, que **no se versiona** (el del cliente Web lleva `client_secret`).
  - [ ] Hacer un login real con una cuenta de Google en iOS y Android y comprobar que el servidor acepta el token.
  - [ ] El cliente Android debe tener el paquete `net.jreyes13.sebastianus` y la SHA-1 de depuración
    `A7:EE:DB:86:DE:1E:FF:9B:94:A8:0C:63:0F:CA:6A:15:5E:5C:48:3E`; al publicar, añade la de «Play App Signing».
  - La versión web (`sebastianus.jreyes13.net`) no muestra el botón de Google: el plugin sólo funciona en nativo.
- [ ] **Apple**: activar «Sign in with Apple» en el App ID `net.jreyes13.sebastianus`, configurar el equipo de firma, y preparar las fichas e iconos para las tiendas.
- [ ] **Facturación de Gemini** antes del lanzamiento (§3).
- [ ] **Correo de contacto** en `sebastianus/src/privacy.html`, y si se quiere, el país del servidor (no está verificado que sea la UE).
- [ ] Actualizaciones de seguridad del VPS (`apt list --upgradable`).

### Lo puede hacer un agente (Claude Code o Gemini CLI)

- [ ] **Bug**: `charge_ai` (`sebastianus/server/api/lib/bootstrap.php`), llamado desde `ai_label`/`ai_menu`/`ai_ask` en `gemini.php`, descuenta el cupo **antes** de llamar a Gemini. Si la llamada
  falla, la consulta se cuenta igualmente. Hay que devolver el cupo cuando falla, o cobrar sólo tras una respuesta correcta.
  Revisa también los contadores del proxy anónimo.
- [ ] Opcional: un proveedor de reserva con Claude (clave en `private/`; nunca en el repo ni en el navegador).
- [ ] Merge de la rama a `main` y push, **sólo cuando el usuario lo pida**.
- [ ] Tras cada cambio en `api/`: mantener el contrato idéntico en `scripts/sebastianus_dev_server.py` y `sebastianus/server/api/lib/gemini.php` (AGENTS.md, regla 10).

## 6. Notas prácticas para agentes

- **Las claves no se pegan en el chat** de ningún agente. El usuario las escribe directamente en el servidor con `nano`.
  Para comprobarlas sin verlas, muestra sólo la longitud, el prefijo o el número de `CAMBIAR` restantes.
- En el chat de Claude Code, los comandos con `!` se ejecutan **en el Mac**. Para trabajar en el servidor hay que escribir
  dentro de una terminal en la que ya esté abierta la sesión SSH.
- Despliegue:
  - wine3ai: panel de control → «Sincronización completa», o, para un solo fichero, `rsync` + `chown jreyes169:psaserv` + `chmod 644`.
  - sebastianus: `sebastianus/server/deploy.sh` (opciones `--dry-run` y `--no-build`).
  - Antes de cualquiera de los dos: `python3 scripts/validate_syntax.py`.
- Comprobación rápida de la IA en producción:
  ```bash
  curl -s -X POST https://wine3ai.jreyes13.net/api/sebastianus.php -H 'Content-Type: application/json' -d '{"mode":"ask","message":"¿Qué es el velo de flor?"}'
  curl -s -X POST 'https://sebastianus.jreyes13.net/api/?a=ask' -H 'Content-Type: application/json' -d '{"message":"¿Qué es el velo de flor?","lang":"es"}'
  ```
  Cada prueba en sebastianus consume cupo anónimo, 10 al día por IP.
