# Despliegue de WINE³ai y SebastIAnus en el VPS de IONOS (Plesk)

| Dominio | Qué se publica | Dónde (en el VPS) | Cómo |
|---|---|---|---|
| `wine3ai.jreyes13.net` | La web de WINE³ai y el proxy anónimo `api/sebastianus.php` | `/var/www/vhosts/jreyes13.net/wine3ai/` | Panel de control → «Sincronización completa» (rsync) |
| `sebastianus.jreyes13.net` | La versión web de la app (`sebastianus/www/`) y la API de cuentas (`sebastianus/server/api/` → `api/`) | `/var/www/vhosts/jreyes13.net/sebastianus/` | `sebastianus/server/deploy.sh` |

Los secretos van en `/var/www/vhosts/jreyes13.net/private/`, fuera de cualquier webroot, y nunca en el repo.

## 1. wine3ai.jreyes13.net (núcleo de conocimiento)

1. Clave de Gemini del proxy anónimo, en el servidor:
   ```bash
   install -m 600 -o jreyes169 -g psaserv /dev/null /var/www/vhosts/jreyes13.net/private/wine3ai_gemini.key
   nano /var/www/vhosts/jreyes13.net/private/wine3ai_gemini.key      # pega la clave, una línea
   ```
2. Desde el Mac: `python3 scripts/validate_syntax.py` y después «Sincronización completa» en el panel (`./scripts/start_panel.sh`).
3. Comprobar: `curl -s -X POST https://wine3ai.jreyes13.net/api/sebastianus.php -H 'Content-Type: application/json' -d '{"mode":"ask","message":"¿Qué es el velo de flor?"}'`

## 2. sebastianus.jreyes13.net (la app)

### 2.1 En Plesk (una vez)

1. **Websites & Domains → Add Subdomain** `sebastianus`, con raíz de documentos `sebastianus` (queda en `/var/www/vhosts/jreyes13.net/sebastianus`; si eliges otra, exporta `SEBASTIANUS_DEPLOY_PATH`).
2. **SSL/TLS → Let's Encrypt** para `sebastianus.jreyes13.net`, y activa la redirección permanente a HTTPS.
3. **PHP Settings**: PHP 8.3 (mínimo 8.1) con FPM. Las extensiones necesarias (curl, mbstring, pdo_mysql, openssl) ya vienen.
4. **Databases → Add Database** `sebastianus`, con usuario `sebastianus` y una contraseña generada por Plesk. Después, en phpMyAdmin (o por SSH), importa `sebastianus/server/schema.sql`.
5. **Mail**: los códigos salen del VPS con `mail()`. Como el DNS está en IONOS y no en Plesk, hay que hacer dos cosas en IONOS:
   - Añadir `ip4:212.227.90.9` al SPF.
   - Publicar el DKIM de Plesk: un TXT `default._domainkey` con `v=DKIM1; k=rsa; p=…`. El valor sale de
     `openssl rsa -in /etc/domainkeys/jreyes13.net/default -pubout`.

   Detalles y estado en `ESTADO.md` §5.

### 2.2 Configuración privada (en el servidor)

Desde el Mac, sube la plantilla:

```bash
scp -i ~/.ssh/id_ionos_vps sebastianus/server/config.example.php root@jreyes13.net:/var/www/vhosts/jreyes13.net/private/sebastianus.config.php
```

Y en el servidor:

```bash
chown jreyes169:psaserv /var/www/vhosts/jreyes13.net/private/sebastianus.config.php
chmod 640 /var/www/vhosts/jreyes13.net/private/sebastianus.config.php
nano /var/www/vhosts/jreyes13.net/private/sebastianus.config.php
```

Rellena: la contraseña de la base de datos, la clave de Gemini, `secret` (`php -r 'echo bin2hex(random_bytes(32)), "\n";'`) y los IDs de Google cuando los tengas (ver `sebastianus/README.md`, «Login con Apple y Google»).
**No** definas `SEBASTIANUS_DEV` en producción.

### 2.3 Publicar (desde el Mac)

```bash
sebastianus/server/deploy.sh --dry-run      # revisa la lista
sebastianus/server/deploy.sh                # build con la API de producción + rsync + permisos
```

Con Google ya configurado, exporta antes `SEBASTIANUS_GOOGLE_WEB_CLIENT_ID` y `SEBASTIANUS_GOOGLE_IOS_CLIENT_ID` para que el build los incluya.

### 2.4 Modelos de Gemini

`gemini_model` (ahora `gemini-3.5-flash`) se prueba primero, y después los de reserva de `api/lib/gemini.php`
(`GEMINI_FALLBACKS`, que se pueden sustituir con `gemini_fallbacks` en la configuración). Si una clave del nivel gratuito
se queda sin cupo, las preguntas fallan hasta las 9:00 (hora de España). Ver `ESTADO.md` §3.

### 2.5 Comprobar

```bash
curl -s -X POST 'https://sebastianus.jreyes13.net/api/?a=config'           # {"ok":true,...}
curl -s -o /dev/null -w '%{http_code}\n' https://sebastianus.jreyes13.net/api/lib/auth.php   # 404
curl -s -o /dev/null -w '%{http_code}\n' https://sebastianus.jreyes13.net/privacy.html       # 200
```

Después abre `https://sebastianus.jreyes13.net/` en el móvil, entra con tu email y prueba una pregunta.

## 3. Apps de iOS y Android

Con la API ya en marcha: `cd sebastianus && npm run build && npx cap sync`, y después firmar y subir desde Xcode y Android Studio (lista completa en `sebastianus/README.md`, «Antes de publicar en las tiendas»).
