<?php
/**
 * Cuentas de SebastIAnus: código por email, Sign in with Apple, Google, sesiones y borrado de cuenta.
 * Las sesiones son tokens opacos (32 bytes aleatorios); en la base de datos sólo se guarda su SHA-256.
 */
declare(strict_types=1);

const SESSION_DAYS = 180;
const CODE_MINUTES = 10;
const CODE_MAX_ATTEMPTS = 5;

function public_user(array $u): array {
    return ['id' => (int)$u['id'], 'email' => $u['email'], 'name' => $u['name'], 'lang' => $u['lang'],
            'persona' => $u['persona'] ?? 'sebastianus',
            'providers' => array_values(array_filter(['email' => $u['email_verified'] ? 'email' : null,
                'apple' => $u['apple_sub'] ? 'apple' : null, 'google' => $u['google_sub'] ? 'google' : null]))];
}

function bearer_token(): string {
    $h = $_SERVER['HTTP_AUTHORIZATION'] ?? ($_SERVER['REDIRECT_HTTP_AUTHORIZATION'] ?? '');
    return preg_match('/^Bearer\s+([a-f0-9]{64})$/i', $h, $m) ? strtolower($m[1]) : '';
}

/** Usuario de la sesión actual o null. Renueva la caducidad (sesión deslizante). */
function current_user(): ?array {
    static $user = false;
    if ($user !== false) { return $user; }
    $user = null;
    $tok = bearer_token();
    if ($tok === '') { return null; }
    $hash = hash('sha256', $tok);
    $row = q('SELECT u.* FROM sessions s JOIN users u ON u.id = s.user_id WHERE s.token_hash = ? AND s.expires_at > UTC_TIMESTAMP()', [$hash])->fetch();
    if ($row) {
        q('UPDATE sessions SET last_used_at = UTC_TIMESTAMP(), expires_at = UTC_TIMESTAMP() + INTERVAL ' . SESSION_DAYS . ' DAY WHERE token_hash = ?', [$hash]);
        $user = $row;
    }
    return $user;
}

function require_user(): array {
    $u = current_user();
    if (!$u) { fail(401, 'Inicia sesión para usar esta función.'); }
    return $u;
}

function issue_session(int $userId): array {
    $tok = bin2hex(random_bytes(32));
    q('INSERT INTO sessions (token_hash, user_id, device, expires_at) VALUES (?, ?, ?, UTC_TIMESTAMP() + INTERVAL ' . SESSION_DAYS . ' DAY)',
      [hash('sha256', $tok), $userId, mb_substr(str_in('device', 80), 0, 80) ?: null]);
    q('UPDATE users SET last_login_at = UTC_TIMESTAMP(), lang = ? WHERE id = ?', [lang(), $userId]);
    $u = q('SELECT * FROM users WHERE id = ?', [$userId])->fetch();
    return ['token' => $tok, 'user' => public_user($u)];
}

function normalize_email(string $e): string {
    $e = mb_strtolower(trim($e));
    if (!filter_var($e, FILTER_VALIDATE_EMAIL) || strlen($e) > 254) { fail(400, 'Email no válido'); }
    return $e;
}

// ----------------------------------------------------------------- código por email
function auth_email_start(): array {
    $email = normalize_email(str_in('email', 254, true));
    $hour = gmdate('Y-m-d\TH');
    if (bump('mail:' . hash('sha256', $email), $hour) > 5 || bump('mailip:' . client_ip_hash(), $hour) > 20) {
        fail(429, 'Demasiados códigos solicitados. Prueba dentro de una hora.');
    }
    $code = str_pad((string)random_int(0, 999999), 6, '0', STR_PAD_LEFT);
    q('REPLACE INTO login_codes (email, code_hash, attempts, expires_at) VALUES (?, ?, 0, UTC_TIMESTAMP() + INTERVAL ' . CODE_MINUTES . ' MINUTE)',
      [$email, hash_hmac('sha256', $email . '|' . $code, config()['secret'])]);
    send_code_mail($email, $code);
    return ['sent' => true, 'expires_in' => CODE_MINUTES * 60];
}

function send_code_mail(string $email, string $code): void {
    if (getenv('SEBASTIANUS_DEV') === '1') {   // en local no se envía correo: el código va al log
        error_log("[sebastianus] código para $email: $code");
        return;
    }
    $es = lang() === 'es';
    $subject = $es ? "Tu código de SebastIAnus: $code" : "Your SebastIAnus code: $code";
    $body = $es
        ? "Hola:\n\nTu código para entrar en SebastIAnus es:\n\n    $code\n\nCaduca en " . CODE_MINUTES . " minutos. Si no lo has pedido tú, ignora este mensaje.\n\nSebastIAnus · WINE³ai\n"
        : "Hi,\n\nYour SebastIAnus sign-in code is:\n\n    $code\n\nIt expires in " . CODE_MINUTES . " minutes. If you didn't request it, just ignore this email.\n\nSebastIAnus · WINE³ai\n";
    $headers = 'From: ' . config()['mail_from'] . "\r\nContent-Type: text/plain; charset=UTF-8\r\nContent-Transfer-Encoding: 8bit";
    if (!mail($email, '=?UTF-8?B?' . base64_encode($subject) . '?=', $body, $headers)) {
        fail(502, 'No se pudo enviar el correo. Inténtalo de nuevo.');
    }
}

