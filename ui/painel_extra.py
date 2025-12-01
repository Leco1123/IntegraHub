# ui/painel_extra.py

from __future__ import annotations

from typing import List, Dict, Optional
import csv
from datetime import date  # ⬅️ USADO PARA DEFINIR MÊS/ANO PADRÃO

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import (
    QDialog,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QLineEdit,
    QComboBox,
    QTableWidget,
    QTableWidgetItem,
    QAbstractItemView,
    QHeaderView,
    QFileDialog,
    QMessageBox,
    QTabWidget,
    QFrame,
)

from PySide6.QtCharts import (
    QChart,
    QChartView,
    QBarSeries,
    QBarSet,
    QBarCategoryAxis,
    QPieSeries,
    QValueAxis,
)

from db import get_conn
# IMPORTA o inicializador de snapshot do controle (versão otimizada em SQL)
from ui.controle_integracao import db_init_snapshot_periodo


# ============================================================
# NORMALIZAÇÃO / STATUS
# ============================================================

def _norm(txt: str | None) -> str:
    """Normaliza texto de etapa (liberação/integração/conferência)."""
    if txt is None:
        return ""
    t = str(txt).strip().lower()
    if not t:
        return ""

    # pendente
    if t in {"pendente"}:
        return "pendente"

    # sem movimento
    if t in {"s/m", "sm", "sem movimento", "sem-movimento"}:
        return "sm"

    # não aplicável
    if t in {"não-aplicável", "nao-aplicavel", "nao aplicavel", "n/a"}:
        return "na"

    # concluído / feito / ok
    if t in {"concluido", "concluído", "ok", "feito", "feito."}:
        return "concluido"

    return t


def _etapa_concluida_token(tok: str) -> bool:
    """Token já normalizado (via _norm)."""
    return tok in {"concluido", "sm", "na"}


def _canonical_display_etapa(txt: str | None) -> str:
    """Transforma qualquer texto da etapa numa forma padrão para exibir."""
    t = _norm(txt)
    if not t:
        return ""
    if t == "pendente":
        return "Pendente"
    if t == "sm":
        return "S/M"
    if t == "na":
        return "Não-Aplicável"
    if t == "concluido":
        return "Concluído"
    # se não caiu em nenhum caso, devolve como veio (sem normalize)
    return (txt or "").strip()


def _calc_status_from_etapas(lib: str, integ: str, conf: str) -> str:
    """
    Regras **idênticas** às do controle_integracao:

    - Considera como "feita": Concluído, S/M, Não-Aplicável
    - Status:
        * se as 3 etapas forem "feitas" → Concluído
        * se pelo menos 1 for "feita" → Em andamento
        * nenhuma "feita" → Pendente
    """
    t_lib = _norm(lib)
    t_int = _norm(integ)
    t_conf = _norm(conf)

    lib_ok = _etapa_concluida_token(t_lib)
    int_ok = _etapa_concluida_token(t_int)
    conf_ok = _etapa_concluida_token(t_conf)

    if lib_ok and int_ok and conf_ok:
        return "Concluído"
    if lib_ok or int_ok or conf_ok:
        return "Em andamento"
    return "Pendente"


# ============================================================
# PÁGINA DE BI (UMA POR ABA)
# ============================================================

