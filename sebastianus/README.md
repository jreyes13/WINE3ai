# SebastIAnus — app móvil de WINE³ai (iOS y Android)

App nativa hecha con **Capacitor 9** que empaqueta la web de WINE³ai: mapa, uvas, WINEp3dIA, flashcards, examen, productores icónicos y radar. La portada es el sumiller **SebastIAnus**:

- **Chat con el saber de WINE³ai.** Al preguntar, la app busca en el propio móvil (BM25 sobre `knowledge/index.json`). El índice tiene 427 artículos, 827 fichas, 718 uvas, 120 productores, 894 denominaciones y 21 reglas de maridaje. Los mejores fragmentos se envían como contexto al modelo, que responde citando `[n]`. Sin conexión, la app muestra directamente esos fragmentos.
- **Leer etiqueta** con la cámara: productor, añada, D.O., uvas y avisos, enlazado con las fichas de WINE³ai.
- **Leer carta de vinos** con la cámara: de 1 a 3 recomendaciones de la propia carta para el plato que indiques.

- **Cuenta opcional** (email con código, Apple en iOS, Google): Mi bodega, historial de conversaciones, progreso de estudio sincronizado y más consultas al día.

Dos dominios:

| Dominio | Papel | Código |
|---|---|---|
| `wine3ai.jreyes13.net` | Núcleo de conocimiento: la web de WINE³ai y su proxy anónimo `api/sebastianus.php` | raíz del repo |
| `sebastianus.jreyes13.net` | La app: API de cuentas y de IA (`/api/`), y la versión web de la app | `sebastianus/server/` y `sebastianus/www/` |

Gemini sólo se usa desde el servidor. La clave nunca viaja a la app.

## Estructura

| Ruta | Qué es |
|---|---|
| `src/` | Lo propio de la app: portada (`index.html`), `js/sebastianus.js`, `js/knowledge.js`, `js/api.js` (cliente de la API de cuentas), `js/app-shell.js` (capa común de todas las páginas) y `privacy.html` |
| `server/` | API de SebastIAnus en PHP 8.1+ y MySQL/MariaDB: `api/index.php` (router `?a=acción`), `api/lib/`, `schema.sql` y `config.example.php` |
| `build.mjs` | Empaquetador: copia la web de la raíz del repo a `www/`, sustituye los CDN por copias locales (Tailwind compilado, fuentes, MapLibre y Leaflet) y genera el índice de conocimiento |
| `www/` | Resultado del empaquetado (no se versiona; **no edites aquí**) |
| `ios/SebastIAnus/`, `SebastIAnus/` | Proyectos nativos (Xcode y Android Studio) |
| `assets/` | Logos de origen para los iconos y la pantalla de arranque (`npx @capacitor/assets generate`) |

La raíz del repo sigue siendo la fuente de verdad: si cambias la web o los datos, vuelve a ejecutar `npm run build`.

## Nombres nativos

El proyecto nativo se llama **SebastIAnus** en las dos plataformas:
- iOS: `ios/SebastIAnus/SebastIAnus.xcodeproj`, con el target y esquema `SebastIAnus`;
- Android: el proyecto de Gradle `SebastIAnus/` (abre esa carpeta en Android Studio) con el módulo estándar `:app`; Capacitor lo encuentra por `android.path` en `capacitor.config.json`.

En iOS Capacitor espera `App`, así que `tools/patch-capacitor.mjs` (que se ejecuta solo con `npm install`) adapta `@capacitor/cli`.
Si `npx cap sync` crea una carpeta `ios/App`, el parche no se ha aplicado: ejecuta `node tools/patch-capacitor.mjs`.

## Comandos

```bash
cd sebastianus
npm install                 # una vez
npm run build               # empaqueta la web en www/
npx cap sync                # copia www/ y los plugins a iOS y Android
npm run ios                 # build + sync + abre Xcode
npm run android             # build + sync + abre Android Studio
```

Probar en el navegador con el servidor local (LM Studio o Gemini mediante `scripts/llm.py`):

```bash
npm run build
python3 ../scripts/sebastianus_dev_server.py --root sebastianus/www      # → http://127.0.0.1:8732/
```

Probar las cuentas en local (PHP de Homebrew, MariaDB y un `config.php` de pruebas fuera del repo).
Con `SEBASTIANUS_DEV=1` el código de login aparece en el log de PHP en vez de enviarse por correo, y la API acepta orígenes `localhost`:

