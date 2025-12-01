USE sistema_login;

-- usuário do app
CREATE USER IF NOT EXISTS 'painel'@'localhost' IDENTIFIED BY 'TroqueEstaSenha#2025';
GRANT SELECT, INSERT, UPDATE, DELETE ON sistema_login.* TO 'painel'@'localhost';
FLUSH PRIVILEGES;

-- admin padrão: admin / Admin123!
INSERT IGNORE INTO users (username, password_hash, role, is_active)
VALUES ('admin', _binary '$2b$12$P9v3R5ixptfPqyG87heVPeYOu1s5IqRG40lpAiGntdtlUgMdrim7.', 'admin', 1);
