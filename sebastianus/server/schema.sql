-- SebastIAnus — esquema MySQL/MariaDB (utf8mb4). Crear la base de datos y el usuario en Plesk y ejecutar:
--   mysql -u <usuario> -p <base_de_datos> < schema.sql
-- Todas las tablas de usuario se borran en cascada al eliminar la cuenta (requisito de App Store y Google Play).

CREATE TABLE IF NOT EXISTS users (
  id            BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  email         VARCHAR(254) NULL,
  email_verified TINYINT(1) NOT NULL DEFAULT 0,
  name          VARCHAR(120) NULL,
  apple_sub     VARCHAR(255) NULL,
  google_sub    VARCHAR(255) NULL,
  lang          CHAR(2) NOT NULL DEFAULT 'es',
  persona       VARCHAR(12) NOT NULL DEFAULT 'sebastianus',   -- voz: sebastianus (neutra), sebastian, sebastiane
  created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  last_login_at DATETIME NULL,
  UNIQUE KEY uq_email (email),
  UNIQUE KEY uq_apple (apple_sub),
  UNIQUE KEY uq_google (google_sub)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS sessions (
  token_hash   CHAR(64) PRIMARY KEY,
  user_id      BIGINT UNSIGNED NOT NULL,
  device       VARCHAR(80) NULL,
  created_at   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  last_used_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  expires_at   DATETIME NOT NULL,
  KEY ix_user (user_id),
  CONSTRAINT fk_sessions_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS login_codes (
  email      VARCHAR(254) PRIMARY KEY,
  code_hash  CHAR(64) NOT NULL,
  attempts   TINYINT UNSIGNED NOT NULL DEFAULT 0,
  expires_at DATETIME NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS conversations (
  id         BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_id    BIGINT UNSIGNED NOT NULL,
  title      VARCHAR(160) NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  KEY ix_user_updated (user_id, updated_at),
  CONSTRAINT fk_conv_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS messages (
  id              BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  conversation_id BIGINT UNSIGNED NOT NULL,
  role            ENUM('user','model') NOT NULL,
  text            MEDIUMTEXT NOT NULL,
  sources         JSON NULL,
  created_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  KEY ix_conv (conversation_id, id),
  CONSTRAINT fk_msg_conv FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS cellar (
  id         BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_id    BIGINT UNSIGNED NOT NULL,
  wine       JSON NOT NULL,
  notes      TEXT NULL,
  rating     TINYINT UNSIGNED NULL,
  source     ENUM('label','menu','manual') NOT NULL DEFAULT 'manual',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  KEY ix_user (user_id, updated_at),
  CONSTRAINT fk_cellar_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS study_progress (
  user_id    BIGINT UNSIGNED NOT NULL,
  item_key   VARCHAR(80) NOT NULL,
  data       MEDIUMTEXT NOT NULL,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (user_id, item_key),
  CONSTRAINT fk_study_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Contadores de uso (IA y envío de códigos). subject = 'u:<id>', 'ip:<hash>', 'mail:<hash>' o 'global'.
CREATE TABLE IF NOT EXISTS usage_counters (
  subject VARCHAR(80) NOT NULL,
  bucket  VARCHAR(16) NOT NULL,
  n       INT UNSIGNED NOT NULL DEFAULT 0,
  PRIMARY KEY (subject, bucket)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Migraciones (bases creadas con una versión anterior de este fichero):
-- 2026-12-07  ALTER TABLE users ADD COLUMN IF NOT EXISTS persona VARCHAR(12) NOT NULL DEFAULT 'sebastianus' AFTER lang;
