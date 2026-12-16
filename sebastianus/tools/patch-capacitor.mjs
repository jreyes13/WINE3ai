/* SebastIAnus — adapta @capacitor/cli a los nombres nativos del proyecto.
 *
 * Capacitor 9 tiene fijas en el código las rutas de iOS ios/App/App y App.xcodeproj, sin opción de configuración.
 * Aquí el proyecto de iOS se llama SebastIAnus:  ios/SebastIAnus/SebastIAnus.xcodeproj  y  ios/SebastIAnus/SebastIAnus/.
 * (Android no necesita parche: su carpeta, SebastIAnus/, se fija con android.path en capacitor.config.json y el
 *  módulo es el estándar, app.)
 * Este script (postinstall de npm) ajusta esas constantes en node_modules/@capacitor/cli para que
 * `npx cap sync|run|open|build` funcionen. Es idempotente, deja como estándar lo que no se cambia y falla si una
 * versión nueva de Capacitor cambia el código, para no dejar un sync a medias que vuelva a crear App/.
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const IOS = 'SebastIAnus';      // carpeta, target y .xcodeproj de iOS
const ANDROID_MODULE = 'app';   // módulo Gradle de Android (estándar)
const CLI = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'node_modules', '@capacitor', 'cli', 'dist');

// [fichero, expresión que localiza la línea (sea cual sea el valor actual), línea deseada]
const PATCHES = [
  ['config.js', /const appDir = '[^']*';/, `const appDir = '${ANDROID_MODULE}';`],
  ['config.js', /const nativeProjectDir = '[^']*';/, `const nativeProjectDir = '${IOS}';`],
  ['config.js', /const nativeTargetDir = `\$\{nativeProjectDir\}\/[^`]*`;/, `const nativeTargetDir = \`\${nativeProjectDir}/${IOS}\`;`],
  ['config.js', /const nativeXcodeProjDir = `\$\{nativeProjectDir\}\/[^`]*\.xcodeproj`;/, `const nativeXcodeProjDir = \`\${nativeProjectDir}/${IOS}.xcodeproj\`;`],
  ['ios/build.js', /buildOptions\.scheme\) !== null && _a !== void 0 \? _a : [^;]+;/, 'buildOptions.scheme) !== null && _a !== void 0 ? _a : config.ios.scheme;'],
  ['android/build.js', /`:[A-Za-z0-9_]+:bundle\$\{flavor\}Release`/, `\`:${ANDROID_MODULE}:bundle\${flavor}Release\``],
];

if (!fs.existsSync(CLI)) { console.log('patch-capacitor: @capacitor/cli no está instalado; nada que hacer.'); process.exit(0); }
let changed = 0;
for (const [file, re, to] of PATCHES) {
  const f = path.join(CLI, file);
  const src = fs.readFileSync(f, 'utf8');
  const m = src.match(re);
  if (!m) {
    console.error(`patch-capacitor: no encuentro ${re} en ${file}. ¿Ha cambiado @capacitor/cli? Revisa este script.`);
    process.exit(1);
  }
  if (m[0] !== to) { fs.writeFileSync(f, src.replace(re, to)); changed++; }
}
console.log(`patch-capacitor: iOS → ${IOS}, módulo Android → ${ANDROID_MODULE} (${changed ? changed + ' cambios' : 'ya aplicado'}).`);
