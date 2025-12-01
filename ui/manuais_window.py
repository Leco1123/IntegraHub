from __future__ import annotations

from typing import Optional, List
import json
from pathlib import Path
from datetime import datetime  # <-- NOVO

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QMessageBox,
    QListWidget,
    QListWidgetItem,
    QTextEdit,
    QAbstractItemView,
    QHeaderView,
    QFileDialog,
    QScrollArea,
    QInputDialog,
)

import cfop_service
import lanc_fiscal_service
import folha_service


POP_PATHS_FILE = Path("pop_paths.json")
SUPORTE_FILE = Path("suporte_integradocs.json")  # <-- NOVO


class ManuaisWindow(QDialog):
    """
    Abas do Painel:
    MANUAIS | SUPORTE | CFOP | FOLHA | LANC FISCAL
    """

    def __init__(self, parent: Optional[QDialog] = None, user_id: Optional[int] = None):
        super().__init__(parent)
        from PySide6 import QtGui

        self.setWindowIcon(QtGui.QIcon("croc_icon.ico"))
        self.user_id = user_id or getattr(parent, "user_id", None)

        self.setWindowTitle("IntegraDocs")
        self.resize(1100, 650)
        self.setSizeGripEnabled(False)

        # CFOP
        self._cfop_df = None
        self._favoritos_cache: List[str] = []

        # Folha
        self._folha1_df = None
        self._folha2_df = None

        # Lanc Fiscal
        self._lanc_fiscal_df = None

        # POPs dinâmicos (lista de dicts: {"titulo": str, "arquivo": str})
        self._pops: List[dict] = []
        self._load_pop_paths()

        # Suporte / chamados
        self._tickets: List[dict] = []         # <-- NOVO
        self._load_support_tickets()           # <-- NOVO

        layout_principal = QVBoxLayout(self)

        # ---------------------------------- TABS ----------------------------------
        self.tabs = QTabWidget(self)
        layout_principal.addWidget(self.tabs)

        self._build_tab_manuais()
        self._build_tab_suporte()   # <-- NOVO: nova aba ENTRE manuais e cfop
        self._build_tab_cfop()
        self._build_tab_folha()
        self._build_tab_lanc_fiscal()

        self.tabs.setCurrentIndex(0)

    # =========================================================================
    # POP PATHS - PERSISTÊNCIA EM JSON (LISTA DE POPs)
    # =========================================================================
    def _load_pop_paths(self):
        """
        Carrega pop_paths.json.

        Aceita dois formatos:
        - NOVO:   lista de dicts [{"titulo": "...", "arquivo": "..."}, ...]
        - ANTIGO: dict {"folha": "...", "fiscal": "...", "banco": "...", "financeiro": "..."}
        """
        self._pops = []

        if not POP_PATHS_FILE.exists():
            return

        try:
            data = json.loads(POP_PATHS_FILE.read_text(encoding="utf-8"))
        except Exception:
            return

        # Formato novo (lista de dicts)
        if isinstance(data, list):
            for item in data:
                if not isinstance(item, dict):
                    continue
                titulo = item.get("titulo")
                arquivo = item.get("arquivo")
                if titulo and arquivo:
                    self._pops.append(
                        {
                            "titulo": str(titulo),
                            "arquivo": str(arquivo),
                        }
                    )
            return

        # Formato antigo (dict por módulo) → converte para lista
        if isinstance(data, dict):
            mapa = {
                "folha": "POP - Folha",
                "fiscal": "POP - Fiscal/Tri",
                "banco": "POP - Banco",
                "financeiro": "POP - Financeiro",
            }
            for chave, titulo in mapa.items():
                caminho = data.get(chave)
                if caminho:
                    self._pops.append(
                        {
                            "titulo": titulo,
                            "arquivo": str(caminho),
                        }
                    )

    def _save_pop_paths(self):
        """Salva a lista de POPs no formato novo (lista de dicts)."""
        try:
            POP_PATHS_FILE.write_text(
                json.dumps(self._pops, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except Exception as e:
            QMessageBox.warning(self, "Aviso", f"Não foi possível salvar os POPs:\n{e}")

    # =========================================================================
    # SUPORTE - PERSISTÊNCIA EM JSON (CHAMADOS)
    # =========================================================================
    def _load_support_tickets(self):
        """Carrega os chamados de suporte do arquivo JSON."""
        self._tickets = []
        if not SUPORTE_FILE.exists():
            return

        try:
            data = json.loads(SUPORTE_FILE.read_text(encoding="utf-8"))
        except Exception:
            return

        if isinstance(data, list):
            for t in data:
                if isinstance(t, dict):
                    self._tickets.append(t)

    def _save_support_tickets(self):
        """Salva a lista de chamados."""
        try:
            SUPORTE_FILE.write_text(
                json.dumps(self._tickets, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except Exception as e:
            QMessageBox.warning(self, "Aviso", f"Não foi possível salvar os chamados:\n{e}")

    # =========================================================================
    # HELPERS GENÉRICOS
    # =========================================================================
    def _escolher_arquivo_csv(self, titulo: str) -> Optional[str]:
        caminho, _ = QFileDialog.getOpenFileName(
            self,
            titulo,
            "",
            "Arquivos CSV (*.csv);;Todos os arquivos (*.*)",
        )
        if not caminho:
            return None
        return caminho

    def _escolher_arquivo_pdf(self, titulo: str) -> Optional[str]:
        caminho, _ = QFileDialog.getOpenFileName(
            self,
            titulo,
            "",
            "Arquivos PDF (*.pdf);;Todos os arquivos (*.*)",
        )
        if not caminho:
            return None
        return caminho

    # =========================================================================
    # ABA MANUAIS / POPs (DINÂMICA)
    # =========================================================================
    def _build_tab_manuais(self):
        tab = QDialog(self)

        # Layout principal (vertical)
        layout = QVBoxLayout(tab)
        layout.setAlignment(Qt.AlignTop)

        # Título
        lbl = QLabel("MANUAIS / POPs", tab)
        lbl.setAlignment(Qt.AlignCenter)
        lbl.setStyleSheet("font-weight: bold; font-size: 16px; margin-bottom: 10px;")
        layout.addWidget(lbl)

        # Texto de apoio
        txt = QTextEdit(tab)
        txt.setReadOnly(True)
        txt.setMaximumHeight(60)
        txt.setStyleSheet("background: transparent; border: none;")
        txt.setHtml(
            """
            <p style="text-align:center;">
                Selecione um POP abaixo para visualizar o passo a passo do processo.<br>
                Você também pode importar novos PDFs de POP, editar ou excluir cada um.
            </p>
            """
        )
        layout.addWidget(txt)

        # Área com SCROLL para os POPs
        scroll = QScrollArea(tab)
        scroll.setWidgetResizable(True)

        container = QDialog()
        self.pops_layout = QVBoxLayout(container)
        self.pops_layout.setAlignment(Qt.AlignHCenter | Qt.AlignTop)
        self.pops_layout.setContentsMargins(0, 0, 0, 0)
        self.pops_layout.setSpacing(10)

        scroll.setWidget(container)
        layout.addWidget(scroll, stretch=1)

        # Rodapé com botão de importação
        importar_layout = QHBoxLayout()
        importar_layout.setAlignment(Qt.AlignHCenter)

        btn_importar_pop = QPushButton("Importar novo POP (PDF)", tab)
        btn_importar_pop.clicked.connect(self._importar_novo_pop)

        importar_layout.addWidget(btn_importar_pop)
        layout.addLayout(importar_layout)

        # Monta os POPs iniciais
        self._rebuild_pop_buttons()

        self.tabs.addTab(tab, "MANUAIS")

    def _rebuild_pop_buttons(self):
        """
        Limpa e recria todos os POPs na tela, com botões:
        [ Abrir POP ]  [Editar]  [Excluir]
        """
        while self.pops_layout.count():
            item = self.pops_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

        if not self._pops:
            lbl = QLabel(
                "Nenhum POP configurado ainda.\n"
                "Use o botão abaixo para importar o primeiro PDF."
            )
            lbl.setAlignment(Qt.AlignCenter)
            self.pops_layout.addWidget(lbl)
            return

        for idx, pop in enumerate(self._pops):
            titulo = pop.get("titulo", "POP sem nome")
            caminho = pop.get("arquivo", "")

            row_widget = QDialog()
            row_layout = QHBoxLayout(row_widget)
            row_layout.setContentsMargins(0, 0, 0, 0)
            row_layout.setSpacing(8)
            row_layout.setAlignment(Qt.AlignHCenter)

            # Botão principal: Abrir POP
            btn_open = QPushButton(titulo)
            btn_open.setMinimumWidth(260)
            btn_open.setMinimumHeight(35)
            btn_open.clicked.connect(
                lambda _, path=caminho, name=titulo: self._abrir_pop(path, name)
            )

            # Botão editar (trocar PDF e/ou nome)
            btn_edit = QPushButton("Editar")
            btn_edit.setFixedHeight(30)
            btn_edit.clicked.connect(lambda _, i=idx: self._editar_pop(i))

            # Botão excluir
            btn_del = QPushButton("Excluir")
            btn_del.setFixedHeight(30)
            btn_del.clicked.connect(lambda _, i=idx: self._excluir_pop(i))

            row_layout.addWidget(btn_open)
            row_layout.addWidget(btn_edit)
            row_layout.addWidget(btn_del)

            self.pops_layout.addWidget(row_widget)

        self.pops_layout.addStretch()

    def _importar_novo_pop(self):
        """
        Escolhe um PDF, pergunta o nome do POP, salva no JSON
        e recria a lista de POPs.
        """
        caminho = self._escolher_arquivo_pdf("Selecionar PDF do POP")
        if not caminho:
            return

        nome_sugestao = Path(caminho).stem.replace("_", " ").strip()
        if not nome_sugestao:
            nome_sugestao = "POP"

        titulo_padrao = f"POP - {nome_sugestao}"

        titulo, ok = QInputDialog.getText(
            self,
            "Nome do POP",
            "Digite o nome que aparecerá no botão:",
            text=titulo_padrao,
        )
        if not ok or not titulo.strip():
            return

        titulo = titulo.strip()

        self._pops.append(
            {
                "titulo": titulo,
                "arquivo": caminho,
            }
        )
        self._save_pop_paths()
        self._rebuild_pop_buttons()

        QMessageBox.information(
            self,
            "POP importado",
            f"O POP '{titulo}' foi configurado com sucesso.",
        )

    def _editar_pop(self, index: int):
        """
        Edita um POP existente:
        - troca o PDF
        - opcionalmente troca o título
        """
        if index < 0 or index >= len(self._pops):
            return

        pop = self._pops[index]
        titulo_atual = pop.get("titulo", "POP")
        caminho_atual = pop.get("arquivo", "")

        # 1) escolher novo PDF
        caminho_novo = self._escolher_arquivo_pdf(
            f"Selecionar novo PDF para '{titulo_atual}'"
        )
        if not caminho_novo:
            return

        # 2) opcionalmente alterar o título
        titulo_novo, ok = QInputDialog.getText(
            self,
            "Editar nome do POP",
            "Nome do POP:",
            text=titulo_atual,
        )
        if not ok or not titulo_novo.strip():
            titulo_novo = titulo_atual
        else:
            titulo_novo = titulo_novo.strip()

        pop["titulo"] = titulo_novo
        pop["arquivo"] = caminho_novo
        self._pops[index] = pop

        self._save_pop_paths()
        self._rebuild_pop_buttons()

        QMessageBox.information(
            self,
            "POP atualizado",
            f"O POP '{titulo_novo}' foi atualizado com sucesso.",
        )

    def _excluir_pop(self, index: int):
        """
        Remove um POP da lista.
        """
        if index < 0 or index >= len(self._pops):
            return

        pop = self._pops[index]
        titulo = pop.get("titulo", "POP")

        resp = QMessageBox.question(
            self,
            "Excluir POP",
            f"Tem certeza que deseja excluir o POP:\n\n{titulo}",
        )
        if resp != QMessageBox.Yes:
            return

        del self._pops[index]
        self._save_pop_paths()
        self._rebuild_pop_buttons()

        QMessageBox.information(
            self,
            "POP excluído",
            f"O POP '{titulo}' foi removido.",
        )

    def _abrir_pop(self, caminho: Optional[str], nome_pop: str):
        """
        Abre um PDF de POP específico.
        """
        if not caminho:
            QMessageBox.information(
                self,
                nome_pop,
                "Este POP ainda não foi configurado.\n"
                "Use o botão 'Importar novo POP (PDF)' para selecionar o arquivo.",
            )
            return

        p = Path(caminho)
        if not p.exists():
            QMessageBox.warning(
                self,
                nome_pop,
                f"O arquivo configurado não foi encontrado:\n{caminho}\n\n"
                "Importe novamente o PDF para esse POP.",
            )
            return

        ok = QDesktopServices.openUrl(QUrl.fromLocalFile(str(p)))
        if not ok:
            QMessageBox.critical(self, nome_pop, "Não foi possível abrir o PDF.")

    # =========================================================================
    # ABA SUPORTE / MELHORIAS - INTEGRADOCS
    # =========================================================================
    def _build_tab_suporte(self):
        tab = QDialog(self)
        layout = QVBoxLayout(tab)
        layout.setAlignment(Qt.AlignTop)

        # Título
        lbl = QLabel("Painel de Suporte / Melhorias - IntegraDocs", tab)
        lbl.setAlignment(Qt.AlignCenter)
        lbl.setStyleSheet("font-weight: bold; font-size: 15px; margin-bottom: 6px;")
        layout.addWidget(lbl)

        # Texto explicativo
        txt = QTextEdit(tab)
        txt.setReadOnly(True)
        txt.setMaximumHeight(70)
        txt.setStyleSheet("background: transparent; border: none;")
        txt.setHtml(
            """
            <p style="text-align:center;">
                Aqui você pode registrar sugestões de melhoria ou problemas encontrados
                nos módulos relacionados ao IntegraDocs.<br>
                Clique em <b>Novo Chamado</b> para abrir uma solicitação ou selecione um
                item na tabela para marcar como resolvido.
            </p>
            """
        )
        layout.addWidget(txt)

        # Barra de botões
        btn_layout = QHBoxLayout()
        btn_layout.setAlignment(Qt.AlignLeft)

        btn_novo = QPushButton("Novo Chamado", tab)
        btn_novo.clicked.connect(self._novo_chamado)

        btn_recarregar = QPushButton("Recarregar", tab)
        btn_recarregar.clicked.connect(self._recarregar_suporte)

        btn_resolver = QPushButton("Marcar como resolvido", tab)
        btn_resolver.clicked.connect(self._marcar_resolvido)

        btn_layout.addWidget(btn_novo)
        btn_layout.addWidget(btn_recarregar)
        btn_layout.addWidget(btn_resolver)

        layout.addLayout(btn_layout)

        # Tabela de chamados
        self.suporte_table = QTableWidget(tab)
        self._estilizar_tabela(self.suporte_table)
        self.suporte_table.setSortingEnabled(False)
        self.suporte_table.cellDoubleClicked.connect(self._abrir_detalhe_chamado)

        layout.addWidget(self.suporte_table)

        # Preenche a tabela com os chamados atuais
        self._popular_tabela_suporte()

        self.tabs.addTab(tab, "SUPORTE")

    def _popular_tabela_suporte(self):
        """Popular a tabela de suporte com base em self._tickets."""
        tabela = self.suporte_table
        tabela.clear()

        colunas = [
            "ID",
            "Título",
            "Módulo",
            "Prioridade",
            "Status",
            "Criado por",
            "Data criação",
        ]
        tabela.setColumnCount(len(colunas))
        tabela.setHorizontalHeaderLabels(colunas)
        tabela.setRowCount(len(self._tickets))

        for row_idx, ticket in enumerate(self._tickets):
            values = [
                ticket.get("id", ""),
                ticket.get("titulo", ""),
                ticket.get("modulo", ""),
                ticket.get("prioridade", ""),
                ticket.get("status", ""),
                ticket.get("criado_por", ""),
                ticket.get("data_criacao", ""),
            ]
            for col_idx, valor in enumerate(values):
                item = QTableWidgetItem("" if valor is None else str(valor))
                item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
                tabela.setItem(row_idx, col_idx, item)

        tabela.resizeColumnsToContents()

    def _novo_chamado(self):
        """Cria um novo chamado de suporte."""
        # Título
        titulo, ok = QInputDialog.getText(
            self,
            "Novo Chamado",
            "Título do chamado:",
        )
        if not ok or not titulo.strip():
            return
        titulo = titulo.strip()

        # Módulo / área relacionada
        modulos = [
            "IntegraDocs",
            "IntegraFlow",
            "IntegraBalanceX",
            "IntegraAnalytics",
            "Outro",
        ]
        modulo, ok = QInputDialog.getItem(
            self,
            "Módulo relacionado",
            "Selecione o módulo relacionado:",
            modulos,
            0,
            False,
        )
        if not ok or not modulo:
            return

        # Prioridade
        prioridades = ["Baixa", "Média", "Alta"]
        prioridade, ok = QInputDialog.getItem(
            self,
            "Prioridade",
            "Nível de prioridade:",
            prioridades,
            1,
            False,
        )
        if not ok or not prioridade:
            return

        # Descrição (multilinha)
        descricao, ok = QInputDialog.getMultiLineText(
            self,
            "Descrição do chamado",
            "Descreva o problema ou sugestão:",
            "",
        )
        if not ok or not descricao.strip():
            return
        descricao = descricao.strip()

        # Gera ID simples sequencial
        novo_id = 1
        if self._tickets:
            try:
                ultimo_id = max(int(t.get("id", 0)) for t in self._tickets)
                novo_id = ultimo_id + 1
            except Exception:
                novo_id = len(self._tickets) + 1

        ticket = {
            "id": novo_id,
            "titulo": titulo,
            "modulo": modulo,
            "prioridade": prioridade,
            "status": "Aberto",
            "descricao": descricao,
            "criado_por": self.user_id if self.user_id is not None else "N/D",
            "data_criacao": datetime.now().strftime("%d/%m/%Y %H:%M"),
        }

        self._tickets.append(ticket)
        self._save_support_tickets()
        self._popular_tabela_suporte()

        QMessageBox.information(
            self,
            "Chamado criado",
            f"Chamado #{novo_id} criado com sucesso.",
        )

    def _recarregar_suporte(self):
        """Recarrega os chamados do arquivo e atualiza a tabela."""
        self._load_support_tickets()
        self._popular_tabela_suporte()

    def _marcar_resolvido(self):
        """Marca o chamado selecionado como resolvido (Fechado)."""
        linha = self.suporte_table.currentRow()
        if linha < 0:
            QMessageBox.information(
                self,
                "Marcar como resolvido",
                "Selecione um chamado na tabela.",
            )
            return

        if linha >= len(self._tickets):
            return

        ticket = self._tickets[linha]
        if ticket.get("status") == "Fechado":
            QMessageBox.information(self, "Chamado", "Este chamado já está fechado.")
            return

        resp = QMessageBox.question(
            self,
            "Confirmar",
            f"Deseja marcar o chamado #{ticket.get('id')} como resolvido?",
        )
        if resp != QMessageBox.Yes:
            return

        ticket["status"] = "Fechado"
        self._tickets[linha] = ticket
        self._save_support_tickets()
        self._popular_tabela_suporte()

    def _abrir_detalhe_chamado(self, row: int, column: int):
        """Mostra os detalhes do chamado (descrição) ao dar duplo clique."""
        if row < 0 or row >= len(self._tickets):
            return

        ticket = self._tickets[row]
        descricao = ticket.get("descricao", "")

        QMessageBox.information(
            self,
            f"Chamado #{ticket.get('id')} - {ticket.get('titulo')}",
            f"Módulo: {ticket.get('modulo')}\n"
            f"Prioridade: {ticket.get('prioridade')}\n"
            f"Status: {ticket.get('status')}\n"
            f"Criado por: {ticket.get('criado_por')}\n"
            f"Data: {ticket.get('data_criacao')}\n\n"
            f"Descrição:\n{descricao}",
        )

    # -------------------------------------------------------------------------
    # CFOP (com favoritos + IMPORTAR CSV)
    # -------------------------------------------------------------------------
    def _build_tab_cfop(self):
        tab = QDialog(self)
        layout = QVBoxLayout(tab)

        # BUSCA
        search_layout = QHBoxLayout()

        lbl_busca = QLabel("Buscar CFOP / descrição:", tab)
        self.cfop_search_edit = QLineEdit(tab)

        btn_buscar = QPushButton("Buscar", tab)
        btn_buscar.clicked.connect(self._filtrar_cfop)

        btn_limpar = QPushButton("Limpar", tab)
        btn_limpar.clicked.connect(self._limpar_filtro_cfop)

        btn_recarregar = QPushButton("Recarregar", tab)
        btn_recarregar.clicked.connect(self._recarregar_cfop)

        btn_importar = QPushButton("Importar CSV", tab)
        btn_importar.clicked.connect(self._importar_cfop)

        search_layout.addWidget(lbl_busca)
        search_layout.addWidget(self.cfop_search_edit)
        search_layout.addWidget(btn_buscar)
        search_layout.addWidget(btn_limpar)
        search_layout.addWidget(btn_recarregar)
        search_layout.addWidget(btn_importar)

        layout.addLayout(search_layout)

        # TABELA
        self.cfop_table = QTableWidget(tab)
        self._estilizar_tabela(self.cfop_table)
        layout.addWidget(self.cfop_table)

        # FAVORITOS
        fav_layout = QVBoxLayout()
        lbl_fav = QLabel("Favoritos", tab)
        lbl_fav.setStyleSheet("font-weight: bold;")

        self.fav_list = QListWidget(tab)

        fav_btn_layout = QHBoxLayout()
        btn_add = QPushButton("Adicionar aos Favoritos", tab)
        btn_add.clicked.connect(self._on_add_favorito)

        btn_rem = QPushButton("Remover", tab)
        btn_rem.clicked.connect(self._on_remove_favorito)

        fav_btn_layout.addWidget(btn_add)
        fav_btn_layout.addWidget(btn_rem)

        fav_layout.addWidget(lbl_fav)
        fav_layout.addWidget(self.fav_list)
        fav_layout.addLayout(fav_btn_layout)

        layout.addLayout(fav_layout)

        self.tabs.addTab(tab, "CFOP")

        self._load_cfop_data()
        self._load_favoritos()

    # -------------------------------------------------------------------------
    # FOLHA (TAB1 + TAB2) + IMPORTAR CSV
    # -------------------------------------------------------------------------
    def _build_tab_folha(self):
        tab = QDialog(self)
        layout = QVBoxLayout(tab)

        # ---------- TABELA 1 (PRINCIPAL) ----------
        lbl1 = QLabel("Folha - Tabela 1 (principal)", tab)
        lbl1.setStyleSheet("font-weight: bold; font-size: 13px;")
        layout.addWidget(lbl1)

        search1_layout = QHBoxLayout()
        lbl_busca1 = QLabel("Buscar:", tab)
        self.f1_search_edit = QLineEdit(tab)

        btn_buscar1 = QPushButton("Buscar", tab)
        btn_buscar1.clicked.connect(self._filtrar_folha_tab1)

        btn_limpar1 = QPushButton("Limpar", tab)
        btn_limpar1.clicked.connect(self._limpar_filtro_folha_tab1)

        btn_recarregar1 = QPushButton("Recarregar", tab)
        btn_recarregar1.clicked.connect(self._recarregar_folha_tab1)

        btn_importar1 = QPushButton("Importar CSV", tab)
        btn_importar1.clicked.connect(self._importar_folha_tab1)

        search1_layout.addWidget(lbl_busca1)
        search1_layout.addWidget(self.f1_search_edit)
        search1_layout.addWidget(btn_buscar1)
        search1_layout.addWidget(btn_limpar1)
        search1_layout.addWidget(btn_recarregar1)
        search1_layout.addWidget(btn_importar1)

        layout.addLayout(search1_layout)

        self.f1_table = QTableWidget(tab)
        self._estilizar_tabela(self.f1_table)
        layout.addWidget(self.f1_table)

        # ---------- TABELA 2 ----------
        lbl2 = QLabel("Folha - Tabela 2", tab)
        lbl2.setStyleSheet("font-weight: bold; font-size: 13px; margin-top: 8px;")
        layout.addWidget(lbl2)

        search2_layout = QHBoxLayout()
        lbl_busca2 = QLabel("Buscar:", tab)
        self.f2_search_edit = QLineEdit(tab)

        btn_buscar2 = QPushButton("Buscar", tab)
        btn_buscar2.clicked.connect(self._filtrar_folha_tab2)

        btn_limpar2 = QPushButton("Limpar", tab)
        btn_limpar2.clicked.connect(self._limpar_filtro_folha_tab2)

        btn_recarregar2 = QPushButton("Recarregar", tab)
        btn_recarregar2.clicked.connect(self._recarregar_folha_tab2)

        btn_importar2 = QPushButton("Importar CSV", tab)
        btn_importar2.clicked.connect(self._importar_folha_tab2)

        search2_layout.addWidget(lbl_busca2)
        search2_layout.addWidget(self.f2_search_edit)
        search2_layout.addWidget(btn_buscar2)
        search2_layout.addWidget(btn_limpar2)
        search2_layout.addWidget(btn_recarregar2)
        search2_layout.addWidget(btn_importar2)

        layout.addLayout(search2_layout)

        self.f2_table = QTableWidget(tab)
        self._estilizar_tabela(self.f2_table)
        layout.addWidget(self.f2_table)

        self.tabs.addTab(tab, "FOLHA")

        # carrega as duas tabelas
        self._load_folha_tab1()
        self._load_folha_tab2()

    # -------------------------------------------------------------------------
    # LANC FISCAL + IMPORTAR CSV
    # -------------------------------------------------------------------------
    def _build_tab_lanc_fiscal(self):
        tab = QDialog(self)
        layout = QVBoxLayout(tab)

        lbl = QLabel("Lançamentos Fiscais", tab)
        lbl.setStyleSheet("font-weight: bold; font-size: 14px;")
        layout.addWidget(lbl)

        search_layout = QHBoxLayout()

        lbl_busca = QLabel("Buscar:", tab)
        self.lf_search_edit = QLineEdit(tab)

        btn_buscar = QPushButton("Buscar", tab)
        btn_buscar.clicked.connect(self._filtrar_lanc_fiscal)

        btn_limpar = QPushButton("Limpar", tab)
        btn_limpar.clicked.connect(self._limpar_filtro_lanc_fiscal)

        btn_recarregar = QPushButton("Recarregar", tab)
        btn_recarregar.clicked.connect(self._recarregar_lanc_fiscal)

        btn_importar = QPushButton("Importar CSV", tab)
        btn_importar.clicked.connect(self._importar_lanc_fiscal)

        search_layout.addWidget(lbl_busca)
        search_layout.addWidget(self.lf_search_edit)
        search_layout.addWidget(btn_buscar)
        search_layout.addWidget(btn_limpar)
        search_layout.addWidget(btn_recarregar)
        search_layout.addWidget(btn_importar)

        layout.addLayout(search_layout)

        self.lf_table = QTableWidget(tab)
        self._estilizar_tabela(self.lf_table)
        layout.addWidget(self.lf_table)

        self.tabs.addTab(tab, "LANC FISCAL")

        self._load_lanc_fiscal()

    # -------------------------------------------------------------------------
    # ESTILO COM SCROLLBAR DECENTE
    # -------------------------------------------------------------------------
    def _estilizar_tabela(self, tabela: QTableWidget):
        tabela.setAlternatingRowColors(True)
        tabela.setSelectionBehavior(QAbstractItemView.SelectRows)
        tabela.setEditTriggers(QAbstractItemView.NoEditTriggers)
        tabela.setSortingEnabled(True)

        tabela.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel)
        tabela.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        tabela.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        tabela.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        tabela.setSizeAdjustPolicy(QAbstractItemView.AdjustToContents)

        header = tabela.horizontalHeader()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(QHeaderView.Interactive)

    # -------------------------------------------------------------------------
    # CFOP - LOAD / FILTER
    # -------------------------------------------------------------------------
    def _load_cfop_data(self, reload=False):
        try:
            if reload:
                df = cfop_service.recarregar_cfop(remover_acento=True)
            else:
                df = cfop_service.listar_cfops()

            self._cfop_df = df
            self._popular_tabela(self.cfop_table, df)

        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Erro ao carregar CFOP:\n{e}")

    def _filtrar_cfop(self):
        if self._cfop_df is None:
            return
        txt = self.cfop_search_edit.text().strip().lower()
        if not txt:
            self._popular_tabela(self.cfop_table, self._cfop_df)
            return
        df = self._cfop_df[
            self._cfop_df.apply(lambda r: any(txt in str(v).lower() for v in r.values), axis=1)
        ]
        self._popular_tabela(self.cfop_table, df)

    def _limpar_filtro_cfop(self):
        self.cfop_search_edit.clear()
        if self._cfop_df is not None:
            self._popular_tabela(self.cfop_table, self._cfop_df)

    def _recarregar_cfop(self):
        self._load_cfop_data(reload=True)

    # -------------------------------------------------------------------------
    # FOLHA TAB1 / TAB2 - LOAD / FILTER
    # -------------------------------------------------------------------------
    def _load_folha_tab1(self, reload=False):
        try:
            if reload:
                df = folha_service.recarregar_folha_tab1()
            else:
                df = folha_service.listar_folha_tab1()

            self._folha1_df = df
            self._popular_tabela(self.f1_table, df)

        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Erro ao carregar Folha_tab1:\n{e}")

    def _load_folha_tab2(self, reload=False):
        try:
            if reload:
                df = folha_service.recarregar_folha_tab2()
            else:
                df = folha_service.listar_folha_tab2()

            self._folha2_df = df
            self._popular_tabela(self.f2_table, df)

        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Erro ao carregar Folha_tab2:\n{e}")

    def _filtrar_folha_tab1(self):
        if self._folha1_df is None:
            return
        txt = self.f1_search_edit.text().strip().lower()
        if not txt:
            self._popular_tabela(self.f1_table, self._folha1_df)
            return
        df = self._folha1_df[
            self._folha1_df.apply(lambda r: any(txt in str(v).lower() for v in r.values), axis=1)
        ]
        self._popular_tabela(self.f1_table, df)

    def _limpar_filtro_folha_tab1(self):
        self.f1_search_edit.clear()
        if self._folha1_df is not None:
            self._popular_tabela(self.f1_table, self._folha1_df)

    def _recarregar_folha_tab1(self):
        self._load_folha_tab1(reload=True)

    def _filtrar_folha_tab2(self):
        if self._folha2_df is None:
            return
        txt = self.f2_search_edit.text().strip().lower()
        if not txt:
            self._popular_tabela(self.f2_table, self._folha2_df)
            return
        df = self._folha2_df[
            self._folha2_df.apply(lambda r: any(txt in str(v).lower() for v in r.values), axis=1)
        ]
        self._popular_tabela(self.f2_table, df)

    def _limpar_filtro_folha_tab2(self):
        self.f2_search_edit.clear()
        if self._folha2_df is not None:
            self._popular_tabela(self.f2_table, self._folha2_df)

    def _recarregar_folha_tab2(self):
        self._load_folha_tab2(reload=True)

    # -------------------------------------------------------------------------
    # LANC FISCAL - LOAD / FILTER
    # -------------------------------------------------------------------------
    def _load_lanc_fiscal(self, reload=False):
        try:
            if reload:
                df = lanc_fiscal_service.recarregar_lanc_fiscal()
            else:
                df = lanc_fiscal_service.listar_lanc_fiscal()

            self._lanc_fiscal_df = df
            self._popular_tabela(self.lf_table, df)

        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Erro ao carregar Lanc Fiscal:\n{e}")

    def _filtrar_lanc_fiscal(self):
        if self._lanc_fiscal_df is None:
            return
        txt = self.lf_search_edit.text().strip().lower()
        if not txt:
            self._popular_tabela(self.lf_table, self._lanc_fiscal_df)
            return
        df = self._lanc_fiscal_df[
            self._lanc_fiscal_df.apply(lambda r: any(txt in str(v).lower() for v in r.values), axis=1)
        ]
        self._popular_tabela(self.lf_table, df)

    def _limpar_filtro_lanc_fiscal(self):
        self.lf_search_edit.clear()
        if self._lanc_fiscal_df is not None:
            self._popular_tabela(self.lf_table, self._lanc_fiscal_df)

    def _recarregar_lanc_fiscal(self):
        self._load_lanc_fiscal(reload=True)

    # -------------------------------------------------------------------------
    # FUNÇÃO GENÉRICA PARA POPULAR TABELA
    # -------------------------------------------------------------------------
    def _popular_tabela(self, tabela: QTableWidget, df):
        tabela.clear()
        tabela.setRowCount(len(df))
        tabela.setColumnCount(len(df.columns))
        tabela.setHorizontalHeaderLabels(list(df.columns))

        for row_idx, (_, row) in enumerate(df.iterrows()):
            for col_idx, valor in enumerate(row):
                item = QTableWidgetItem("" if valor is None else str(valor))
                item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
                tabela.setItem(row_idx, col_idx, item)

        tabela.resizeColumnsToContents()

    # -------------------------------------------------------------------------
    # CFOP FAVORITOS
    # -------------------------------------------------------------------------
    def _load_favoritos(self):
        self._favoritos_cache.clear()
        self.fav_list.clear()

        try:
            fn = getattr(cfop_service, "get_favoritos", None)
            if fn and self.user_id:
                favs = fn(self.user_id)
                for fav in favs:
                    txt = self._format_fav(fav)
                    self._favoritos_cache.append(txt)
                    self.fav_list.addItem(txt)
        except Exception as e:
            print("Erro favoritos:", e)

    def _format_fav(self, fav):
        if isinstance(fav, str):
            return fav
        if isinstance(fav, dict):
            return f"{fav.get('codigo', '')} - {fav.get('descricao', '')}".strip(" -")
        if isinstance(fav, (list, tuple)) and len(fav) >= 2:
            return f"{fav[0]} - {fav[1]}".strip(" -")
        return str(fav)

    def _on_add_favorito(self):
        linha = self.cfop_table.currentRow()
        if linha < 0:
            return

        codigo_item = self.cfop_table.item(linha, 0)
        desc_item = self.cfop_table.item(linha, 1) if self.cfop_table.columnCount() > 1 else None

        codigo = codigo_item.text() if codigo_item else ""
        descricao = desc_item.text() if desc_item else ""

        texto = f"{codigo} - {descricao}".strip(" -")
        if not texto or texto in self._favoritos_cache:
            return

        self._favoritos_cache.append(texto)
        self.fav_list.addItem(texto)

        try:
            fn = getattr(cfop_service, "add_favorito", None)
            if fn and self.user_id:
                fn(self.user_id, codigo, descricao)
        except Exception:
            pass

    def _on_remove_favorito(self):
        item = self.fav_list.currentItem()
        if not item:
            return

        texto = item.text()
        self.fav_list.takeItem(self.fav_list.row(item))

        try:
            self._favoritos_cache.remove(texto)
        except ValueError:
            pass

        try:
            fn = getattr(cfop_service, "remove_favorito", None)
            if fn and self.user_id:
                codigo = texto.split(" - ")[0]
                fn(self.user_id, codigo)
        except Exception:
            pass

    # -------------------------------------------------------------------------
    # IMPORTAR CSV → BANCO (por aba)
    # -------------------------------------------------------------------------
    def _importar_cfop(self):
        caminho = self._escolher_arquivo_csv("Importar CSV de CFOP")
        if not caminho:
            return
        try:
            total = cfop_service.importar_cfop_csv(caminho)
            QMessageBox.information(
                self,
                "Importar CFOP",
                f"Importação concluída com sucesso.\nRegistros importados: {total}",
            )
            self._load_cfop_data(reload=True)
        except Exception as e:
            QMessageBox.critical(self, "Erro ao importar CFOP", str(e))

    def _importar_folha_tab1(self):
        caminho = self._escolher_arquivo_csv("Importar CSV Folha - Tabela 1")
        if not caminho:
            return
        try:
            total = folha_service.importar_folha_tab1_csv(caminho)
            QMessageBox.information(
                self,
                "Importar Folha Tab1",
                f"Importação concluída com sucesso.\nRegistros importados: {total}",
            )
            self._load_folha_tab1(reload=True)
        except Exception as e:
            QMessageBox.critical(self, "Erro ao importar Folha Tab1", str(e))

    def _importar_folha_tab2(self):
        caminho = self._escolher_arquivo_csv("Importar CSV Folha - Tabela 2")
        if not caminho:
            return
        try:
            total = folha_service.importar_folha_tab2_csv(caminho)
            QMessageBox.information(
                self,
                "Importar Folha Tab2",
                f"Importação concluída com sucesso.\nRegistros importados: {total}",
            )
            self._load_folha_tab2(reload=True)
        except Exception as e:
            QMessageBox.critical(self, "Erro ao importar Folha Tab2", str(e))

    def _importar_lanc_fiscal(self):
        caminho = self._escolher_arquivo_csv("Importar CSV Lançamentos Fiscais")
        if not caminho:
            return
        try:
            total = lanc_fiscal_service.importar_lanc_fiscal_csv(caminho)
            QMessageBox.information(
                self,
                "Importar Lançamentos Fiscais",
                f"Importação concluída com sucesso.\nRegistros importados: {total}",
            )
            self._load_lanc_fiscal(reload=True)
        except Exception as e:
            QMessageBox.critical(self, "Erro ao importar Lançamentos Fiscais", str(e))
