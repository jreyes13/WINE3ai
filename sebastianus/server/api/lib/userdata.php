<?php
/** Datos del usuario: conversaciones, Mi bodega y progreso de estudio. Todo exige sesión. */
declare(strict_types=1);

function id_in(string $key = 'id'): int {
    $v = input()[$key] ?? 0;
    if (!is_numeric($v) || (int)$v <= 0) { fail(400, "Falta '$key'"); }
    return (int)$v;
}

// ----------------------------------------------------------------- conversaciones
function conversations_list(): array {
    $u = require_user();
    return ['items' => q('SELECT id, title, created_at, updated_at FROM conversations WHERE user_id = ? ORDER BY updated_at DESC LIMIT 100', [$u['id']])->fetchAll()];
}

function conversations_get(): array {
    $u = require_user();
    $id = id_in();
    $c = q('SELECT id, title, created_at, updated_at FROM conversations WHERE id = ? AND user_id = ?', [$id, $u['id']])->fetch();
    if (!$c) { fail(404, 'Conversación no encontrada'); }
    $msgs = q('SELECT role, text, sources, created_at FROM messages WHERE conversation_id = ? ORDER BY id LIMIT 400', [$id])->fetchAll();
    foreach ($msgs as &$m) { $m['sources'] = $m['sources'] ? json_decode($m['sources'], true) : []; }
    return ['conversation' => $c, 'messages' => $msgs];
}

function conversations_delete(): array {
    $u = require_user();
    q('DELETE FROM conversations WHERE id = ? AND user_id = ?', [id_in(), $u['id']]);
    return ['deleted' => true];
}

// ----------------------------------------------------------------- Mi bodega
const WINE_FIELDS = ['producer' => 160, 'wine_name' => 160, 'vintage' => 20, 'appellation' => 160, 'country' => 80,
                     'style' => 120, 'price' => 40, 'reason' => 600];

function clean_wine(array $w): array {
    $out = [];
    foreach (WINE_FIELDS as $k => $max) { if (isset($w[$k]) && is_scalar($w[$k])) { $out[$k] = mb_substr(trim((string)$w[$k]), 0, $max); } }
    if (isset($w['grapes']) && is_array($w['grapes'])) {
        $out['grapes'] = array_values(array_slice(array_map(fn($g) => mb_substr(trim((string)$g), 0, 60), array_filter($w['grapes'], 'is_scalar')), 0, 12));
    }
    if (($out['producer'] ?? '') === '' && ($out['wine_name'] ?? '') === '') { fail(400, 'El vino necesita al menos productor o nombre'); }
    return $out;
}

function cellar_list(): array {
    $u = require_user();
    $rows = q('SELECT id, wine, notes, rating, source, created_at, updated_at FROM cellar WHERE user_id = ? ORDER BY updated_at DESC LIMIT 500', [$u['id']])->fetchAll();
    foreach ($rows as &$r) { $r['wine'] = json_decode($r['wine'], true); $r['rating'] = $r['rating'] === null ? null : (int)$r['rating']; }
    return ['items' => $rows];
}

function cellar_save(): array {
    $u = require_user();
    $in = input();
    if (!is_array($in['wine'] ?? null)) { fail(400, "Falta 'wine'"); }
    $wine = json_encode(clean_wine($in['wine']), JSON_UNESCAPED_UNICODE);
    $notes = str_in('notes', 4000) ?: null;
    $rating = isset($in['rating']) && $in['rating'] !== null ? max(0, min(100, (int)$in['rating'])) : null;
    $source = in_array($in['source'] ?? '', ['label', 'menu', 'manual'], true) ? $in['source'] : 'manual';
    if (!empty($in['id'])) {
        $st = q('UPDATE cellar SET wine = ?, notes = ?, rating = ?, updated_at = UTC_TIMESTAMP() WHERE id = ? AND user_id = ?',
                [$wine, $notes, $rating, id_in(), $u['id']]);
        if ($st->rowCount() === 0 && !q('SELECT 1 FROM cellar WHERE id = ? AND user_id = ?', [id_in(), $u['id']])->fetchColumn()) {
            fail(404, 'Vino no encontrado');
        }
        return ['id' => id_in()];
    }
    if ((int)q('SELECT COUNT(*) FROM cellar WHERE user_id = ?', [$u['id']])->fetchColumn() >= 2000) { fail(400, 'Mi bodega está llena (máx. 2000 vinos)'); }
    q('INSERT INTO cellar (user_id, wine, notes, rating, source) VALUES (?, ?, ?, ?, ?)', [$u['id'], $wine, $notes, $rating, $source]);
    return ['id' => (int)db()->lastInsertId()];
}

function cellar_delete(): array {
    $u = require_user();
    q('DELETE FROM cellar WHERE id = ? AND user_id = ?', [id_in(), $u['id']]);
    return ['deleted' => true];
}

// ----------------------------------------------------------------- progreso de estudio (clave → JSON)
function study_get(): array {
    $u = require_user();
    $items = [];
    foreach (q('SELECT item_key, data, updated_at FROM study_progress WHERE user_id = ?', [$u['id']])->fetchAll() as $r) {
        $items[$r['item_key']] = ['data' => $r['data'], 'updated_at' => $r['updated_at']];
    }
    return ['items' => $items];
}

function study_save(): array {
    $u = require_user();
    $items = input()['items'] ?? null;
    if (!is_array($items) || count($items) > 20) { fail(400, "'items' no válido"); }
    foreach ($items as $key => $data) {
        if (!is_string($key) || !preg_match('/^[A-Za-z0-9_.:-]{1,80}$/', $key) || !is_string($data) || strlen($data) > 512 * 1024) {
            fail(400, 'Elemento de estudio no válido');
        }
        q('REPLACE INTO study_progress (user_id, item_key, data, updated_at) VALUES (?, ?, ?, UTC_TIMESTAMP())', [$u['id'], $key, $data]);
    }
    return ['saved' => count($items)];
}
