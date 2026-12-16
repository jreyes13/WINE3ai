<?php
/**
 * SebastIAnus — llamadas a Gemini (modos ask, label y menu). Mismo contrato que api/sebastianus.php de WINE³ai,
 * más: cupo por usuario y, con sesión, historial guardado en la base de datos.
 */
declare(strict_types=1);

const MAX_IMAGE_BYTES = 4 * 1024 * 1024;
const MAX_CONTEXT_LEN = 8000;

const LABEL_SCHEMA = [
    'type' => 'object',
    'properties' => [
        'producer' => ['type' => 'string'], 'wine_name' => ['type' => 'string'], 'vintage' => ['type' => 'string'],
        'appellation' => ['type' => 'string'], 'country' => ['type' => 'string'],
        'grapes' => ['type' => 'array', 'items' => ['type' => 'string']], 'confidence' => ['type' => 'number'],
        'warnings' => ['type' => 'array', 'items' => ['type' => 'string']],
    ],
    'required' => ['producer', 'wine_name', 'vintage', 'appellation', 'country', 'grapes', 'confidence', 'warnings'],
];
const MENU_SCHEMA = [
    'type' => 'object',
    'properties' => [
        'wines' => ['type' => 'array', 'items' => ['type' => 'object', 'properties' => [
            'name' => ['type' => 'string'], 'price' => ['type' => 'string'], 'style' => ['type' => 'string']], 'required' => ['name', 'price', 'style']]],
        'picks' => ['type' => 'array', 'items' => ['type' => 'object', 'properties' => [
            'name' => ['type' => 'string'], 'price' => ['type' => 'string'], 'reason' => ['type' => 'string']], 'required' => ['name', 'price', 'reason']]],
        'advice' => ['type' => 'string'],
    ],
    'required' => ['wines', 'picks', 'advice'],
];

/** Voces de SebastIAnus (neutra, masculina, femenina). Mismo texto en api/sebastianus.php y scripts/sebastianus_dev_server.py. */
const PERSONAS = [
    'sebastianus' => ['name' => 'SebastIAnus', 'intro' => 'Eres SebastIAnus, la voz neutra y canónica de WINE³ai: sabiduría clásica y científica, objetiva y atemporal, con ecos del tratado latino (Columela, Plinio). Al hablar de ti no uses marcas de género.'],
    'sebastian' => ['name' => 'SebastIAn', 'intro' => 'Eres SebastIAn, sumiller mentor clásico: maestro de sala y protocolo, con el trato cálido y elegante de un maître. Hablas de ti en masculino.'],
    'sebastiane' => ['name' => 'SebastIAne', 'intro' => 'Eres SebastIAne, head sommelier contemporánea: analítica, vanguardista y apasionada de la cata deductiva y del terruño. Hablas de ti en femenino.'],
];

/** Voz pedida en la petición; si no viene, la guardada en la cuenta; si no, la neutra. */
function persona(?array $user): string {
    $p = input()['persona'] ?? '';
    if (!is_string($p) || !isset(PERSONAS[$p])) { $p = (string)($user['persona'] ?? ''); }
    return isset(PERSONAS[$p]) ? $p : 'sebastianus';
}

function idioma(): string { return 'Idioma: ' . (lang() === 'es' ? 'español' : 'English') . '.'; }

function clip(string $s, int $n): string { return mb_substr(trim($s), 0, $n); }

function read_image(): array {
    $img = (string)(input()['image'] ?? '');
    $comma = strpos($img, ',');
    $header = $comma === false ? '' : substr($img, 0, $comma);
    $b64 = $comma === false ? '' : substr($img, $comma + 1);
    if (!preg_match('#^data:(image/(?:jpeg|png|webp|heic));base64$#', $header, $m) || base64_decode($b64, true) === false) {
        fail(400, 'Imagen no válida (JPEG, PNG, WEBP o HEIC en base64)');
    }
    if (strlen($b64) * 3 / 4 > MAX_IMAGE_BYTES) { fail(413, 'Imagen demasiado grande (máx. 4 MB)'); }
    return [$m[1], $b64];
}

/** Modelos por orden: el de la configuración y después los de reserva (para 429/5xx o modelos retirados). */
const GEMINI_FALLBACKS = ['gemini-3.5-flash', 'gemini-flash-latest', 'gemini-3.5-flash-lite', 'gemini-flash-lite-latest'];
const GEMINI_RETRY_STATUS = [0, 404, 429, 500, 502, 503, 504];   // 0 = sin respuesta a tiempo
const GEMINI_BUDGET_S = 50;                                      // nginx corta a los 60 s

