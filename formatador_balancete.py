import xlwings as xw
from tkinter import Tk, messagebox, BooleanVar
from tkinter.filedialog import askopenfilename
from tkinter import ttk
import threading
import os


# --- Função de processamento do Excel ---
def concatenar_cabecalho_rapido(remover_cabecalho=False):
    arquivo = askopenfilename(
        title="Selecione o arquivo Excel",
        filetypes=[("Excel files", "*.xlsx *.xlsm")]
    )
    if not arquivo:
        messagebox.showwarning("Aviso", "Nenhum arquivo selecionado.")
        return

    app = None
    wb = None
    try:
        app = xw.App(visible=False)
        app.display_alerts = False
        app.screen_updating = False
        app.calculation = 'manual'

        wb = app.books.open(arquivo)
        ws = wb.sheets[0]

        # --- Remove mesclas ---
        try:
            ws.api.UsedRange.UnMerge()
        except Exception as e:
            print(f"⚠️ Erro ao desfazer mesclas: {e}")

        valores = ws.used_range.value

        # --- Remove quebras de linha ---
        for i, linha in enumerate(valores):
            for j, val in enumerate(linha):
                if isinstance(val, str):
                    valores[i][j] = val.replace("\n", " ").strip()

        # --- Concatenações existentes ---
        valores[0][1] = f"{valores[0][12] or ''} {valores[0][13] or ''}".strip()
        valores[0][12] = None
        valores[0][13] = None

        valores[1][0] = f"{valores[1][0] or ''} {valores[1][1] or ''}".strip()
        valores[1][1] = f"{valores[1][5] or ''} {valores[1][7] or ''}".strip()
        valores[1][5] = None
        valores[1][7] = None
        valores[1][2] = f"{valores[1][11] or ''} {valores[1][13] or ''}".strip()
        valores[1][11] = None
        valores[1][13] = None

        valores[2][0] = f"{valores[2][0] or ''} {valores[2][1] or ''}".strip()
        valores[2][1] = f"{valores[2][6] or ''} {valores[2][7] or ''}".strip()
        valores[2][6] = None
        valores[2][7] = None
        valores[2][2] = f"{valores[2][8] or ''} {valores[2][9] or ''}".strip()
        valores[2][8] = None
        valores[2][9] = None
        valores[2][3] = f"{valores[2][11] or ''} {valores[2][12] or ''}".strip()
        valores[2][11] = None
        valores[2][12] = None

        valores[3][0] = f"{valores[3][0] or ''} {valores[3][1] or ''}".strip()
        valores[3][1] = f"{valores[3][5] or ''} {valores[3][6] or ''}".strip()
        valores[3][5] = None
        valores[3][6] = None
        valores[3][2] = f"{valores[3][7] or ''} {valores[3][8] or ''}".strip()
        valores[3][7] = None
        valores[3][8] = None
        valores[3][3] = f"{valores[3][12] or ''} {valores[3][13] or ''}".strip()
        valores[3][12] = None
        valores[3][13] = None

        valores[5][0] = f"{valores[5][0] or ''} {valores[5][1] or ''}".strip()
        valores[5][1] = None

        linha_inicial = 7

        def mover_lista(orig_idx, dest_idx):
            col_valores = [valores[i][orig_idx] for i in range(linha_inicial - 1, len(valores))]
            col_valores = [v for v in col_valores if v not in (None, "")]
            for i, v in enumerate(col_valores):
                valores[linha_inicial - 1 + i][dest_idx] = v
                valores[linha_inicial - 1 + i][orig_idx] = None

        mover_lista(2, 1)
        if valores[linha_inicial - 1][3] not in (None, ""):
            valores[linha_inicial - 1][4] = valores[linha_inicial - 1][3]
            valores[linha_inicial - 1][3] = None
        mover_lista(4, 2)
        if valores[linha_inicial - 1][8] not in (None, ""):
            valores[linha_inicial - 1][7] = valores[linha_inicial - 1][8]
            valores[linha_inicial - 1][8] = None
        mover_lista(6, 3)
        mover_lista(9, 4)
        mover_lista(11, 5)
        mover_lista(12, 6)
        mover_lista(13, 7)

        ws.used_range.value = valores

        ws.range("D7").value = "S. Inicial"
        ws.range("G7").value = "S. Movimento"
        ws.range("H7").value = "S. Final"

        used = ws.api.UsedRange
        used.Font.Size = 11
        used.RowHeight = 20

        # --- CONVERSÃO DE STRING PARA NÚMERO E ORDENAÇÃO POR TOTAL D:H ---
        coluna = ws.range("C:C").value
        linha_inicio = None
        linha_fim = None
        for i, valor in enumerate(coluna, start=1):
            if valor == "CLIENTES" and linha_inicio is None:
                linha_inicio = i
            if valor == "OUTRAS CONTAS A RECEBER":
                linha_fim = i
                break

        if linha_inicio and linha_fim and linha_fim > linha_inicio:
            intervalo = ws.range(f"C{linha_inicio + 1}:H{linha_fim - 1}")
            valores_intervalo = intervalo.value

            # Garantir lista de listas
            if not isinstance(valores_intervalo[0], list):
                valores_intervalo = [valores_intervalo]

            # Converter D:H (índices 1 a 5) de string para float
            for linha in valores_intervalo:
                for j in range(1, 6):
                    val = linha[j]
                    if isinstance(val, str):
                        try:
                            linha[j] = float(val.replace(",", "."))
                        except Exception:
                            pass

            # Ordenar linhas pelo total de D:H
            valores_intervalo.sort(
                key=lambda linha: sum(
                    [v if isinstance(v, (int, float)) else 0 for v in linha[1:6]]
                )
            )

            intervalo.value = valores_intervalo

        # --- Congelar painel ---
        app.visible = True
        ws.activate()
        ws.range("A8").select()
        app.api.ActiveWindow.FreezePanes = False
        app.api.ActiveWindow.FreezePanes = True
        app.visible = False

        # --- Remover cabeçalho se selecionado ---
        if remover_cabecalho:
            ws.range("1:6").delete()

        # --- Copiar formatação da coluna A ---
        used_range = ws.used_range
        num_rows = used_range.rows.count
        num_cols = used_range.columns.count
        coluna_a_range = ws.range((1, 1), (num_rows, 1)).api

        for col in range(2, num_cols + 1):
            destino_range = ws.range((1, col), (num_rows, col)).api
            coluna_a_range.Copy()
            destino_range.PasteSpecial(Paste=-4122)

        base, ext = os.path.splitext(arquivo)
        saida = f"{base}_formatado{ext}"
        wb.save(saida)

        messagebox.showinfo("Sucesso", f"Arquivo atualizado e salvo:\n{saida}")

    except Exception as e:
        messagebox.showerror("Erro", str(e))
    finally:
        if wb:
            wb.close()
        if app:
            app.quit()


