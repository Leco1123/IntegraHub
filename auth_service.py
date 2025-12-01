import bcrypt
from typing import Optional, List, Dict, Any

from db import get_conn


def ensure_users_table() -> None:
    """
    Ambiente de produção: o schema já é criado via script SQL no servidor.
    Aqui não criamos mais a tabela `users`.

    Mantemos essa função apenas para compatibilidade com chamadas antigas.
    """
    return


def verify_user_credentials(username: str, password: str) -> Optional[str]:
    """
    Verifica usuário e senha na tabela `users`.
    Retorna a role ('admin' ou 'user') se ok, ou None se inválido.
    """
    ensure_users_table()

    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT password_hash, role, is_active FROM users WHERE username=%s",
            (username,),
        )
        row = cur.fetchone()

        if not row:
            return None

        pwd_hash, role, is_active = row

        if not is_active:
            return None

        # pwd_hash já vem como bytes do MySQL (VARBINARY)
        if not bcrypt.checkpw(password.encode("utf-8"), pwd_hash):
            return None

        # Atualiza último login
        cur.execute(
            "UPDATE users SET last_login_at = NOW() WHERE username=%s",
            (username,),
        )

        return role


def list_users() -> List[Dict[str, Any]]:
    """
    Lista usuários para o painel de administração.
    """
    ensure_users_table()

    with get_conn() as conn:
        cur = conn.cursor(dictionary=True)
        cur.execute(
            """
            SELECT id, username, role, is_active, created_at, last_login_at
            FROM users
            ORDER BY id
            """
        )
        return cur.fetchall()


def create_user(username: str, password: str, role: str = "user", active: int = 1) -> None:
    """
    Cria um novo usuário na tabela `users`.
    """
    ensure_users_table()

    hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(12))

    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO users (username, password_hash, role, is_active)
            VALUES (%s, %s, %s, %s)
            """,
            (username, hashed, role, active),
        )


def update_user(user_id: int, role: str, is_active: int) -> None:
    """
    Atualiza role e status (ativo/inativo) de um usuário.
    """
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            "UPDATE users SET role=%s, is_active=%s WHERE id=%s",
            (role, is_active, user_id),
        )


def delete_user(user_id: int) -> None:
    """
    Remove um usuário.
    """
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM users WHERE id=%s", (user_id,))


def reset_password(user_id: int, new_password: str) -> None:
    """
    Reseta a senha de um usuário.
    """
    hashed = bcrypt.hashpw(new_password.encode("utf-8"), bcrypt.gensalt(12))

    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            "UPDATE users SET password_hash=%s WHERE id=%s",
            (hashed, user_id),
        )
