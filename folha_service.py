from __future__ import annotations

import pandas as pd
from db import get_conn

TABELA_FOLHA_TAB1 = "manuais_folha_tab1"
TABELA_FOLHA_TAB2 = "manuais_folha_tab2"


def _criar_tabela_a_partir_do_df(nome_tabela: str, df: pd.DataFrame) -> None:
    """
    Apaga a tabela (se existir) e recria com as colunas do DataFrame.
    Todas as colunas são VARCHAR(255) para simplificar.
    """
    cols = [c.strip().lower() for c in df.columns]
    cols_def = ", ".join(f"`{c}` VARCHAR(255)" for c in cols)
    create_sql = f"CREATE TABLE {nome_tabela} ({cols_def})"

    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute(f"DROP TABLE IF EXISTS {nome_tabela}")
        cur.execute(create_sql)
        conn.commit()


# ======================================================================
# TAB 1
# ======================================================================
def importar_folha_tab1_csv(
    caminho_csv: str,
    sep: str = ";",
    encoding: str = "latin1",
) -> int:
    """
    Importa um CSV para a tabela manuais_folha_tab1.
    Cria/recria a tabela com as colunas do CSV.
    """
    df = pd.read_csv(caminho_csv, sep=sep, dtype=str, encoding=encoding)
    df = df.fillna("")
    df.columns = [c.strip().lower() for c in df.columns]

    if df.empty:
        return 0

    _criar_tabela_a_partir_do_df(TABELA_FOLHA_TAB1, df)

    cols = list(df.columns)
    cols_sql = ", ".join(f"`{c}`" for c in cols)
    placeholders = ", ".join(["%s"] * len(cols))
    valores = [tuple(str(row[c]) for c in cols) for _, row in df.iterrows()]

    with get_conn() as conn:
        cur = conn.cursor()
        cur.executemany(
            f"INSERT INTO {TABELA_FOLHA_TAB1} ({cols_sql}) VALUES ({placeholders})",
            valores,
        )
        conn.commit()

    return len(valores)


def listar_folha_tab1() -> pd.DataFrame:
    """
    Retorna todos os registros da tabela manuais_folha_tab1.
    """
    with get_conn() as conn:
        cur = conn.cursor(dictionary=True)
        cur.execute(f"SELECT * FROM {TABELA_FOLHA_TAB1}")
        rows = cur.fetchall()

    if not rows:
        return pd.DataFrame()
    return pd.DataFrame(rows)


def recarregar_folha_tab1() -> pd.DataFrame:
    """
    Usado pelo botão 'Recarregar' do ManuaisWindow.
    Apenas relê a tabela.
    """
    return listar_folha_tab1()


# ======================================================================
# TAB 2
# ======================================================================
def importar_folha_tab2_csv(
    caminho_csv: str,
    sep: str = ";",
    encoding: str = "latin1",
) -> int:
    """
    Importa um CSV para a tabela manuais_folha_tab2.
    Cria/recria a tabela com as colunas do CSV.
    """
    df = pd.read_csv(caminho_csv, sep=sep, dtype=str, encoding=encoding)
    df = df.fillna("")
    df.columns = [c.strip().lower() for c in df.columns]

    if df.empty:
        return 0

    _criar_tabela_a_partir_do_df(TABELA_FOLHA_TAB2, df)

    cols = list(df.columns)
    cols_sql = ", ".join(f"`{c}`" for c in cols)
    placeholders = ", ".join(["%s"] * len(cols))
    valores = [tuple(str(row[c]) for c in cols) for _, row in df.iterrows()]

    with get_conn() as conn:
        cur = conn.cursor()
        cur.executemany(
            f"INSERT INTO {TABELA_FOLHA_TAB2} ({cols_sql}) VALUES ({placeholders})",
            valores,
        )
        conn.commit()

    return len(valores)


def listar_folha_tab2() -> pd.DataFrame:
    """
    Retorna todos os registros da tabela manuais_folha_tab2.
    """
    with get_conn() as conn:
        cur = conn.cursor(dictionary=True)
        cur.execute(f"SELECT * FROM {TABELA_FOLHA_TAB2}")
        rows = cur.fetchall()

    if not rows:
        return pd.DataFrame()
    return pd.DataFrame(rows)


def recarregar_folha_tab2() -> pd.DataFrame:
    """
    Usado pelo botão 'Recarregar' (aba Folha Tab2).
    """
    return listar_folha_tab2()