# --- Thread para não travar a interface Tk ---
def rodar_em_thread(remover_cabecalho_var):
    threading.Thread(
        target=concatenar_cabecalho_rapido,
        args=(remover_cabecalho_var.get(),),
        daemon=True
    ).start()


# --- Janela principal do formatador (SEM SENHA) ---
def abrir_janela_principal():
    janela = Tk()
    janela.title("IntegraBalanceX – Formatador de Balancete")

    # Ícone igual ao painel (coloca o icon.ico na mesma pasta do script)
    try:
        janela.iconbitmap("croc_icon.ico")
    except Exception:
        # se não achar o ícone, só ignora
        pass

    # ---------- ESTILO DARK TIPO PAINEL ----------
    bg_main = "#080C12"
    bg_card = "#0E141F"
    fg_title = "#FFFFFF"
    fg_text = "#AEB6C1"
    accent = "#1E90FF"
    btn_bg = "#1E90FF"
    btn_fg = "#FFFFFF"

    janela.configure(bg=bg_main)
    janela.geometry("460x220")
    janela.resizable(False, False)

    # Centralizar na tela
    janela.update_idletasks()
    w = janela.winfo_width()
    h = janela.winfo_height()
    sw = janela.winfo_screenwidth()
    sh = janela.winfo_screenheight()
    x = int((sw - w) / 2)
    y = int((sh - h) / 2)
    janela.geometry(f"{w}x{h}+{x}+{y}")

    # Usar ttk com tema próprio
    style = ttk.Style(janela)
    style.theme_use("clam")

    style.configure(
        "Card.TFrame",
        background=bg_card,
        borderwidth=3,
        relief="solid"
    )
    style.configure(
        "Title.TLabel",
        background=bg_card,
        foreground=fg_title,
        font=("Segoe UI", 12, "bold")
    )
    style.configure(
        "Text.TLabel",
        background=bg_card,
        foreground=fg_text,
        font=("Segoe UI", 9)
    )
    style.configure(
        "TCheckbutton",
        background=bg_card,
        foreground=fg_text,
        font=("Segoe UI", 9)
    )
    style.map(
        "Accent.TButton",
        background=[("!disabled", btn_bg), ("pressed", "#0f70d0"), ("active", "#2a9cff")],
        foreground=[("!disabled", btn_fg)],
    )
    style.configure(
        "Accent.TButton",
        font=("Segoe UI", 10, "bold"),
        padding=6
    )

    # ---------- LAYOUT ----------
    root_frame = ttk.Frame(janela, style="Card.TFrame")
    root_frame.place(relx=0.5, rely=0.5, anchor="center", width=420, height=180)

    # Título
    lbl_title = ttk.Label(
        root_frame,
        text="IntegraBalanceX",
        style="Title.TLabel"
    )
    lbl_title.pack(anchor="w", padx=18, pady=(14, 2))

    # Subtítulo
    lbl_sub = ttk.Label(
        root_frame,
        text="Formatador rápido de balancete em Excel.",
        style="Text.TLabel"
    )
    lbl_sub.pack(anchor="w", padx=18, pady=(0, 8))

    # Linha horizontal fake (como no painel)
    div = ttk.Separator(root_frame, orient="horizontal")
    div.pack(fill="x", padx=18, pady=(0, 10))

    # Checkbox
    remover_cabecalho_var = BooleanVar(value=False)
    check = ttk.Checkbutton(
        root_frame,
        text="Remover cabeçalho (linhas 1 a 6)",
        variable=remover_cabecalho_var,
        style="TCheckbutton"
    )
    check.pack(anchor="w", padx=18, pady=(0, 12))

    # Botão principal
    botao = ttk.Button(
        root_frame,
        text="Selecionar e processar Excel",
        style="Accent.TButton",
        command=lambda: rodar_em_thread(remover_cabecalho_var)
    )
    botao.pack(anchor="e", padx=18, pady=(0, 12))

    janela.mainloop()


# Função de entrada para usar no Painel
def abrir_formatador_balancete():
    abrir_janela_principal()


if __name__ == "__main__":
    # Execução direta (fora do painel)
    abrir_formatador_balancete()
