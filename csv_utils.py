# csv_utils.py
import pandas as pd
import unicodedata
from pathlib import Path


def remover_acentos(texto):
    """Remove acentos de uma string (seguro para None e não-strings)."""
    if isinstance(texto, str):
        nfkd = unicodedata.normalize('NFKD', texto)
        return ''.join(c for c in nfkd if not unicodedata.combining(c))
    return texto


def carregar_csv_seguro(caminho, sep=";"):
    """
    Carrega um CSV testando automaticamente os encodings mais comuns no Windows.
    Tenta utf-8, latin1 e cp1252.
    """
    encodings_teste = ["utf-8", "latin1", "cp1252"]

    caminho = Path(caminho)

    if not caminho.exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {caminho}")

    ultimo_erro = None

    for enc in encodings_teste:
        try:
            print(f"[csv_utils] Tentando ler '{caminho}' com encoding: {enc}")
            df = pd.read_csv(caminho, encoding=enc, sep=sep, dtype=str)
            print(f"[csv_utils] Arquivo carregado com sucesso usando: {enc}")
            return df
        except Exception as e:
            print(f"[csv_utils] Falhou com {enc}: {e}")
            ultimo_erro = e

    raise ValueError(
        f"Não foi possível ler o arquivo '{caminho}' com os encodings "
        f"testados. Último erro: {ultimo_erro}"
    )


def carregar_cfop(caminho="CFOP_PAINEL.csv", remover_acento=False, sep=";"):
    """
    Carrega o arquivo CFOP_PAINEL.csv com segurança, removendo espaços
    e, opcionalmente, acentos.
    """
    try:
        df = carregar_csv_seguro(caminho, sep=sep)

        # Limpa espaços antes/depois
        df = df.applymap(lambda x: x.strip() if isinstance(x, str) else x)

        if remover_acento:
            df = df.applymap(remover_acentos)

        return df

    except Exception as erro:
        print(f"[csv_utils] Erro ao carregar CFOP: {erro}")
        return None
