<?php
/**
 * SebastIAnus API — https://sebastianus.jreyes13.net/api/?a=<acción>   (POST, JSON)
 * Sesión: cabecera «Authorization: Bearer <token>» (la devuelven las acciones auth.*).
 *
 *   auth.email.start {email}         auth.email.verify {email, code}     auth.apple {id_token, name?}
 *   auth.google {id_token}           auth.logout                         me
 *   account.update {persona?: sebastianus|sebastian|sebastiane, ui_lang?}   account.delete {confirm:"DELETE"}
 *   ask {message, context[], history[]?, conversation_id?}   label {image}   menu {image, dish?}
 *     (las tres admiten persona?; si falta, se usa la de la cuenta o la neutra; la respuesta la devuelve)
 *   conversations.list / .get {id} / .delete {id}
 *   cellar.list / .save {wine, notes?, rating?, source?, id?} / .delete {id}
 *   study.get / study.save {items: {clave: "json"}}
 *   config  → IDs públicos de Google/Apple para el login web
 */
declare(strict_types=1);

require __DIR__ . '/lib/bootstrap.php';
require __DIR__ . '/lib/jwt.php';
require __DIR__ . '/lib/auth.php';
require __DIR__ . '/lib/gemini.php';
require __DIR__ . '/lib/userdata.php';

const ROUTES = [
    'auth.email.start' => 'auth_email_start', 'auth.email.verify' => 'auth_email_verify',
    'auth.apple' => 'auth_apple', 'auth.google' => 'auth_google', 'auth.logout' => 'auth_logout',
    'me' => 'account_me', 'account.update' => 'account_update', 'account.delete' => 'account_delete',
    'ask' => 'ai_ask', 'label' => 'ai_label', 'menu' => 'ai_menu',
    'conversations.list' => 'conversations_list', 'conversations.get' => 'conversations_get', 'conversations.delete' => 'conversations_delete',
    'cellar.list' => 'cellar_list', 'cellar.save' => 'cellar_save', 'cellar.delete' => 'cellar_delete',
    'study.get' => 'study_get', 'study.save' => 'study_save',
    'config' => 'public_config',
];

function public_config(): array {
    $c = config();
    return ['google_web_client_id' => $c['google_web_client_id'] ?? null, 'apple_web_services_id' => $c['apple_web_services_id'] ?? null];
}

try {
    cors();
    $method = $_SERVER['REQUEST_METHOD'] ?? '';
    if ($method === 'OPTIONS') { http_response_code(204); exit; }
    if ($method !== 'POST') { fail(405, 'Usa POST'); }
    $action = (string)($_GET['a'] ?? '');
    if (!isset(ROUTES[$action])) { fail(404, 'Acción desconocida'); }
    housekeeping();
    send_json(200, ['ok' => true] + (ROUTES[$action])());
} catch (ApiError $e) {
    send_json($e->status, ['ok' => false, 'error' => $e->getMessage()]);
} catch (Throwable $e) {
    error_log('[sebastianus] ' . get_class($e) . ': ' . $e->getMessage() . ' @ ' . $e->getFile() . ':' . $e->getLine());
    send_json(500, ['ok' => false, 'error' => 'Error interno']);
}
