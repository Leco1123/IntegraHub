from __future__ import annotations

from typing import List, Dict
import pandas as pd

from db import get_conn

# Nome da tabela de CFOPs no banco
TABELA_CFOP = "manuais_cfop"
# Tabela de favoritos (opcional, usada pelo ManuaisWindow)
TABELA_CFOP_FAV = "manuais_cfop_favoritos"


def _criar_tabela_a_partir_do_df(nome_tabela: str, df: pd.DataFrame) -> None:
    """
    Apaga a tabela (se existir) e recria com as colunas do DataFrame.
    Todas as colunas são VARCHAR(255) para simplificar.
    """
    cols = [c.strip().lower() for c in df.columns]
    # monta: `col1` VARCHAR(255), `col2` VARCHAR(255), ...
    cols_def = ", ".join(f"`{c}` VARCHAR(255)" for c in cols)

    create_sql = f"CREATE TABLE {nome_tabela} ({cols_def})"

    with get_conn() as conn:
        cur = conn.cursor()
        # apaga se já existir e recria do zero
        cur.execute(f"DROP TABLE IF EXISTS {nome_tabela}")
        cur.execute(create_sql)
        conn.commit()


def importar_cfop_csv(
    caminho_csv: str,
    sep: str = ";",
    encoding: str = "latin1",  # ajuste se seu CSV estiver em utf-8
) -> int:
    """
    Importa um CSV de CFOP para o banco de dados.

    - Lê o CSV (todas as colunas como texto)
    - Converte nomes de colunas para minúsculo
    - DROP TABLE + CREATE TABLE manuais_cfop conforme o CSV
    - Insere todos os registros
    - Retorna a quantidade de linhas importadas
    """
    df = pd.read_csv(caminho_csv, sep=sep, dtype=str, encoding=encoding)
    df = df.fillna("")
    df.columns = [c.strip().lower() for c in df.columns]

    if df.empty:
        return 0

    # (re)cria a tabela com as colunas do CSV
    _criar_tabela_a_partir_do_df(TABELA_CFOP, df)

    cols = list(df.columns)
    cols_sql = ", ".join(f"`{c}`" for c in cols)
    placeholders = ", ".join(["%s"] * len(cols))
    valores = [tuple(str(row[c]) for c in cols) for _, row in df.iterrows()]

    with get_conn() as conn:
        cur = conn.cursor()
        cur.executemany(
            f"INSERT INTO {TABELA_CFOP} ({cols_sql}) VALUES ({placeholders})",
            valores,
        )
        conn.commit()

    return len(valores)


def listar_cfops() -> pd.DataFrame:
    """
    Retorna todos os CFOPs da tabela manuais_cfop em um DataFrame.
    """
    with get_conn() as conn:
        cur = conn.cursor(dictionary=True)
        cur.execute(f"SELECT * FROM {TABELA_CFOP}")
        rows = cur.fetchall()

    if not rows:
        return pd.DataFrame()
    return pd.DataFrame(rows)


def recarregar_cfop(remover_acento: bool = True) -> pd.DataFrame:
    """
    O ManuaisWindow chama essa função ao clicar em 'Recarregar'.
    Aqui ela simplesmente relê do banco (a importação é feita via importar_cfop_csv).
    """
    return listar_cfops()


# ----------------------------------------------------------------------
# FAVORITOS (usados pelos botões de Favorito na aba CFOP)
# ----------------------------------------------------------------------
def get_favoritos(user_id: int) -> List[Dict]:
    """
    Retorna a lista de CFOPs favoritos de um usuário.
    Se a tabela não existir ou der erro, devolve lista vazia para não quebrar a UI.
    """
    try:
        with get_conn() as conn:
            cur = conn.cursor(dictionary=True)
            cur.execute(
                f"""
                SELECT cfop_codigo AS codigo, cfop_descricao AS descricao
                FROM {TABELA_CFOP_FAV}
                WHERE user_id = %s
                ORDER BY cfop_codigo
                """,
                (user_id,),
            )
            return cur.fetchall()
    except Exception:
        return []


def add_favorito(user_id: int, codigo: str, descricao: str) -> None:
    """
    Adiciona (ou atualiza) um CFOP favorito para o usuário.
    Usa ON DUPLICATE KEY, então idealmente a tabela tem UNIQUE(user_id, cfop_codigo).
    """
    try:
        with get_conn() as conn:
            cur = conn.cursor()
            cur.execute(
                f"""
                INSERT INTO {TABELA_CFOP_FAV} (user_id, cfop_codigo, cfop_descricao)
                VALUES (%s, %s, %s)
                ON DUPLICATE KEY UPDATE cfop_descricao = VALUES(cfop_descricao)
                """,
                (user_id, codigo, descricao),
            )
            conn.commit()
    except Exception:
        # Não interrompe a aplicação se a tabela de favoritos não existir
        pass


def remove_favorito(user_id: int, codigo: str) -> None:
    """
    Remove um CFOP favorito do usuário.
    """
    try:
        with get_conn() as conn:
            cur = conn.cursor()
            cur.execute(
                f"""
                DELETE FROM {TABELA_CFOP_FAV}
                WHERE user_id = %s AND cfop_codigo = %s
                """,
                (user_id, codigo),
            )
            conn.commit()
    except Exception:
        pass