function gemini(array $contents, string $system, array $generation): array {
    $cfg = config();
    $base = getenv('GEMINI_API_BASE') ?: 'https://generativelanguage.googleapis.com/v1beta';
    $models = array_values(array_unique(array_merge((array)($cfg['gemini_model'] ?? []), $cfg['gemini_fallbacks'] ?? GEMINI_FALLBACKS)));
    $body = json_encode(['contents' => $contents, 'systemInstruction' => ['parts' => [['text' => $system]]],
                         'generationConfig' => $generation]);
    $resp = false; $status = 0; $model = $models[0]; $deadline = microtime(true) + GEMINI_BUDGET_S;
    foreach ($models as $model) {
        $left = (int)floor($deadline - microtime(true));
        if ($left < 5) { break; }
        $ch = curl_init($base . '/models/' . $model . ':generateContent');
        curl_setopt_array($ch, [
            CURLOPT_POST => true, CURLOPT_RETURNTRANSFER => true, CURLOPT_TIMEOUT => min(30, $left), CURLOPT_CONNECTTIMEOUT => 5,
            CURLOPT_HTTPHEADER => ['Content-Type: application/json', 'x-goog-api-key: ' . $cfg['gemini_api_key']],
            CURLOPT_POSTFIELDS => $body,
        ]);
        $resp = curl_exec($ch);
        $status = (int)curl_getinfo($ch, CURLINFO_HTTP_CODE);
        if ($resp !== false && $status === 200) { break; }
        error_log('[sebastianus] Gemini ' . $model . ' HTTP ' . $status . ' ' . curl_error($ch));
        if (!in_array($status, GEMINI_RETRY_STATUS, true)) { break; }   // clave inválida o petición mala: no insistir
    }
    if ($resp === false || $status !== 200) {
        fail(502, 'SebastIAnus no pudo consultar el modelo ahora mismo.');
    }
    $data = json_decode((string)$resp, true);
    $text = '';
    foreach (($data['candidates'][0]['content']['parts'] ?? []) as $p) {
        if (empty($p['thought'])) { $text .= $p['text'] ?? ''; }
    }
    return [trim($text), $data['modelVersion'] ?? $model];
}

function gemini_json(array $contents, string $system, array $schema, int $tokens): array {
    [$text, $model] = gemini($contents, $system, ['temperature' => 0.2, 'maxOutputTokens' => $tokens,
        'responseMimeType' => 'application/json', 'responseJsonSchema' => $schema]);
    $parsed = json_decode($text, true);
    if (!is_array($parsed)) { fail(502, 'Respuesta ilegible del modelo'); }
    return [$parsed, $model];
}

// ----------------------------------------------------------------- modos
function ai_label(): array {
    $user = current_user();
    $quota = charge_ai($user);
    [$mime, $b64] = read_image();
    $persona = persona($user);
    $system = PERSONAS[$persona]['intro'] . ' Tarea: lee la etiqueta de vino de la foto. Extrae SOLO lo que se ve o se deduce con seguridad; '
            . 'deja cadena vacía si no se lee. En "warnings" señala incoherencias (añada imposible, D.O. que no corresponde a la región, '
            . 'variedades no autorizadas en esa denominación, faltas de ortografía en productor o uva). ' . idioma();
    [$data, $model] = gemini_json([['role' => 'user', 'parts' => [['text' => 'Analiza esta etiqueta y responde con el JSON.'],
        ['inline_data' => ['mime_type' => $mime, 'data' => $b64]]]]], $system, LABEL_SCHEMA, 1200);
    return ['mode' => 'label', 'persona' => $persona, 'data' => $data, 'provider' => 'gemini', 'model' => $model, 'quota' => $quota];
}

function ai_menu(): array {
    $user = current_user();
    $quota = charge_ai($user);
    [$mime, $b64] = read_image();
    $dish = str_in('dish', 200);
    $persona = persona($user);
    $system = PERSONAS[$persona]['intro'] . ' Tarea, con criterio CMS y ASI: lee la carta de vinos de la foto. En "wines" transcribe los vinos legibles '
            . '(nombre, precio tal como aparece o cadena vacía, estilo breve). En "picks" recomienda de 1 a 3 vinos DE ESA CARTA '
            . ($dish !== '' ? 'para el plato indicado' : 'con buena relación calidad-precio y variedad de estilos')
            . ', explicando el porqué en una o dos frases (peso, acidez, tanino, intensidad aromática). "advice": un consejo de servicio breve. '
            . 'No inventes vinos que no estén en la carta. ' . idioma();
    $prompt = $dish !== '' ? 'Plato: ' . $dish . '. Elige de esta carta.' : 'Recomiéndame de esta carta.';
    [$data, $model] = gemini_json([['role' => 'user', 'parts' => [['text' => $prompt],
        ['inline_data' => ['mime_type' => $mime, 'data' => $b64]]]]], $system, MENU_SCHEMA, 2500);
    return ['mode' => 'menu', 'persona' => $persona, 'data' => $data, 'provider' => 'gemini', 'model' => $model, 'quota' => $quota];
}

