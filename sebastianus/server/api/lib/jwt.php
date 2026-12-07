<?php
/**
 * Verificación de ID tokens (JWT RS256) de Sign in with Apple y Google contra sus JWKS públicos.
 * Comprueba firma, emisor, audiencia y caducidad. Las claves se cachean 12 h en el directorio temporal.
 */
declare(strict_types=1);

const JWKS = [
    'apple'  => ['url' => 'https://appleid.apple.com/auth/keys', 'iss' => ['https://appleid.apple.com']],
    'google' => ['url' => 'https://www.googleapis.com/oauth2/v3/certs', 'iss' => ['https://accounts.google.com', 'accounts.google.com']],
];

function b64url_decode(string $s): string {
    $d = base64_decode(strtr($s, '-_', '+/') . str_repeat('=', (4 - strlen($s) % 4) % 4), true);
    if ($d === false) { fail(401, 'Token mal formado'); }
    return $d;
}

/** Codifica una longitud DER. */
function der_len(int $n): string {
    if ($n < 0x80) { return chr($n); }
    $b = ltrim(pack('N', $n), "\0");
    return chr(0x80 | strlen($b)) . $b;
}

/** Convierte una clave RSA en JWK (n, e) a PEM (SubjectPublicKeyInfo). */
function jwk_to_pem(array $jwk): string {
    $int = function (string $bytes): string {
        if (ord($bytes[0]) > 0x7f) { $bytes = "\0" . $bytes; }      // entero positivo
        return "\x02" . der_len(strlen($bytes)) . $bytes;
    };
    $rsa = $int(b64url_decode($jwk['n'])) . $int(b64url_decode($jwk['e']));
    $rsa = "\x30" . der_len(strlen($rsa)) . $rsa;
    $algo = "\x30\x0d\x06\x09\x2a\x86\x48\x86\xf7\x0d\x01\x01\x01\x05\x00";   // rsaEncryption
    $bits = "\x03" . der_len(strlen($rsa) + 1) . "\0" . $rsa;
    $spki = "\x30" . der_len(strlen($algo . $bits)) . $algo . $bits;
    return "-----BEGIN PUBLIC KEY-----\n" . chunk_split(base64_encode($spki), 64, "\n") . "-----END PUBLIC KEY-----\n";
}

function fetch_jwks(string $provider, bool $refresh = false): array {
    $cache = sys_get_temp_dir() . '/sebastianus_jwks_' . $provider . '.json';
    if (!$refresh && is_readable($cache) && filemtime($cache) > time() - 43200) {
        $keys = json_decode((string)file_get_contents($cache), true);
        if (is_array($keys)) { return $keys; }
    }
    $url = JWKS[$provider]['url'];
    if (getenv('SEBASTIANUS_DEV') === '1' && getenv('SEBASTIANUS_JWKS_' . strtoupper($provider))) {   // sólo pruebas locales
        $url = getenv('SEBASTIANUS_JWKS_' . strtoupper($provider));
    }
    $ch = curl_init($url);
    curl_setopt_array($ch, [CURLOPT_RETURNTRANSFER => true, CURLOPT_TIMEOUT => 10]);
    $raw = curl_exec($ch);
    $status = (int)curl_getinfo($ch, CURLINFO_HTTP_CODE);
    $j = $status === 200 ? json_decode((string)$raw, true) : null;
    if (!is_array($j) || !isset($j['keys'])) { fail(502, 'No se pudieron obtener las claves de ' . $provider); }
    file_put_contents($cache, json_encode($j['keys']), LOCK_EX);
    return $j['keys'];
}

/** Verifica un ID token y devuelve sus claims. $audiences: client IDs aceptados. */
function verify_id_token(string $provider, string $token, array $audiences): array {
    $parts = explode('.', $token);
    if (count($parts) !== 3) { fail(401, 'Token mal formado'); }
    [$h64, $p64, $s64] = $parts;
    $header = json_decode(b64url_decode($h64), true);
    $claims = json_decode(b64url_decode($p64), true);
    if (!is_array($header) || !is_array($claims) || ($header['alg'] ?? '') !== 'RS256' || empty($header['kid'])) {
        fail(401, 'Token no admitido');
    }
    $find = function (array $keys) use ($header) {
        foreach ($keys as $k) { if (($k['kid'] ?? '') === $header['kid'] && ($k['kty'] ?? '') === 'RSA') { return $k; } }
        return null;
    };
    $jwk = $find(fetch_jwks($provider)) ?? $find(fetch_jwks($provider, true));   // rotación de claves
    if (!$jwk) { fail(401, 'Clave de firma desconocida'); }
    $ok = openssl_verify("$h64.$p64", b64url_decode($s64), jwk_to_pem($jwk), OPENSSL_ALGO_SHA256);
    if ($ok !== 1) { fail(401, 'Firma del token no válida'); }

    $now = time();
    if (!in_array($claims['iss'] ?? '', JWKS[$provider]['iss'], true)) { fail(401, 'Emisor del token no válido'); }
    $aud = (array)($claims['aud'] ?? []);
    if (!array_intersect($aud, $audiences)) { fail(401, 'Audiencia del token no válida'); }
    if (($claims['exp'] ?? 0) < $now - 60 || ($claims['iat'] ?? $now) > $now + 300) { fail(401, 'Token caducado'); }
    if (empty($claims['sub'])) { fail(401, 'Token sin usuario'); }
    return $claims;
}
