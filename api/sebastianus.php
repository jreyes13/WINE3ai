<?php
/**
 * WINE³ai — Proxy de SebastIAnus hacia Google Gemini
 * ================================================
 * La web es estática: la clave de Gemini NUNCA viaja al navegador. Este proxy la
 * lee del servidor y expone dos modos con límites de uso:
 *
 *   POST api/sebastianus.php  {"mode":"label", "image":"data:image/jpeg;base64,..."}
 *        → lectura de etiqueta (productor, añada, D.O., uvas, avisos) en JSON
 *   POST api/sebastianus.php  {"mode":"ask", "message":"¿Qué es la FML?", "lang":"es"}
 *        → respuesta breve de SebastIAnus; admite "context" ([{title,text}] del saber de WINE³ai) e "history"
 *   POST api/sebastianus.php  {"mode":"menu", "image":"data:...", "dish":"cordero asado"}
 *        → vinos de la carta y 1-3 recomendaciones para el plato
 *
 * Clave (por orden): variable de entorno GEMINI_API_KEY, o fichero FUERA del webroot:
 *   /var/www/vhosts/<dominio>/private/wine3ai_gemini.key   (ruta configurable abajo)
 *
 * Contrato idéntico al servidor local scripts/sebastianus_dev_server.py (LM Studio/Gemini).
 */

declare(strict_types=1);

// ------------------------------ Configuración ------------------------------
// Modelos por orden de preferencia: si uno está saturado (429/5xx) o retirado (404) se prueba el siguiente
const MODELS           = ['gemini-3.5-flash', 'gemini-flash-latest', 'gemini-3.5-flash-lite', 'gemini-flash-lite-latest'];
const RETRY_STATUS     = [0, 404, 429, 500, 502, 503, 504];   // 0 = sin respuesta a tiempo
const GEMINI_BUDGET_S  = 50;                                  // el servidor web corta a los 60 s
const KEY_FILE         = __DIR__ . '/../../private/wine3ai_gemini.key';
const ALLOWED_ORIGINS  = ['https://wine3ai.jreyes13.net', 'https://jreyes13.net', 'https://www.jreyes13.net', 'https://jreyes13.github.io'];
const MAX_PER_IP_HOUR  = 30;
const MAX_GLOBAL_DAY   = 800;
const MAX_IMAGE_BYTES  = 4 * 1024 * 1024;
const MAX_MESSAGE_LEN  = 1500;
const MAX_DISH_LEN     = 200;
const MAX_CONTEXT_LEN  = 8000;
const MAX_HISTORY      = 6;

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
    reply(503, ['ok' => false, 'error' => 'Cupo diario de SebastIAnus agotado.']);
}

// ------------------------------ Entrada ------------------------------
$raw = file_get_contents('php://input', false, null, 0, (int)(MAX_IMAGE_BYTES * 1.5));
$in = json_decode($raw ?: '', true);
if (!is_array($in)) { reply(400, ['ok' => false, 'error' => 'JSON inválido']); }
$mode = $in['mode'] ?? '';
$lang = ($in['lang'] ?? 'es') === 'en' ? 'en' : 'es';

$apiKey = getenv('GEMINI_API_KEY') ?: (is_readable(KEY_FILE) ? trim((string)file_get_contents(KEY_FILE)) : '');
if ($apiKey === '') { reply(503, ['ok' => false, 'error' => 'SebastIAnus Vision no está configurado en este servidor.']); }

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

$MENU_SCHEMA = [
    'type' => 'object',
    'properties' => [
        'wines' => ['type' => 'array', 'items' => ['type' => 'object', 'properties' => [
            'name' => ['type' => 'string'], 'price' => ['type' => 'string'], 'style' => ['type' => 'string']],
            'required' => ['name', 'price', 'style']]],
        'picks' => ['type' => 'array', 'items' => ['type' => 'object', 'properties' => [
            'name' => ['type' => 'string'], 'price' => ['type' => 'string'], 'reason' => ['type' => 'string']],
            'required' => ['name', 'price', 'reason']]],
        'advice' => ['type' => 'string'],
    ],
    'required' => ['wines', 'picks', 'advice'],
];

