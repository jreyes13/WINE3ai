<?php
/**
 * WINE³ai — Proxy de SebastIAn hacia Google Gemini
 * ================================================
 * La web es estática: la clave de Gemini NUNCA viaja al navegador. Este proxy la
 * lee del servidor y expone dos modos con límites de uso:
 *
 *   POST api/sebastian.php  {"mode":"label", "image":"data:image/jpeg;base64,..."}
 *        → lectura de etiqueta (productor, añada, D.O., uvas, avisos) en JSON
 *   POST api/sebastian.php  {"mode":"ask", "message":"¿Qué es la FML?", "lang":"es"}
 *        → respuesta breve de SebastIAn
 *
 * Clave (por orden): variable de entorno GEMINI_API_KEY, o fichero FUERA del webroot:
 *   /var/www/vhosts/<dominio>/private/wine3ai_gemini.key   (ruta configurable abajo)
 *
 * Contrato idéntico al servidor local scripts/sebastian_dev_server.py (LM Studio/Gemini).
 */

declare(strict_types=1);

// ------------------------------ Configuración ------------------------------
const MODEL            = 'gemini-flash-latest';
const KEY_FILE         = __DIR__ . '/../../private/wine3ai_gemini.key';
const ALLOWED_ORIGINS  = ['https://jreyes13.net', 'https://www.jreyes13.net', 'https://jreyes13.github.io'];
const MAX_PER_IP_HOUR  = 30;
const MAX_GLOBAL_DAY   = 800;
const MAX_IMAGE_BYTES  = 4 * 1024 * 1024;
const MAX_MESSAGE_LEN  = 1500;

header('Content-Type: application/json; charset=utf-8');
header('X-Content-Type-Options: nosniff');
header('Cache-Control: no-store');

function reply(int $status, array $body): void {
    http_response_code($status);
    echo json_encode($body, JSON_UNESCAPED_UNICODE);
    exit;
}

// ------------------------------ CORS ------------------------------
$origin = $_SERVER['HTTP_ORIGIN'] ?? '';
if ($origin !== '') {
    if (!in_array($origin, ALLOWED_ORIGINS, true)) {
        reply(403, ['ok' => false, 'error' => 'Origen no permitido']);
    }
    header('Access-Control-Allow-Origin: ' . $origin);
    header('Vary: Origin');
    header('Access-Control-Allow-Methods: POST, OPTIONS');
    header('Access-Control-Allow-Headers: Content-Type');
}
if (($_SERVER['REQUEST_METHOD'] ?? '') === 'OPTIONS') {
    reply(204, []);
}
if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') {
    reply(405, ['ok' => false, 'error' => 'Usa POST']);
}

// ------------------------------ Límites de uso ------------------------------
function bump_counter(string $name, int $window, int $max): bool {
    $file = sys_get_temp_dir() . '/wine3ai_rl_' . hash('sha256', $name);
    $fh = fopen($file, 'c+');
    if (!$fh) { return true; }
    flock($fh, LOCK_EX);
    $data = json_decode(stream_get_contents($fh) ?: '', true) ?: ['start' => time(), 'n' => 0];
    if (time() - $data['start'] > $window) { $data = ['start' => time(), 'n' => 0]; }
    $data['n']++;
    ftruncate($fh, 0); rewind($fh);
    fwrite($fh, json_encode($data));
    flock($fh, LOCK_UN); fclose($fh);
    return $data['n'] <= $max;
}
$ip = $_SERVER['REMOTE_ADDR'] ?? 'unknown';
if (!bump_counter('ip:' . $ip, 3600, MAX_PER_IP_HOUR)) {
    reply(429, ['ok' => false, 'error' => 'Demasiadas consultas; prueba dentro de una hora.']);
}
if (!bump_counter('global', 86400, MAX_GLOBAL_DAY)) {
    reply(503, ['ok' => false, 'error' => 'Cupo diario de SebastIAn agotado.']);
}

// ------------------------------ Entrada ------------------------------
$raw = file_get_contents('php://input', false, null, 0, (int)(MAX_IMAGE_BYTES * 1.5));
$in = json_decode($raw ?: '', true);
if (!is_array($in)) { reply(400, ['ok' => false, 'error' => 'JSON inválido']); }
$mode = $in['mode'] ?? '';
$lang = ($in['lang'] ?? 'es') === 'en' ? 'en' : 'es';

$apiKey = getenv('GEMINI_API_KEY') ?: (is_readable(KEY_FILE) ? trim((string)file_get_contents(KEY_FILE)) : '');
if ($apiKey === '') { reply(503, ['ok' => false, 'error' => 'SebastIAn Vision no está configurado en este servidor.']); }