class BIPagina(QWidget):
    """
    Uma aba do BI.

    - Lê base_responsaveis + snapshot de controle_integracao
    - Sempre para um mês/ano específicos (igual ao controle_integracao)
    - Pode travar o módulo (Folha/Fiscal/Financeiro/Banco) via modulo_lock
    """

    def __init__(self, titulo: str, modulo_lock: Optional[str] = None, parent: QWidget | None = None):
        super().__init__(parent)
        from PySide6 import QtGui

        self.setWindowIcon(QtGui.QIcon("icon.ico"))
        self.titulo = titulo
        self.modulo_lock = modulo_lock  # None = todos os módulos
        self._dados_raw: List[Dict] = []
        self._dados_filtrados: List[Dict] = []

        # ================================
        # PERÍODO PADRÃO = MÊS/ANO ATUAIS
        # ================================
        hoje = date.today()
        self.mes_ref = hoje.month
        self.ano_ref = hoje.year

        self._build_ui()

        # 🔁 PRIMEIRA CARGA + AUTO-REFRESH
        self.refresh_view()             # carrega banco + aplica filtros
        self._setup_refresh_timer()     # configura timer de 30s

    # -------------------- REFRESH / TIMER --------------------

    def _setup_refresh_timer(self) -> None:
        """Configura o timer para atualizar o BI a cada 30 segundos."""
        self._refresh_timer = QTimer(self)
        self._refresh_timer.setInterval(30_000)  # 30 segundos
        self._refresh_timer.timeout.connect(self.refresh_view)
        self._refresh_timer.start()

    def refresh_view(self) -> None:
        """
        Recarrega os dados do banco para o mês/ano atual
        e reaplica os filtros/KPIs/tabela.
        """
        self._carregar_dados_do_banco()
        self._aplicar_filtros()

    # -------------------- UI --------------------

    def _card_metric(self, titulo: str) -> QFrame:
        frame = QFrame()
        frame.setStyleSheet(
            """
            QFrame {
                background-color: #005B8A;
                border-radius: 4px;
            }
            """
        )
        v = QVBoxLayout(frame)
        v.setContentsMargins(10, 10, 10, 10)
        v.setSpacing(2)

        lbl_val = QLabel("0")
        lbl_val.setStyleSheet("color:white; font-size:22pt; font-weight:800;")
        lbl_val.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)

        lbl_txt = QLabel(titulo)
        lbl_txt.setStyleSheet("color:white; font-size:9pt;")
        lbl_txt.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)

        v.addWidget(lbl_val)
        v.addWidget(lbl_txt)

        # guardo a label do valor para atualizar depois
        frame.lbl_val = lbl_val  # type: ignore[attr-defined]
        return frame

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(8)

        # Título da aba
        lbl_titulo = QLabel(self.titulo, self)
        lbl_titulo.setStyleSheet("font-size: 13pt; font-weight: bold;")
        root.addWidget(lbl_titulo)

        # ---------- Filtros ----------

        filtros = QHBoxLayout()
        filtros.setSpacing(8)

        self.edit_busca = QLineEdit()
        self.edit_busca.setPlaceholderText("Código ou Empresa...")

        self.combo_modulo = QComboBox()
        self.combo_modulo.addItems(["Todos", "Folha", "Fiscal", "Financeiro", "Banco"])
        if self.modulo_lock:
            self.combo_modulo.setCurrentText(self.modulo_lock)
            self.combo_modulo.setEnabled(False)

        self.combo_status = QComboBox()
        self.combo_status.addItems(["Todos", "Pendente", "Em andamento", "Concluído"])

        # Mês/Ano para bater com controle_integracao
        self.combo_mes = QComboBox()
        for m in range(1, 13):
            self.combo_mes.addItem(f"{m:02d}")
        # default = mês atual
        self.combo_mes.setCurrentText(f"{self.mes_ref:02d}")

        self.combo_ano = QComboBox()
        for a in range(2024, 2031):
            self.combo_ano.addItem(str(a))
        # default = ano atual
        self.combo_ano.setCurrentText(str(self.ano_ref))

        btn_aplicar = QPushButton("Aplicar")
        btn_limpar = QPushButton("Limpar")

        filtros.addWidget(QLabel("Buscar:"))
        filtros.addWidget(self.edit_busca, stretch=2)

        filtros.addWidget(QLabel("Módulo:"))
        filtros.addWidget(self.combo_modulo)

        filtros.addWidget(QLabel("Status:"))
        filtros.addWidget(self.combo_status)

        filtros.addWidget(QLabel("Mês:"))
        filtros.addWidget(self.combo_mes)

        filtros.addWidget(QLabel("Ano:"))
        filtros.addWidget(self.combo_ano)

        filtros.addWidget(btn_aplicar)
        filtros.addWidget(btn_limpar)

        root.addLayout(filtros)

        # ---------- Métricas + % + gráficos ----------

        top = QHBoxLayout()
        top.setSpacing(12)

        # Coluna esquerda: cards
        col_cards = QVBoxLayout()
        col_cards.setSpacing(10)

        self.card_empresas: QFrame = self._card_metric("Empresas")      # type: ignore[assignment]
        self.card_integradas: QFrame = self._card_metric("Integradas")  # type: ignore[assignment]
        self.card_pendentes: QFrame = self._card_metric("Pendentes")    # type: ignore[assignment]

        col_cards.addWidget(self.card_empresas)
        col_cards.addWidget(self.card_integradas)
        col_cards.addWidget(self.card_pendentes)

        # % integradas / pendentes
        self.lbl_perc_integradas = QLabel("0% Integradas")
        self.lbl_perc_pendentes = QLabel("0% Pendentes")
        self.lbl_perc_integradas.setStyleSheet("color:#00A0FF; font-size:16pt; font-weight:800;")
        self.lbl_perc_pendentes.setStyleSheet("color:#00A0FF; font-size:10pt; font-weight:700;")

        col_cards.addSpacing(4)
        col_cards.addWidget(self.lbl_perc_integradas)
        col_cards.addWidget(self.lbl_perc_pendentes)
        col_cards.addStretch()

        top.addLayout(col_cards, stretch=1)

        # Coluna direita: dois gráficos
        col_grafs = QHBoxLayout()
        col_grafs.setSpacing(10)

        # Gráfico de barras (pendentes por módulo)
        self.chart_barras = QChart()
        self.chart_barras.setTitle("Pendentes por módulo (mês/ano selecionados)")
        self.chart_barras.legend().setVisible(False)

        self.view_barras = QChartView(self.chart_barras)
        self.view_barras.setRenderHint(QPainter.Antialiasing)

        # Gráfico de pizza (integradas x pendentes)
        self.chart_pizza = QChart()
        self.chart_pizza.setTitle("Integradas x Pendentes")

        self.view_pizza = QChartView(self.chart_pizza)
        self.view_pizza.setRenderHint(QPainter.Antialiasing)

        col_grafs.addWidget(self.view_barras, stretch=1)
        col_grafs.addWidget(self.view_pizza, stretch=1)

        top.addLayout(col_grafs, stretch=2)

        root.addLayout(top, stretch=2)

        # ---------- Tabela ----------

        lbl_tab = QLabel("Pendentes (registros filtrados não concluídos)")
        lbl_tab.setStyleSheet("font-size:9pt; font-weight:bold;")
        root.addWidget(lbl_tab)

        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels(
            ["Módulo", "Cód", "Empresa", "Mês", "Ano", "Status", "Situação (Lib/Int/Conf)"]
        )
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSortingEnabled(True)

        header = self.table.horizontalHeader()
        header.setStretchLastSection(True)
        header.setSectionResizeMode(QHeaderView.Interactive)

        root.addWidget(self.table, stretch=3)

        # ---------- Botões ----------

        hbtn = QHBoxLayout()
        self.btn_recarregar = QPushButton("Recarregar banco")
        self.btn_exportar = QPushButton("Exportar CSV (aba atual)")

        hbtn.addWidget(self.btn_recarregar)
        hbtn.addWidget(self.btn_exportar)
        hbtn.addStretch()

        root.addLayout(hbtn)

        # conexões
        btn_aplicar.clicked.connect(self._aplicar_filtros)
        btn_limpar.clicked.connect(self._limpar_filtros)

        self.edit_busca.returnPressed.connect(self._aplicar_filtros)
        self.combo_modulo.currentTextChanged.connect(self._aplicar_filtros)
        self.combo_status.currentTextChanged.connect(self._aplicar_filtros)

        # quando trocar mês/ano → recarrega do banco e refiltra
        self.combo_mes.currentTextChanged.connect(self._on_periodo_changed)
        self.combo_ano.currentTextChanged.connect(self._on_periodo_changed)

        self.btn_recarregar.clicked.connect(self._recarregar_banco)
        self.btn_exportar.clicked.connect(self._exportar_csv)

    # -------------------- DADOS DO BANCO --------------------

    def _on_periodo_changed(self):
        # sempre usa o mesmo fluxo do refresh padrão
        self.refresh_view()

    def _carregar_dados_do_banco(self):
        """
        Lê os dados como o controle_integracao enxerga:

        - Garante snapshot do mês/ano via db_init_snapshot_periodo (SQL otimizado)
        - Parte de base_responsaveis (1 linha por empresa/módulo)
        - Faz LEFT JOIN com controle_integracao **do mês/ano selecionados**
        - Se existir snapshot em controle_integracao, usa etapas/status de lá
        - Se não existir snapshot, usa os campos da base_responsaveis e recalcula o status
        """
        try:
            mes_ref = int(self.combo_mes.currentText())
            ano_ref = int(self.combo_ano.currentText())
        except ValueError:
            # fallback: volta para o período padrão (mês/ano atuais)
            mes_ref = self.mes_ref
            ano_ref = self.ano_ref

        # Garante snapshot completo do período (usa função otimizada do controle)
        try:
            db_init_snapshot_periodo(mes_ref, ano_ref)
        except Exception as e:
            QMessageBox.critical(
                self,
                "Erro",
                f"Erro ao inicializar snapshot de controle_integracao para {mes_ref:02d}/{ano_ref}:\n{e}",
            )
            # mesmo com erro, ainda tenta carregar algo (pelo menos da base)
        try:
            with get_conn() as conn:
                cur = conn.cursor(dictionary=True)
                cur.execute(
                    """
                    SELECT
                        br.modulo,
                        br.cod,
                        br.empresa,
                        br.responsavel1,
                        br.responsavel2,
                        -- etapas na base
                        br.liberacao AS lib_base,
                        br.integracao AS int_base,
                        br.conferencia AS conf_base,
                        br.status     AS status_base,

                        -- snapshot do mês/ano em controle_integracao (se existir)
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
                    """,
                    (mes_ref, ano_ref),
                )
                rows = cur.fetchall()
        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Erro ao carregar dados do banco:\n{e}")
            rows = []

        dados: List[Dict] = []
        for r in rows:
            modulo = (r.get("modulo") or "").strip()
            cod = (r.get("cod") or "").strip()
            emp = (r.get("empresa") or "").strip()
            if not cod and not emp:
                continue

            # usa snapshot se existir, senão base
            lib = r.get("lib_snap")
            integ = r.get("int_snap")
            conf = r.get("conf_snap")
            status_snap = (r.get("status_snap") or "").strip()

            if lib is None:
                lib = r.get("lib_base")
            if integ is None:
                integ = r.get("int_base")
            if conf is None:
                conf = r.get("conf_base")

            # mes/ano: se não houver snapshot, assume o filtro atual
            mes = r.get("mes") if r.get("mes") is not None else mes_ref
            ano = r.get("ano") if r.get("ano") is not None else ano_ref

            lib_disp = _canonical_display_etapa(lib)
            integ_disp = _canonical_display_etapa(integ)
            conf_disp = _canonical_display_etapa(conf)

            if status_snap:
                status_final = status_snap
            else:
                status_final = _calc_status_from_etapas(lib_disp, integ_disp, conf_disp)

            dados.append(
                {
                    "modulo": modulo,
                    "cod": cod,
                    "empresa": emp,
                    "mes": mes,
                    "ano": ano,
                    "liberacao": lib_disp,
                    "integracao": integ_disp,
                    "conferencia": conf_disp,
                    "status": status_final,
                }
            )

        self._dados_raw = dados

    def _recarregar_banco(self):
        # usa o mesmo fluxo do auto-refresh, mas com feedback visual
        self.refresh_view()
        QMessageBox.information(self, "Recarregar", "Dados recarregados do banco (base + controle_integracao).")

    # -------------------- FILTROS / KPIs / GRÁFICOS --------------------

    def _limpar_filtros(self):
        self.edit_busca.clear()
        if not self.modulo_lock:
            self.combo_modulo.setCurrentIndex(0)
        self.combo_status.setCurrentIndex(0)
        self._aplicar_filtros()

    def _aplicar_filtros(self):
        busca = self.edit_busca.text().strip().lower()
        f_mod = self.combo_modulo.currentText()
        f_status = self.combo_status.currentText()

        try:
            mes_ref = int(self.combo_mes.currentText())
            ano_ref = int(self.combo_ano.currentText())
        except ValueError:
            # fallback: volta para o período padrão (mês/ano atuais)
            mes_ref = self.mes_ref
            ano_ref = self.ano_ref

        filtrados: List[Dict] = []

        for item in self._dados_raw:
            # garante que está no mês/ano selecionados (deve estar, mas reforçamos)
            if item.get("mes") != mes_ref or item.get("ano") != ano_ref:
                continue

            # módulo travado pela aba
            if self.modulo_lock and item["modulo"] != self.modulo_lock:
                continue

            # módulo do filtro
            if f_mod != "Todos" and item["modulo"] != f_mod:
                continue

            # busca texto
            if busca:
                if busca not in item["cod"].lower() and busca not in item["empresa"].lower():
                    continue

            # status
            if f_status != "Todos" and item["status"] != f_status:
                continue

            filtrados.append(item)

        self._dados_filtrados = filtrados
        self._preencher_tabela()
        self._atualizar_kpis_e_graficos()

    def _preencher_tabela(self):
        pendentes = [it for it in self._dados_filtrados if it["status"] != "Concluído"]

        self.table.setRowCount(len(pendentes))
        for r, item in enumerate(pendentes):
            vals = [
                item["modulo"],
                item["cod"],
                item["empresa"],
                f"{item['mes']:02d}",
                str(item["ano"]),
                item["status"],
                f"{item['liberacao']} / {item['integracao']} / {item['conferencia']}",
            ]
            for c, v in enumerate(vals):
                self.table.setItem(r, c, QTableWidgetItem(str(v)))
        self.table.resizeColumnsToContents()

    def _atualizar_kpis_e_graficos(self):
        # KPIs
        if not self._dados_filtrados:
            total_empresas = 0
            integradas = 0
        else:
            # empresas distintas por (modulo, cod) no filtro
            chaves = {(it["modulo"], it["cod"]) for it in self._dados_filtrados}
            total_empresas = len(chaves)
            integradas = sum(1 for it in self._dados_filtrados if it["status"] == "Concluído")

        pendentes = max(total_empresas - integradas, 0)

        # Atualiza cards
        self.card_empresas.lbl_val.setText(str(total_empresas))   # type: ignore[attr-defined]
        self.card_integradas.lbl_val.setText(str(integradas))     # type: ignore[attr-defined]
        self.card_pendentes.lbl_val.setText(str(pendentes))       # type: ignore[attr-defined]

        # Porcentagens
        if total_empresas > 0:
            p_int = round(integradas * 100 / total_empresas)
            p_pend = 100 - p_int
        else:
            p_int = 0
            p_pend = 0

        self.lbl_perc_integradas.setText(f"{p_int}% Integradas")
        self.lbl_perc_pendentes.setText(f"{p_pend}% Pendentes")

        # ----- Gráfico de barras: pendentes por módulo -----
        self.chart_barras.removeAllSeries()
        if self.chart_barras.axisX():
            self.chart_barras.removeAxis(self.chart_barras.axisX())
        if self.chart_barras.axisY():
            self.chart_barras.removeAxis(self.chart_barras.axisY())

        if self._dados_filtrados:
            cont_mod: Dict[str, int] = {}
            for it in self._dados_filtrados:
                if it["status"] == "Concluído":
                    continue
                mod = it["modulo"] or "—"
                cont_mod[mod] = cont_mod.get(mod, 0) + 1

            if cont_mod:
                series = QBarSeries()
                bar_set = QBarSet("Pendentes")
                categorias = []

                for mod, qtd in sorted(cont_mod.items()):
                    categorias.append(mod)
                    bar_set.append(qtd)

                series.append(bar_set)
                self.chart_barras.addSeries(series)

                axis_x = QBarCategoryAxis()
                axis_x.append(categorias)
                self.chart_barras.addAxis(axis_x, Qt.AlignBottom)
                series.attachAxis(axis_x)

                axis_y = QValueAxis()
                axis_y.setLabelFormat("%d")
                axis_y.setTitleText("Qtd.")
                self.chart_barras.addAxis(axis_y, Qt.AlignLeft)
                series.attachAxis(axis_y)

        # ----- Gráfico de pizza: integradas x pendentes -----
        self.chart_pizza.removeAllSeries()
        serie_pizza = QPieSeries()
        if total_empresas > 0:
            serie_pizza.append("Integradas", max(integradas, 0))
            serie_pizza.append("Pendentes", max(pendentes, 0))
        self.chart_pizza.addSeries(serie_pizza)

    # -------------------- EXPORTAR CSV --------------------

    def _exportar_csv(self):
        if not self._dados_filtrados:
            QMessageBox.information(self, "Exportar", "Não há dados filtrados para exportar.")
            return

        path, _ = QFileDialog.getSaveFileName(
            self,
            "Salvar BI em CSV",
            "bi_painel_extra.csv",
            "Arquivos CSV (*.csv)",
        )
        if not path:
            return

        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f, delimiter=";")
                writer.writerow(
                    [
                        "Módulo",
                        "Cód",
                        "Empresa",
                        "Mês",
                        "Ano",
                        "Liberação",
                        "Integração",
                        "Conferência",
                        "Status",
                    ]
                )
                for it in self._dados_filtrados:
                    writer.writerow(
                        [
                            it["modulo"],
                            it["cod"],
                            it["empresa"],
                            f"{it['mes']:02d}",
                            str(it["ano"]),
                            it["liberacao"],
                            it["integracao"],
                            it["conferencia"],
                            it["status"],
                        ]
                    )
            QMessageBox.information(self, "Exportar", "CSV gerado com sucesso.")
        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Erro ao exportar CSV:\n{e}")


