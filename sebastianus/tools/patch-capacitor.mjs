/* SebastIAnus — adapta @capacitor/cli a los nombres nativos del proyecto.
 *
 * Capacitor 9 tiene fijas en el código las rutas ios/App/App, App.xcodeproj y android/app, sin opción de
 * configuración. Aquí el proyecto nativo se llama SebastIAnus en las dos plataformas:
 *   ios/SebastIAnus/SebastIAnus.xcodeproj   ios/SebastIAnus/SebastIAnus/   android/SebastIAnus/ (módulo :SebastIAnus)
 * Este script (postinstall de npm) cambia esas constantes en node_modules/@capacitor/cli para que
 * `npx cap sync|run|open|build` funcionen. Es idempotente y falla si una versión nueva de Capacitor cambia el código,
 * para no dejar un sync a medias que vuelva a crear App/ o app/.
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const NAME = 'SebastIAnus';
const CLI = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'node_modules', '@capacitor', 'cli', 'dist');

const PATCHES = [
  ['config.js', "const appDir = 'app';", `const appDir = '${NAME}';`],
  ['config.js', "const nativeProjectDir = 'App';", `const nativeProjectDir = '${NAME}';`],
  ['config.js', 'const nativeTargetDir = `${nativeProjectDir}/App`;', `const nativeTargetDir = \`\${nativeProjectDir}/${NAME}\`;`],
  ['config.js', 'const nativeXcodeProjDir = `${nativeProjectDir}/App.xcodeproj`;', `const nativeXcodeProjDir = \`\${nativeProjectDir}/${NAME}.xcodeproj\`;`],
  ['ios/build.js', "buildOptions.scheme) !== null && _a !== void 0 ? _a : 'App';", 'buildOptions.scheme) !== null && _a !== void 0 ? _a : config.ios.scheme;'],
  ['android/build.js', '`:app:bundle${flavor}Release`', `\`:${NAME}:bundle\${flavor}Release\``],
];

if (!fs.existsSync(CLI)) { console.log('patch-capacitor: @capacitor/cli no está instalado; nada que hacer.'); process.exit(0); }
let changed = 0;
for (const [file, from, to] of PATCHES) {
  const f = path.join(CLI, file);
  const src = fs.readFileSync(f, 'utf8');
  if (src.includes(to)) { continue; }
  if (!src.includes(from)) {
    console.error(`patch-capacitor: no encuentro «${from}» en ${file}. ¿Ha cambiado @capacitor/cli? Revisa este script.`);
    process.exit(1);
  }
  fs.writeFileSync(f, src.replace(from, to));
  changed++;
}
console.log(`patch-capacitor: rutas nativas → ${NAME} (${changed ? changed + ' cambios' : 'ya aplicado'}).`);
