# manuais_csv_sync.py
from __future__ import annotations

from pathlib import Path
from typing import Optional
import unicodedata

import pandas as pd
from db import get_conn


def carregar_csv(path: Path, sep: str = ";", encoding: str = "utf-8") -> pd.DataFrame:
    """
    Lê um CSV e devolve um DataFrame com:
    - colunas em minúsculo
    - strings (dtype=str)
    - NaN preenchidos com ""
    """
    df = pd.read_csv(path, sep=sep, dtype=str, encoding=encoding).fillna("")
    df.columns = [c.strip().lower() for c in df.columns]
    return df


def remover_acentos_df(df: pd.DataFrame) -> pd.DataFrame:
    """
    Remove acentos de todas as colunas do tipo string.
    """
    def _sem_acento(s: str) -> str:
        if not isinstance(s, str):
            return s
        return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii")

    for col in df.columns:
        df[col] = df[col].astype(str).map(_sem_acento)
    return df


def sync_df_para_tabela(df: pd.DataFrame, tabela: str):
    """
    Dá TRUNCATE na tabela e insere TODO o conteúdo do DataFrame.
    - Assume que as colunas do DF têm o MESMO NOME das colunas da tabela.
    """
    if df is None or df.empty:
        return

    cols = [c.strip().lower() for c in df.columns]
    cols_sql = ", ".join(cols)
    placeholders = ", ".join(["%s"] * len(cols))

    valores = [tuple(str(row[c]) for c in df.columns) for _, row in df.iterrows()]

    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute(f"TRUNCATE TABLE {tabela}")
        cur.executemany(
            f"INSERT INTO {tabela} ({cols_sql}) VALUES ({placeholders})",
            valores,
        )
        conn.commit()


def listar_tabela_como_df(tabela: str) -> pd.DataFrame:
    """
    SELECT * FROM tabela e devolve um DataFrame.
    """
    with get_conn() as conn:
        cur = conn.cursor(dictionary=True)
        cur.execute(f"SELECT * FROM {tabela}")
        rows = cur.fetchall()

    if not rows:
        return pd.DataFrame()

    return pd.DataFrame(rows)