```bash
mysql sebastianus_test < server/schema.sql
SEBASTIANUS_CONFIG=/ruta/a/config-de-pruebas.php SEBASTIANUS_DEV=1 php -S 127.0.0.1:8740 -t server
SEBASTIANUS_API=http://127.0.0.1:8740/api/ npm run build
python3 -m http.server 8741 -d www        # → http://127.0.0.1:8741/
```

Variables de `npm run build` (se escriben en `www/js/config.js`; todas son públicas, ninguna es secreta):

| Variable | Por defecto |
|---|---|
| `SEBASTIANUS_API` | `https://sebastianus.jreyes13.net/api/` |
| `WINE3AI_PROXY` | `https://wine3ai.jreyes13.net/api/sebastianus.php` |
| `SEBASTIANUS_GOOGLE_WEB_CLIENT_ID` | el cliente Web de producción (`361163525456-c03e8q4j…`); cadena vacía: sin botón de Google |
| `SEBASTIANUS_GOOGLE_IOS_CLIENT_ID` | el cliente iOS de producción (`361163525456-cn4cqdd3…`); el build añade su URL scheme a `ios/SebastIAnus/SebastIAnus/Info.plist` |

Android por línea de comandos (el plugin de cámara exige JDK 21: `brew install openjdk@21`):

```bash
cd SebastIAnus
JAVA_HOME=/opt/homebrew/opt/openjdk@21/libexec/openjdk.jdk/Contents/Home ./gradlew assembleDebug \
  -Porg.gradle.java.installations.paths=/opt/homebrew/opt/openjdk@21/libexec/openjdk.jdk/Contents/Home
```

## Login con Apple y Google

- **Apple (sólo iOS).** El proyecto ya lleva el entitlement `com.apple.developer.applesignin` (`ios/SebastIAnus/SebastIAnus/App.entitlements`). En developer.apple.com activa «Sign in with Apple» en el App ID `net.jreyes13.sebastianus`. El servidor acepta tokens cuya audiencia sea ese bundle ID. En Android no se ofrece: el plugin necesitaría un servidor de retorno y Google Play no lo exige.
- **Google.** En Google Cloud Console crea tres clientes OAuth: *Web* (su ID es `SEBASTIANUS_GOOGLE_WEB_CLIENT_ID` y va en `google_web_client_id` y `google_audiences` del servidor), *iOS* con el bundle ID (`SEBASTIANUS_GOOGLE_IOS_CLIENT_ID`; añádelo también a `google_audiences`) y *Android* con el paquete `net.jreyes13.sebastianus` y la huella SHA-1 de cada clave de firma (la de depuración y la de «Play App Signing»). Después: `npm run build && npx cap sync`. Ya están creados (ver `ESTADO.md`); sus ficheros descargados van en `SebastIAnus/google/`, que no se versiona. El APK sale en `SebastIAnus/app/build/outputs/apk/debug/app-debug.apk`.
- Si Gradle falla con «Failed to exec spawn helper» tras actualizar Android Studio, para los daemons: `./gradlew --stop`.
- Los proveedores que no usamos (Facebook y Twitter) están desactivados en `capacitor.config.json` para no incluir sus SDK.

## Antes de publicar en las tiendas

1. **Desplegar los dos dominios** (ver `server/DEPLOY.md`): la web y el proxy en `wine3ai.jreyes13.net`; la API y `www/` en `sebastianus.jreyes13.net`, con la configuración en `/var/www/vhosts/jreyes13.net/private/sebastianus.config.php`, fuera del webroot.
2. Revisar `src/privacy.html`: poner un correo de contacto real y publicarla también en una URL pública (`https://sebastianus.jreyes13.net/privacy.html`), que piden ambas tiendas.
3. Cuentas: Apple Developer Program (99 $/año) y Google Play Console (25 $, pago único). Equipo de firma en Xcode y keystore de Android.
4. Capturas de pantalla, descripción ES/EN y clasificación por edad: hay contenido sobre alcohol, así que corresponde 17+ en Apple y PEGI 18 o «Mature» en Google.
5. Apple exige que se pueda borrar la cuenta desde la app (5.1.1(v)): ya está en Cuenta → «Eliminar mi cuenta».
6. Mapa de fondo: las teselas de OpenStreetMap tienen una política de uso que no admite apps con mucho tráfico. Conviene usar sólo CARTO o Esri, o un proveedor con clave.
