#!/bin/bash
# SebastIAnus — despliega la versión web de la app (sebastianus/www) y la API (sebastianus/server/api)
# en sebastianus.jreyes13.net. Usa las mismas variables que el panel de control de WINE³ai.
#
#   sebastianus/server/deploy.sh --dry-run     # enseña qué se copiaría, sin tocar nada
#   sebastianus/server/deploy.sh               # build + copia + permisos
#   sebastianus/server/deploy.sh --no-build    # copia el www/ que ya existe
#
# Nunca copia config.php, schema.sql ni este script: la configuración vive en
# /var/www/vhosts/jreyes13.net/private/sebastianus.config.php, fuera del webroot.
set -euo pipefail

USER_="${WINE3AI_DEPLOY_USER:-root}"
HOST="${WINE3AI_DEPLOY_HOST:-jreyes13.net}"
KEY="${WINE3AI_DEPLOY_KEY:-$HOME/.ssh/id_ionos_vps}"
OWNER="${WINE3AI_DEPLOY_OWNER:-jreyes169:psaserv}"
DEST="${SEBASTIANUS_DEPLOY_PATH:-/var/www/vhosts/jreyes13.net/sebastianus/}"
DEST="${DEST%/}/"

MOBILE="$(cd "$(dirname "$0")/.." && pwd)"
DRY=""; BUILD=1
for a in "$@"; do
  case "$a" in
    --dry-run) DRY="--dry-run" ;;
    --no-build) BUILD=0 ;;
    *) echo "Opción desconocida: $a" >&2; exit 2 ;;
  esac
done

SSH="ssh -i $KEY -o StrictHostKeyChecking=accept-new -o BatchMode=yes"
REMOTE="$USER_@$HOST"

# 1. Comprobaciones previas
for f in "$MOBILE"/server/api/index.php "$MOBILE"/server/api/lib/*.php; do
  php -l "$f" >/dev/null || { echo "Error de sintaxis en $f" >&2; exit 1; }
done
$SSH "$REMOTE" "test -d '$DEST'" || { echo "No existe $DEST en $HOST: crea antes el subdominio en Plesk." >&2; exit 1; }
$SSH "$REMOTE" "test -r /var/www/vhosts/jreyes13.net/private/sebastianus.config.php" \
  || echo "AVISO: falta /var/www/vhosts/jreyes13.net/private/sebastianus.config.php (la API responderá 500)." >&2

# 2. Build de la app con la API de producción
if [ "$BUILD" = 1 ]; then
  (cd "$MOBILE" && env -u SEBASTIANUS_API node build.mjs)
fi
grep -q 'sebastianus.jreyes13.net/api/' "$MOBILE/www/js/config.js" \
  || { echo "www/js/config.js no apunta a la API de producción: ejecuta sin --no-build." >&2; exit 1; }

# 3. Copia: la web de la app en la raíz y la API en api/
rsync -avz $DRY -e "$SSH" --exclude '.DS_Store' --exclude 'api/' "$MOBILE/www/" "$REMOTE:$DEST"
rsync -avz $DRY -e "$SSH" --delete --exclude '.DS_Store' "$MOBILE/server/api/" "$REMOTE:${DEST}api/"

# 4. Permisos (como el panel de control)
if [ -z "$DRY" ]; then
  CMD="find '$DEST' -type f -exec chmod 644 {} + && find '$DEST' -type d -exec chmod 755 {} +"
  [ "$USER_" = "root" ] && [ -n "$OWNER" ] && CMD="$CMD && chown -R $OWNER '$DEST'"
  $SSH "$REMOTE" "$CMD"
  echo "✓ Desplegado en https://sebastianus.jreyes13.net/ ($DEST)"
  echo "  Comprueba: curl -s -X POST 'https://sebastianus.jreyes13.net/api/?a=config'"
fi
