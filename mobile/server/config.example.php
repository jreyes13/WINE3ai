<?php
/**
 * SebastIAnus — configuración del servidor. COPIA este fichero FUERA del webroot:
 *   /var/www/vhosts/jreyes13.net/private/sebastianus.config.php
 * (o define la variable de entorno SEBASTIANUS_CONFIG con su ruta). Nunca lo subas al repo con valores reales.
 */
return [
    'db' => [
        'dsn'  => 'mysql:host=localhost;dbname=sebastianus;charset=utf8mb4',
        'user' => 'sebastianus',
        'pass' => 'CAMBIAR',
    ],
    'gemini_api_key' => 'CAMBIAR',
    'gemini_model'   => 'gemini-3.5-flash',   // si falla (429/5xx/404) se prueban los de reserva de lib/gemini.php
    // 'gemini_fallbacks' => ['gemini-flash-latest', 'gemini-3.5-flash-lite'],
    // Secreto para firmar los códigos de email (64 caracteres aleatorios: php -r 'echo bin2hex(random_bytes(32));')
    'secret' => 'CAMBIAR',
    'mail_from' => 'SebastIAnus <no-reply@jreyes13.net>',
    // Orígenes web que pueden llamar a la API (la app nativa no envía Origin)
    'allowed_origins' => ['https://sebastianus.jreyes13.net', 'https://wine3ai.jreyes13.net'],
    // Sign in with Apple: bundle id de la app (iOS) y Services ID (web y Android)
    'apple_audiences'  => ['net.jreyes13.sebastianus', 'net.jreyes13.sebastianus.web'],
    // Google: ID de cliente OAuth web (también lo usan iOS/Android como serverClientId) y los nativos
    'google_audiences' => ['CAMBIAR.apps.googleusercontent.com'],
    'google_web_client_id' => 'CAMBIAR.apps.googleusercontent.com',
    'apple_web_services_id' => 'net.jreyes13.sebastianus.web',
    // Cupos diarios de consultas a la IA
    'quota' => ['anon_per_day' => 10, 'user_per_day' => 150, 'global_per_day' => 3000],
];
