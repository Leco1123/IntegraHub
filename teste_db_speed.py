# teste_db_speed.py

import time
from statistics import mean

from db import get_conn


def _fmt(segundos: float) -> str:
    return f"{segundos:.4f} s"


def testar_conexao():
    print("=== TESTE 1: Tempo para CONECTAR ===")
    t0 = time.perf_counter()
    with get_conn() as conn:
        pass
    t1 = time.perf_counter()
    dt = t1 - t0
    print(f"Tempo para abrir e fechar 1 conexão: {_fmt(dt)}\n")
    return dt


def testar_select_simples():
    print("=== TESTE 2: SELECT 1 (nova conexão) ===")
    with get_conn() as conn:
        t0 = time.perf_counter()
        cur = conn.cursor()
        cur.execute("SELECT 1")
        cur.fetchone()
        t1 = time.perf_counter()
    dt = t1 - t0
    print(f"Tempo para rodar 1x SELECT 1: {_fmt(dt)}\n")
    return dt


def testar_selects_mesma_conexao(n: int = 50):
    print(f"=== TESTE 3: {n} SELECT 1 na MESMA conexão ===")
    with get_conn() as conn:
        cur = conn.cursor()
        tempos = []
        t_total0 = time.perf_counter()
        for _ in range(n):
            t0 = time.perf_counter()
            cur.execute("SELECT 1")
            cur.fetchone()
            t1 = time.perf_counter()
            tempos.append(t1 - t0)
        t_total1 = time.perf_counter()

    total = t_total1 - t_total0
    media = mean(tempos)
    print(f"Tempo TOTAL para {n} SELECT 1 na mesma conexão: {_fmt(total)}")
    print(f"Média por SELECT: {_fmt(media)}\n")
    return total, media


def testar_join_painel_extra(mes: int = 11, ano: int = 2025):
    """
    Simula a query pesada que o painel_extra usa.
    Isso dá uma noção real do tempo da consulta grande.
    """
    print("=== TESTE 4: SELECT grande (JOIN base_responsaveis x controle_integracao) ===")
    print(f"Mês/Ano de teste: {mes:02d}/{ano}")

    sql = """
        SELECT
            br.modulo,
            br.cod,
            br.empresa,
            br.responsavel1,
            br.responsavel2,
            br.liberacao AS lib_base,
            br.integracao AS int_base,
            br.conferencia AS conf_base,
            br.status     AS status_base,
            ci.mes,
            ci.ano,
            ci.liberacao   AS lib_snap,
            ci.integracao  AS int_snap,
            ci.conferencia AS conf_snap,
            ci.status      AS status_snap
        FROM base_responsaveis br
        LEFT JOIN controle_integracao ci
          ON ci.modulo = br.modulo
         AND ci.cod    = br.cod
         AND ci.mes    = %s
         AND ci.ano    = %s
        WHERE br.modulo IN ('Folha', 'Fiscal', 'Financeiro', 'Banco')
        ORDER BY br.modulo, br.cod
    """

    with get_conn() as conn:
        cur = conn.cursor(dictionary=True)

        # 1) só o tempo da query
        t0 = time.perf_counter()
        cur.execute(sql, (mes, ano))
        rows = cur.fetchall()
        t1 = time.perf_counter()

    dt = t1 - t0
    print(f"Linhas retornadas: {len(rows)}")
    print(f"Tempo da query JOIN: {_fmt(dt)}\n")
    return dt, len(rows)


def testar_contagem_tabelas():
    """
    Só pra ter noção de volume das duas principais tabelas.
    """
    print("=== TESTE 5: Contagem de linhas nas tabelas principais ===")
    with get_conn() as conn:
        cur = conn.cursor()

        for tabela in ("base_responsaveis", "controle_integracao"):
            t0 = time.perf_counter()
            cur.execute(f"SELECT COUNT(*) FROM {tabela}")
            (qtd,) = cur.fetchone()
            t1 = time.perf_counter()
            print(f"{tabela}: {qtd} linhas (tempo: {_fmt(t1 - t0)})")
    print()


def main():
    print("===================================")
    print("  BENCHMARK DE VELOCIDADE DO BANCO ")
    print("===================================\n")

    t_conn = testar_conexao()
    t_sel = testar_select_simples()
    t_many_total, t_many_media = testar_selects_mesma_conexao(n=50)
    t_join, n_rows = testar_join_painel_extra(mes=11, ano=2025)
    testar_contagem_tabelas()

    print("=========== RESUMO ===========")
    print(f"Conexão única          : {_fmt(t_conn)}")
    print(f"SELECT 1 (nova conex.) : {_fmt(t_sel)}")
    print(f"50 SELECT 1 mesma conn : {_fmt(t_many_total)} (média {_fmt(t_many_media)} por SELECT)")
    print(f"JOIN painel_extra (11/2025): {_fmt(t_join)} com {n_rows} linhas")
    print("===============================")


if __name__ == "__main__":
    main()