/** Pregunta con contexto de WINE³ai. Con sesión, el historial sale de la base de datos y la respuesta se guarda. */
function ai_ask(): array {
    $user = current_user();
    $msg = str_in('message', 1500, true);
    $convId = (int)(input()['conversation_id'] ?? 0);
    if ($convId && (!$user || !q('SELECT 1 FROM conversations WHERE id = ? AND user_id = ?', [$convId, $user['id']])->fetchColumn())) {
        fail(404, 'Conversación no encontrada');
    }
    $quota = charge_ai($user);

    // historial: de la base de datos si hay sesión; si no, el que envía la app (máx. 6 turnos)
    $history = [];
    if ($user && $convId) {
        $rows = q('SELECT role, text FROM messages WHERE conversation_id = ? ORDER BY id DESC LIMIT 6', [$convId])->fetchAll();
        $history = array_reverse($rows);
    } elseif (is_array(input()['history'] ?? null)) {
        foreach (array_slice(input()['history'], -6) as $h) { if (is_array($h)) { $history[] = $h; } }
    }
    $contents = [];
    foreach ($history as $h) {
        $role = ($h['role'] ?? '') === 'model' ? 'model' : 'user';
        $txt = clip((string)($h['text'] ?? ''), 600);
        if ($txt === '' || ($contents === [] && $role === 'model')) { continue; }
        $contents[] = ['role' => $role, 'parts' => [['text' => $txt]]];
    }
    $ctx = '';
    $sources = [];
    foreach (array_slice(is_array(input()['context'] ?? null) ? input()['context'] : [], 0, 8) as $i => $c) {
        if (!is_array($c)) { continue; }
        $title = clip((string)($c['title'] ?? ''), 200);
        $piece = '[' . ($i + 1) . '] ' . $title . "\n" . clip((string)($c['text'] ?? ''), 1500) . "\n\n";
        if (mb_strlen($ctx) + mb_strlen($piece) > MAX_CONTEXT_LEN) { break; }
        $ctx .= $piece;
        $sources[] = ['n' => $i + 1, 'title' => $title, 'id' => clip((string)($c['id'] ?? ''), 120)];
    }
    $contents[] = ['role' => 'user', 'parts' => [['text' => $ctx !== '' ? "Contexto de WINE³ai:\n" . $ctx . 'Pregunta: ' . $msg : $msg]]];
    $persona = persona($user);
    $system = PERSONAS[$persona]['intro'] . ' Estilo: rigor (WSET, CMS, ASI), cercanía y brevedad (máx. 200 palabras). '
            . 'Si recibes «Contexto de WINE³ai», apóyate en él y cita los fragmentos que uses con [n]; si no cubre la pregunta, '
            . 'responde con tu conocimiento y dilo. Si no estás seguro de un dato, dilo. Sólo temas de vino, viticultura, enología, '
            . 'maridaje y servicio. Responde en texto plano, sin Markdown. ' . idioma();
    [$text, $model] = gemini($contents, $system, ['temperature' => 0.2, 'maxOutputTokens' => 1200]);

    if ($user) {   // guarda la conversación
        if (!$convId) {
            q('INSERT INTO conversations (user_id, title) VALUES (?, ?)', [$user['id'], clip($msg, 150)]);
            $convId = (int)db()->lastInsertId();
        }
        q('INSERT INTO messages (conversation_id, role, text) VALUES (?, ?, ?)', [$convId, 'user', $msg]);
        q('INSERT INTO messages (conversation_id, role, text, sources) VALUES (?, ?, ?, ?)', [$convId, 'model', $text, json_encode($sources, JSON_UNESCAPED_UNICODE)]);
        q('UPDATE conversations SET updated_at = UTC_TIMESTAMP() WHERE id = ?', [$convId]);
    }
    return ['mode' => 'ask', 'persona' => $persona, 'text' => $text, 'conversation_id' => $convId ?: null, 'provider' => 'gemini', 'model' => $model, 'quota' => $quota];
}
