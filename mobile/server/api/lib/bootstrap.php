<?php
/**
 * SebastIAnus API — arranque común: configuración, base de datos, CORS, E/S JSON y cupos.
 * Compatible con PHP 8.0+ (Plesk). Sin dependencias externas.
 */
declare(strict_types=1);

final class ApiError extends Exception {
    public int $status;
    public function __construct(int $status, string $message) { parent::__construct($message); $this->status = $status; }
}

function fail(int $status, string $message): never { throw new ApiError($status, $message); }

function config(): array {
    static $cfg = null;
    if ($cfg !== null) { return $cfg; }
    $candidates = array_filter([
        getenv('SEBASTIANUS_CONFIG') ?: null,
        dirname(__DIR__, 3) . '/private/sebastianus.config.php',   // <vhost>/<docroot>/api/lib → <vhost>/private
        dirname(__DIR__, 4) . '/private/sebastianus.config.php',
    ]);
    foreach ($candidates as $file) {
        if (is_readable($file)) { $cfg = require $file; return $cfg; }
    }
    fail(503, 'SebastIAnus no está configurado en este servidor.');
}

function db(): PDO {
    static $pdo = null;
    if ($pdo === null) {
        $c = config()['db'];
        $pdo = new PDO($c['dsn'], $c['user'], $c['pass'], [
            PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
            PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
            PDO::ATTR_EMULATE_PREPARES => false,
        ]);
    }
    return $pdo;
}

function q(string $sql, array $args = []): PDOStatement {
    $st = db()->prepare($sql);
    $st->execute($args);
    return $st;
}

function send_json(int $status, array $body): never {
    http_response_code($status);
    header('Content-Type: application/json; charset=utf-8');
    header('Cache-Control: no-store');
    header('X-Content-Type-Options: nosniff');
    echo json_encode($body, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
    exit;
}

function cors(): void {
    $origin = $_SERVER['HTTP_ORIGIN'] ?? '';
    if ($origin === '') { return; }                       // app nativa (CapacitorHttp) o servidor
    $allowed = config()['allowed_origins'] ?? [];
    $dev = (bool)preg_match('#^http://(127\.0\.0\.1|localhost)(:\d+)?$#', $origin) && getenv('SEBASTIANUS_DEV') === '1';
    if (!in_array($origin, $allowed, true) && !$dev) { fail(403, 'Origen no permitido'); }
    header('Access-Control-Allow-Origin: ' . $origin);
    header('Vary: Origin');
    header('Access-Control-Allow-Methods: POST, OPTIONS');
    header('Access-Control-Allow-Headers: Content-Type, Authorization');
    header('Access-Control-Max-Age: 600');
}

function input(): array {
    static $in = null;
    if ($in === null) {
        $raw = file_get_contents('php://input', false, null, 0, 7 * 1024 * 1024);
        $in = $raw === '' || $raw === false ? [] : json_decode($raw, true);
        if (!is_array($in)) { fail(400, 'JSON inválido'); }
    }
    return $in;
}

function str_in(string $key, int $max, bool $required = false): string {
    $v = input()[$key] ?? '';
    if (!is_string($v) && !is_numeric($v)) { fail(400, "Campo '$key' no válido"); }
    $v = trim((string)$v);
    if ($required && $v === '') { fail(400, "Falta '$key'"); }
    if (mb_strlen($v) > $max) { fail(400, "'$key' es demasiado largo"); }
    return $v;
}

function lang(): string { return (input()['lang'] ?? 'es') === 'en' ? 'en' : 'es'; }

function client_ip_hash(): string {
    return substr(hash_hmac('sha256', $_SERVER['REMOTE_ADDR'] ?? 'unknown', config()['secret']), 0, 32);
}

/** Incrementa un contador y devuelve el valor nuevo. $bucket: p. ej. '2026-12-07' o '2026-12-07T10'. */
function bump(string $subject, string $bucket): int {
    q('INSERT INTO usage_counters (subject, bucket, n) VALUES (?, ?, 1) ON DUPLICATE KEY UPDATE n = n + 1', [$subject, $bucket]);
    return (int)q('SELECT n FROM usage_counters WHERE subject = ? AND bucket = ?', [$subject, $bucket])->fetchColumn();
}

function peek(string $subject, string $bucket): int {
    return (int)(q('SELECT n FROM usage_counters WHERE subject = ? AND bucket = ?', [$subject, $bucket])->fetchColumn() ?: 0);
}

/** Cupo diario de IA: por usuario si hay sesión, por IP si es anónimo, y un tope global. */
function charge_ai(?array $user): array {
    $quota = config()['quota'];
    $day = gmdate('Y-m-d');
    if (bump('global', $day) > $quota['global_per_day']) { fail(503, 'Cupo diario de SebastIAnus agotado. Vuelve mañana.'); }
    $subject = $user ? 'u:' . $user['id'] : 'ip:' . client_ip_hash();
    $limit = $user ? $quota['user_per_day'] : $quota['anon_per_day'];
    $n = bump($subject, $day);
    if ($n > $limit) {
        fail(429, $user ? 'Has llegado al límite diario de consultas. Vuelve mañana.'
                        : 'Límite de consultas sin cuenta alcanzado. Inicia sesión para seguir preguntando.');
    }
    return ['used' => $n, 'limit' => $limit];
}

/** Limpieza ocasional de contadores y códigos caducados (1 de cada 200 peticiones). */
function housekeeping(): void {
    if (random_int(1, 200) !== 1) { return; }
    q("DELETE FROM usage_counters WHERE bucket < ?", [gmdate('Y-m-d', time() - 3 * 86400)]);
    q('DELETE FROM login_codes WHERE expires_at < UTC_TIMESTAMP()');
    q('DELETE FROM sessions WHERE expires_at < UTC_TIMESTAMP()');
}
