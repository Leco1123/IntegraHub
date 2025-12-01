# db.py

from __future__ import annotations

import sys
import traceback
from pathlib import Path
from typing import Optional

import mysql.connector
from mysql.connector import pooling, Error
import mysql.connector.errors  # noqa: F401

from config import DB_HOST, DB_PORT, DB_USER, DB_PASS, DB_NAME


_cnxpool: Optional[pooling.MySQLConnectionPool] = None


def _get_base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent


def _log_db_error(exc: BaseException, context: str) -> None:
    base_dir = _get_base_dir()
    log_file = base_dir / "db_error.log"

    with log_file.open("a", encoding="utf-8") as f:
        f.write("\n===== ERRO DE BANCO DE DADOS =====\n")
        f.write(f"Contexto: {context}\n")
        traceback.print_exception(type(exc), exc, exc.__traceback__, file=f)


def _create_pool() -> pooling.MySQLConnectionPool:
    global _cnxpool

    if _cnxpool is not None:
        return _cnxpool

    port = int(DB_PORT) if DB_PORT is not None else 3306

    dbconfig = {
        "host": DB_HOST,
        "port": port,
        "user": DB_USER,
        "password": DB_PASS,
        "database": DB_NAME,
        "charset": "utf8mb4",
        "autocommit": True,
        "use_pure": False,
        "connection_timeout": 5,

        # ⚠️ REMOVIDO: isso força a NÃO usar SSL, e é justamente o que
        # entra em conflito com o erro "Authentication requires secure connection".
        # "ssl_disabled": True,
    }

    try:
        _cnxpool = pooling.MySQLConnectionPool(
            pool_name="painel_pool",
            pool_size=5,   # 5 tá ótimo pro seu cenário
            **dbconfig,
        )
        return _cnxpool
    except Error as e:
        print(f"[ERRO DB] Falha ao criar pool de conexões MySQL: {e}")
        _log_db_error(e, context="create_pool")
        raise


def get_conn():
    pool = _create_pool()
    try:
        conn = pool.get_connection()
        return conn
    except Error as e:
        print(f"[ERRO DB] Falha ao obter conexão do pool: {e}")
        _log_db_error(e, context="get_conn")
        raise
