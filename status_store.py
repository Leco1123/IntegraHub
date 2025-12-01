# status_store.py
from typing import Dict, List, Tuple
from db import get_conn

# IDs internos dos módulos + nome "bonito" (só informativo aqui)
MODULE_KEYS: List[Tuple[str, str]] = [
    ("regina",         "Macro Maritaca"),
    ("folha",          "Macro Folha"),
    ("fiscal",         "Macro Fiscal"),
    ("balancete",      "BalanceFx"),
    ("manuais",        "IntegraDocs"),
    ("integracao",     "IntegraFlow"),
    ("integrabalancex","IntegraBalanceX"),
    ("admin",          "IntegraAnalytics"),
]

# Normalização de status
STATUS_MAP = {
    "PRONTO": "Pronto",
    "ATUALIZANDO": "Atualizando",
    "EM DESENVOLVIMENTO": "Em Desenvolvimento",
}


def _normalize_status(raw: str | None) -> str:
    if not raw:
        return "Pronto"
    key = raw.strip().upper()
    return STATUS_MAP.get(key, "Pronto")


def ensure_defaults():
    """
    Garante que todos os módulos existam em painel_status com 'Pronto' habilitado por padrão.
    """
    with get_conn() as conn:
        cur = conn.cursor()
        # tabela única de status
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS painel_status (
                module VARCHAR(255) PRIMARY KEY,
                status VARCHAR(50) NOT NULL,
                enabled TINYINT NOT NULL DEFAULT 1
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """
        )
        for key, _ in MODULE_KEYS:
            cur.execute(
                """
                INSERT INTO painel_status (module, status, enabled)
                VALUES (%s, 'Pronto', 1)
                ON DUPLICATE KEY UPDATE module = module
                """,
                (key,),
            )
        conn.commit()


def get_all_statuses() -> Dict[str, str]:
    """
    Retorna um dict {module_key: status} lendo da tabela painel_status.
    """
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT module, status FROM painel_status")
        return {k: v for k, v in cur.fetchall()}


def set_status(module_key: str, status: str, changed_by: str = "admin"):
    """
    Atualiza o status de um módulo em painel_status e registra em status_audit (se existir).
    """
    status = _normalize_status(status)

    with get_conn() as conn:
        cur = conn.cursor()
        # garante que a linha exista
        cur.execute(
            """
            INSERT INTO painel_status (module, status, enabled)
            VALUES (%s, %s, 1)
            ON DUPLICATE KEY UPDATE status = VALUES(status)
            """,
            (module_key, status),
        )

        # log opcional de auditoria
        try:
            cur_audit = conn.cursor()
            cur_audit.execute(
                """
                CREATE TABLE IF NOT EXISTS status_audit (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    module_key VARCHAR(255) NOT NULL,
                    new_status VARCHAR(50) NOT NULL,
                    changed_by VARCHAR(255) NOT NULL,
                    changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
                """
            )
            cur_audit.execute(
                """
                INSERT INTO status_audit (module_key, new_status, changed_by)
                VALUES (%s, %s, %s)
                """,
                (module_key, status, changed_by),
            )
        except Exception:
            pass

        conn.commit()