/** Valida una imagen en data URL y devuelve [mime, base64]; responde 400/413 si no vale. */
function read_image(array $in): array {
    $img = (string)($in['image'] ?? '');
    $comma = strpos($img, ',');
    $header = $comma === false ? '' : substr($img, 0, $comma);
    $b64 = $comma === false ? '' : substr($img, $comma + 1);
    if (!preg_match('#^data:(image/(?:jpeg|png|webp|heic));base64$#', $header, $m) || base64_decode($b64, true) === false) {
        reply(400, ['ok' => false, 'error' => 'Imagen no válida (JPEG, PNG, WEBP o HEIC en base64)']);
    }
    if (strlen($b64) * 3 / 4 > MAX_IMAGE_BYTES) { reply(413, ['ok' => false, 'error' => 'Imagen demasiado grande (máx. 4 MB)']); }
    return [$m[1], $b64];
}
function clip(string $s, int $n): string { return mb_substr(trim($s), 0, $n); }

/** Voces de SebastIAnus. Mismo texto en sebastianus/server/api/lib/gemini.php y scripts/sebastianus_dev_server.py. */
const PERSONAS = [
    'sebastianus' => ['name' => 'SebastIAnus', 'intro' => 'Eres SebastIAnus, la voz neutra y canónica de WINE³ai: sabiduría clásica y científica, objetiva y atemporal, con ecos del tratado latino (Columela, Plinio). Al hablar de ti no uses marcas de género.'],
    'sebastian' => ['name' => 'SebastIAn', 'intro' => 'Eres SebastIAn, sumiller mentor clásico: maestro de sala y protocolo, con el trato cálido y elegante de un maître. Hablas de ti en masculino.'],
    'sebastiane' => ['name' => 'SebastIAne', 'intro' => 'Eres SebastIAne, head sommelier contemporánea: analítica, vanguardista y apasionada de la cata deductiva y del terruño. Hablas de ti en femenino.'],
];
$persona = (string)(is_string($in['persona'] ?? null) ? $in['persona'] : '');
if (!isset(PERSONAS[$persona])) { $persona = 'sebastianus'; }


$idioma = 'Idioma: ' . ($lang === 'es' ? 'español' : 'English') . '.';
$generation = ['temperature' => 0.2, 'maxOutputTokens' => 1200];
$contents = [];
if ($mode === 'label') {
    [$mime, $b64] = read_image($in);
    $system = PERSONAS[$persona]['intro'] . ' Tarea: lee la etiqueta de vino de la foto. Extrae SOLO lo que se ve o se deduce con seguridad; '
            . 'deja cadena vacía si no se lee. En "warnings" señala incoherencias (añada imposible, D.O. que no corresponde a la región, '
            . 'variedades no autorizadas en esa denominación, faltas de ortografía en productor o uva). ' . $idioma;
    $parts = [['text' => 'Analiza esta etiqueta y responde con el JSON.'], ['inline_data' => ['mime_type' => $mime, 'data' => $b64]]];
    $generation['responseMimeType'] = 'application/json';
    $generation['responseJsonSchema'] = $LABEL_SCHEMA;
} elseif ($mode === 'menu') {
    [$mime, $b64] = read_image($in);
    $dish = clip((string)($in['dish'] ?? ''), MAX_DISH_LEN);
    $system = PERSONAS[$persona]['intro'] . ' Tarea, con criterio CMS y ASI: lee la carta de vinos de la foto. En "wines" transcribe los vinos legibles '
            . '(nombre, precio tal como aparece o cadena vacía, estilo breve). En "picks" recomienda de 1 a 3 vinos DE ESA CARTA '
            . ($dish !== '' ? 'para el plato indicado' : 'con buena relación calidad-precio y variedad de estilos')
            . ', explicando el porqué en una o dos frases (peso, acidez, tanino, intensidad aromática). "advice": un consejo de servicio breve. '
            . 'No inventes vinos que no estén en la carta. ' . $idioma;
    $prompt = $dish !== '' ? 'Plato: ' . $dish . '. Elige de esta carta.' : 'Recomiéndame de esta carta.';
    $parts = [['text' => $prompt], ['inline_data' => ['mime_type' => $mime, 'data' => $b64]]];
    $generation['responseMimeType'] = 'application/json';
    $generation['responseJsonSchema'] = $MENU_SCHEMA;
    $generation['maxOutputTokens'] = 2500;
} elseif ($mode === 'ask') {
    $msg = trim((string)($in['message'] ?? ''));
    if ($msg === '' || mb_strlen($msg) > MAX_MESSAGE_LEN) { reply(400, ['ok' => false, 'error' => 'Pregunta vacía o demasiado larga']); }
    $system = PERSONAS[$persona]['intro'] . ' Estilo: rigor (WSET, CMS, ASI), cercanía y brevedad (máx. 200 palabras). '
            . 'Si recibes «Contexto de WINE³ai», apóyate en él y cita los fragmentos que uses con [n]; si no cubre la pregunta, '
            . 'responde con tu conocimiento y dilo. Si no estás seguro de un dato, dilo. Sólo temas de vino, viticultura, enología, '
            . 'maridaje y servicio. Responde en texto plano, sin Markdown. ' . $idioma;
    // historial breve de la conversación (roles user/model)
    foreach (array_slice(is_array($in['history'] ?? null) ? $in['history'] : [], -MAX_HISTORY) as $h) {
        if (!is_array($h)) { continue; }
        $role = ($h['role'] ?? '') === 'model' ? 'model' : 'user';
        $txt = clip((string)($h['text'] ?? ''), 600);
        if ($txt === '' || ($contents === [] && $role === 'model')) { continue; }   // debe empezar por el usuario
        $contents[] = ['role' => $role, 'parts' => [['text' => $txt]]];
    }
    // fragmentos del saber de WINE³ai que la app ha buscado en local
    $ctx = '';
    foreach (array_slice(is_array($in['context'] ?? null) ? $in['context'] : [], 0, 8) as $i => $c) {
        if (!is_array($c)) { continue; }
        $piece = '[' . ($i + 1) . '] ' . clip((string)($c['title'] ?? ''), 200) . "\n" . clip((string)($c['text'] ?? ''), 1500) . "\n\n";
        if (mb_strlen($ctx) + mb_strlen($piece) > MAX_CONTEXT_LEN) { break; }
        $ctx .= $piece;
    }
    $text = $ctx !== '' ? "Contexto de WINE³ai:\n" . $ctx . 'Pregunta: ' . $msg : $msg;
    $parts = [['text' => $text]];
} else {
    reply(400, ['ok' => false, 'error' => 'mode debe ser "label", "menu" o "ask"']);
}
$contents[] = ['role' => 'user', 'parts' => $parts];

