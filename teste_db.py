from db import get_conn
from mysql.connector import pooling
import time

def test_pool():
    print("=== TESTE DE POOL ===")

    # 1) Teste básico: abrir conexão
    try:
        conn = get_conn()
        print("1) Conexão inicial OK!")
        conn.close()
    except Exception as e:
        print("1) ERRO na conexão inicial:", e)
        return

    # 2) Teste de múltiplas conexões do pool
    print("\nAbrindo 5 conexões do pool...")
    conns = []

    try:
        for i in range(5):
            c = get_conn()
            conns.append(c)
            print(f"   Conexão {i+1} OK")

        print("\n2) POOL FUNCIONANDO!")

    except Exception as e:
        print("2) ERRO no POOL:", e)

    finally:
        for c in conns:
            try:
                c.close()
            except:
                pass

    # 3) Teste de SELECT real
    print("\nExecutando SELECT 1...")
    try:
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("SELECT 1")
        print("3) SELECT OK:", cur.fetchone())
        conn.close()
    except Exception as e:
        print("3) ERRO no SELECT:", e)

    print("\n=== FIM DO TESTE ===")


if __name__ == "__main__":
    test_pool()
    input("\nPressione ENTER para sair...")