# ============================================================
# DIALOG PRINCIPAL (5 ABAS)
# ============================================================

class PainelExtraDialog(QDialog):
    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)

        self.setWindowTitle("IntegraAnalytics")
        self.resize(1200, 700)

        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        lbl_top = QLabel("Painel Extra — BI Dinâmico")
        lbl_top.setAlignment(Qt.AlignCenter)
        lbl_top.setStyleSheet("font-size: 16pt; font-weight: 800;")
        layout.addWidget(lbl_top)

        self.tabs = QTabWidget()
        layout.addWidget(self.tabs, stretch=1)

        # Abas (Geral + por módulo)
        page_geral = BIPagina("Geral (Todos os módulos)", modulo_lock=None)
        self.tabs.addTab(page_geral, "Geral")

        page_folha = BIPagina("Folha", modulo_lock="Folha")
        self.tabs.addTab(page_folha, "Folha")

        page_fiscal = BIPagina("Fiscal", modulo_lock="Fiscal")
        self.tabs.addTab(page_fiscal, "Fiscal")

        page_financeiro = BIPagina("Financeiro", modulo_lock="Financeiro")
        self.tabs.addTab(page_financeiro, "Financeiro")

        page_banco = BIPagina("Banco", modulo_lock="Banco")
        self.tabs.addTab(page_banco, "Banco")

        # Botão fechar embaixo
        hbtn = QHBoxLayout()
        hbtn.addStretch()
        btn_fechar = QPushButton("Fechar")
        btn_fechar.clicked.connect(self.close)
        hbtn.addWidget(btn_fechar)
        layout.addLayout(hbtn)