// ------------------------------ Llamada a Gemini ------------------------------
$payload = [
    'contents' => $contents,
    'systemInstruction' => ['parts' => [['text' => $system]]],
    'generationConfig' => $generation,
];
$apiBase = getenv('GEMINI_API_BASE') ?: 'https://generativelanguage.googleapis.com/v1beta';
$resp = false; $status = 0; $deadline = microtime(true) + GEMINI_BUDGET_S;
foreach (MODELS as $model) {
    $left = (int)floor($deadline - microtime(true));
    if ($left < 5) { break; }
    $ch = curl_init($apiBase . '/models/' . $model . ':generateContent');
    curl_setopt_array($ch, [
        CURLOPT_POST => true,
        CURLOPT_RETURNTRANSFER => true,
        CURLOPT_TIMEOUT => min(30, $left),
        CURLOPT_CONNECTTIMEOUT => 5,
        CURLOPT_HTTPHEADER => ['Content-Type: application/json', 'x-goog-api-key: ' . $apiKey],
        CURLOPT_POSTFIELDS => json_encode($payload),
    ]);
    $resp = curl_exec($ch);
    $status = (int)curl_getinfo($ch, CURLINFO_HTTP_CODE);
    if ($resp !== false && $status === 200) { break; }
    error_log('[sebastianus-proxy] Gemini ' . $model . ' HTTP ' . $status . ' ' . curl_error($ch));
    if (!in_array($status, RETRY_STATUS, true)) { break; }   // clave inválida o petición mala: no insistir
}

if ($resp === false || $status !== 200) {
    reply(502, ['ok' => false, 'error' => 'SebastIAnus no pudo consultar el modelo ahora mismo.']);
}
$data = json_decode($resp, true);
$text = '';
foreach (($data['candidates'][0]['content']['parts'] ?? []) as $p) {
    if (empty($p['thought'])) { $text .= $p['text'] ?? ''; }
}
$meta = ['persona' => $persona, 'provider' => 'gemini', 'model' => $data['modelVersion'] ?? $model];

if ($mode === 'label' || $mode === 'menu') {
    $parsed = json_decode(trim($text), true);
    if (!is_array($parsed)) { reply(502, ['ok' => false, 'error' => 'Respuesta ilegible del modelo']); }
    reply(200, ['ok' => true, 'mode' => $mode, 'data' => $parsed] + $meta);
}
reply(200, ['ok' => true, 'mode' => 'ask', 'text' => trim($text)] + $meta);