$LABEL_SCHEMA = [
    'type' => 'object',
    'properties' => [
        'producer' => ['type' => 'string'], 'wine_name' => ['type' => 'string'],
        'vintage' => ['type' => 'string'], 'appellation' => ['type' => 'string'],
        'country' => ['type' => 'string'], 'grapes' => ['type' => 'array', 'items' => ['type' => 'string']],
        'confidence' => ['type' => 'number'], 'warnings' => ['type' => 'array', 'items' => ['type' => 'string']],
    ],
    'required' => ['producer', 'wine_name', 'vintage', 'appellation', 'country', 'grapes', 'confidence', 'warnings'],
];

$generation = ['temperature' => 0.2, 'maxOutputTokens' => 1200];
if ($mode === 'label') {
    $img = (string)($in['image'] ?? '');
    $comma = strpos($img, ',');
    $header = $comma === false ? '' : substr($img, 0, $comma);
    $b64 = $comma === false ? '' : substr($img, $comma + 1);
    if (!preg_match('#^data:(image/(?:jpeg|png|webp|heic));base64$#', $header, $m) || base64_decode($b64, true) === false) {
        reply(400, ['ok' => false, 'error' => 'Imagen no válida (JPEG, PNG, WEBP o HEIC en base64)']);
    }
    if (strlen($b64) * 3 / 4 > MAX_IMAGE_BYTES) { reply(413, ['ok' => false, 'error' => 'Imagen demasiado grande (máx. 4 MB)']); }
    $m[2] = $b64;
    $system = 'Eres SebastIAn, sumiller experto. Lee la etiqueta de vino de la foto. Extrae SOLO lo que se ve o se deduce con seguridad; '
            . 'deja cadena vacía si no se lee. En "warnings" señala incoherencias (añada imposible, D.O. que no corresponde a la región, '
            . 'variedades no autorizadas en esa denominación, faltas de ortografía en productor o uva). Idioma: ' . ($lang === 'es' ? 'español' : 'English') . '.';
    $parts = [['text' => 'Analiza esta etiqueta y responde con el JSON.'], ['inline_data' => ['mime_type' => $m[1], 'data' => $m[2]]]];
    $generation['responseMimeType'] = 'application/json';
    $generation['responseJsonSchema'] = $LABEL_SCHEMA;
} elseif ($mode === 'ask') {
    $msg = trim((string)($in['message'] ?? ''));
    if ($msg === '' || mb_strlen($msg) > MAX_MESSAGE_LEN) { reply(400, ['ok' => false, 'error' => 'Pregunta vacía o demasiado larga']); }
    $system = 'Eres SebastIAn, el sumiller de WINE³ai: riguroso (WSET, CMS, ASI), cercano y breve (máx. 150 palabras). '
            . 'Si no estás seguro de un dato, dilo. Sólo temas de vino, viticultura, enología, maridaje y servicio. Idioma: ' . ($lang === 'es' ? 'español' : 'English') . '.';
    $parts = [['text' => $msg]];
} else {
    reply(400, ['ok' => false, 'error' => 'mode debe ser "label" o "ask"']);
}

// ------------------------------ Llamada a Gemini ------------------------------
$payload = [
    'contents' => [['role' => 'user', 'parts' => $parts]],
    'systemInstruction' => ['parts' => [['text' => $system]]],
    'generationConfig' => $generation,
];
$apiBase = getenv('GEMINI_API_BASE') ?: 'https://generativelanguage.googleapis.com/v1beta';
$ch = curl_init($apiBase . '/models/' . MODEL . ':generateContent');
curl_setopt_array($ch, [
    CURLOPT_POST => true,
    CURLOPT_RETURNTRANSFER => true,
    CURLOPT_TIMEOUT => 45,
    CURLOPT_HTTPHEADER => ['Content-Type: application/json', 'x-goog-api-key: ' . $apiKey],
    CURLOPT_POSTFIELDS => json_encode($payload),
]);
$resp = curl_exec($ch);
$status = (int)curl_getinfo($ch, CURLINFO_HTTP_CODE);

if ($resp === false || $status !== 200) {
    error_log('[sebastian] Gemini HTTP ' . $status . ' ' . curl_error($ch));
    reply(502, ['ok' => false, 'error' => 'SebastIAn no pudo consultar el modelo ahora mismo.']);
}
$data = json_decode($resp, true);
$text = '';
foreach (($data['candidates'][0]['content']['parts'] ?? []) as $p) {
    if (empty($p['thought'])) { $text .= $p['text'] ?? ''; }
}
$meta = ['provider' => 'gemini', 'model' => $data['modelVersion'] ?? MODEL];

if ($mode === 'label') {
    $parsed = json_decode(trim($text), true);
    if (!is_array($parsed)) { reply(502, ['ok' => false, 'error' => 'Respuesta ilegible del modelo']); }
    reply(200, ['ok' => true, 'mode' => 'label', 'data' => $parsed] + $meta);
}
reply(200, ['ok' => true, 'mode' => 'ask', 'text' => trim($text)] + $meta);