function auth_email_verify(): array {
    $email = normalize_email(str_in('email', 254, true));
    $code = preg_replace('/\D/', '', str_in('code', 12, true));
    $row = q('SELECT * FROM login_codes WHERE email = ? AND expires_at > UTC_TIMESTAMP()', [$email])->fetch();
    if (!$row || $row['attempts'] >= CODE_MAX_ATTEMPTS) { fail(401, 'Código caducado. Pide uno nuevo.'); }
    if (!hash_equals($row['code_hash'], hash_hmac('sha256', $email . '|' . $code, config()['secret']))) {
        q('UPDATE login_codes SET attempts = attempts + 1 WHERE email = ?', [$email]);
        fail(401, 'Código incorrecto.');
    }
    q('DELETE FROM login_codes WHERE email = ?', [$email]);
    $id = q('SELECT id FROM users WHERE email = ?', [$email])->fetchColumn();
    if ($id) {
        q('UPDATE users SET email_verified = 1 WHERE id = ?', [$id]);
    } else {
        q('INSERT INTO users (email, email_verified, lang) VALUES (?, 1, ?)', [$email, lang()]);
        $id = db()->lastInsertId();
    }
    return issue_session((int)$id);
}

// ----------------------------------------------------------------- Apple y Google
/** Busca el usuario por sub del proveedor; si no existe, lo enlaza por email verificado o lo crea. */
function login_with_provider(string $provider, array $claims, ?string $name): array {
    $col = $provider === 'apple' ? 'apple_sub' : 'google_sub';
    $sub = (string)$claims['sub'];
    $email = isset($claims['email']) ? mb_strtolower((string)$claims['email']) : null;
    $verified = in_array($claims['email_verified'] ?? false, [true, 'true'], true);

    $id = q("SELECT id FROM users WHERE $col = ?", [$sub])->fetchColumn();
    if (!$id && $email && $verified) {
        $id = q('SELECT id FROM users WHERE email = ?', [$email])->fetchColumn();
        if ($id) { q("UPDATE users SET $col = ?, email_verified = 1 WHERE id = ?", [$sub, $id]); }
    }
    if (!$id) {
        q("INSERT INTO users ($col, email, email_verified, name, lang) VALUES (?, ?, ?, ?, ?)",
          [$sub, $verified ? $email : null, $verified ? 1 : 0, $name ?: ($claims['name'] ?? null), lang()]);
        $id = db()->lastInsertId();
    } elseif ($name) {
        q('UPDATE users SET name = COALESCE(name, ?) WHERE id = ?', [$name, $id]);
    }
    return issue_session((int)$id);
}

function auth_apple(): array {
    $claims = verify_id_token('apple', str_in('id_token', 4096, true), config()['apple_audiences']);
    return login_with_provider('apple', $claims, str_in('name', 120) ?: null);   // Apple sólo da el nombre la 1.ª vez
}

function auth_google(): array {
    $claims = verify_id_token('google', str_in('id_token', 4096, true), config()['google_audiences']);
    return login_with_provider('google', $claims, null);
}

// ----------------------------------------------------------------- sesión y cuenta
function auth_logout(): array {
    $tok = bearer_token();
    if ($tok !== '') { q('DELETE FROM sessions WHERE token_hash = ?', [hash('sha256', $tok)]); }
    return ['logged_out' => true];
}

function account_me(): array {
    $u = current_user();
    $quota = config()['quota'];
    $subject = $u ? 'u:' . $u['id'] : 'ip:' . client_ip_hash();
    return ['user' => $u ? public_user($u) : null,
            'quota' => ['used' => peek($subject, gmdate('Y-m-d')), 'limit' => $u ? $quota['user_per_day'] : $quota['anon_per_day']]];
}

/** Preferencias de la cuenta: voz (persona) e idioma. */
function account_update(): array {
    $u = require_user();
    $in = input();
    if (array_key_exists('persona', $in)) {
        $p = is_string($in['persona']) ? $in['persona'] : '';
        if (!isset(PERSONAS[$p])) { fail(400, 'Voz no válida'); }
        q('UPDATE users SET persona = ? WHERE id = ?', [$p, $u['id']]);
    }
    if (array_key_exists('ui_lang', $in)) {
        q('UPDATE users SET lang = ? WHERE id = ?', [$in['ui_lang'] === 'en' ? 'en' : 'es', $u['id']]);
    }
    $fresh = q('SELECT * FROM users WHERE id = ?', [$u['id']])->fetch();
    return ['user' => public_user($fresh)];
}

/** Borra la cuenta y TODOS sus datos (cascada). Exigido por App Store (5.1.1(v)) y Google Play. */
function account_delete(): array {
    $u = require_user();
    if (str_in('confirm', 20) !== 'DELETE') { fail(400, 'Confirmación necesaria'); }
    q('DELETE FROM users WHERE id = ?', [$u['id']]);
    q('DELETE FROM usage_counters WHERE subject = ?', ['u:' . $u['id']]);
    return ['deleted' => true];
}
