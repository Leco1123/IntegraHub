# ui/controle_integracao.py

from __future__ import annotations

from typing import List, Dict, Tuple
from datetime import date  # ⬅️ USADO PARA DEFINIR MÊS/ANO DE VIGÊNCIA

import pandas as pd
from PySide6.QtCore import Qt, QTimer  # ⬅️ ADICIONADO QTimer
from PySide6.QtWidgets import (
    QDialog,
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
    QMessageBox,
    QFileDialog,
)

from db import get_conn


# ============================================================
# FUNÇÕES DE BANCO (VERSÕES OTIMIZADAS)
# ============================================================


def _db_load_base_responsaveis_conn(conn, modulo: str) -> List[Dict]:
    """
    Versão interna que usa uma CONEXÃO JÁ ABERTA.
    Usada pelo ControleIntegracao para evitar abrir conexão toda hora.
    """
    cur = conn.cursor(dictionary=True)
    cur.execute(
        """
        SELECT
            cod,
            empresa,
            responsavel1,
            responsavel2,
            COALESCE(prioridade, 'Média') AS prioridade,
            status,
            liberacao,
            integracao,
            conferencia
        FROM base_responsaveis
        WHERE modulo = %s
        ORDER BY cod, empresa
        """,
        (modulo,),
    )
    return cur.fetchall()


def db_load_base_responsaveis(modulo: str) -> List[Dict]:
    """
    Versão pública (usada pela BaseResponsaveisDialog).
    Aqui ela ainda abre a própria conexão, mas internamente
    usa o helper que aceita uma conexão.
    """
    with get_conn() as conn:
        return _db_load_base_responsaveis_conn(conn, modulo)


def _db_load_controle_integracao_conn(
    conn, periodo_mes: int, periodo_ano: int
) -> Dict[Tuple[str, str], Dict]:
    """
    Versão interna que usa conexão já aberta.
    """
    cur = conn.cursor(dictionary=True)
    cur.execute(
        """
        SELECT
            modulo,
            cod,
            mes,
            ano,
            liberacao,
            integracao,
            conferencia,
            status,
            prioridade
        FROM controle_integracao
        WHERE mes = %s AND ano = %s
        """,
        (periodo_mes, periodo_ano),
    )
    rows = cur.fetchall()

    dados: Dict[Tuple[str, str], Dict] = {}
    for r in rows:
        key = (r["modulo"], r["cod"])
        dados[key] = {
            "liberacao": (r.get("liberacao") or "").strip(),
            "integracao": (r.get("integracao") or "").strip(),
            "conferencia": (r.get("conferencia") or "").strip(),
            "status": (r.get("status") or "").strip(),
            "prioridade": (r.get("prioridade") or "").strip() or "Média",
        }
    return dados


def db_load_controle_integracao(periodo_mes: int, periodo_ano: int) -> Dict[Tuple[str, str], Dict]:
    """
    Versão pública, compatível com outros usos.
    """
    with get_conn() as conn:
        return _db_load_controle_integracao_conn(conn, periodo_mes, periodo_ano)


def _db_init_snapshot_periodo_conn(conn, periodo_mes: int, periodo_ano: int) -> None:
    """
    Versão OTIMIZADA usando SQL set-based (SEM loop Python linha a linha):

    - Insere em controle_integracao TODAS as combinações (modulo, cod)
      que estão em base_responsaveis e ainda não existem para o período.
    - Atualiza prioridade apenas onde estiver vazia, usando a da base_responsaveis.
    """
    cur = conn.cursor()

    # 1) INSERE snapshots que ainda não existem
    cur.execute(
        """
        INSERT INTO controle_integracao
            (modulo, cod, mes, ano,
             liberacao, integracao, conferencia, status, prioridade, updated_at)
        SELECT
            br.modulo,
            br.cod,
            %s AS mes,
            %s AS ano,
            '' AS liberacao,
            '' AS integracao,
            '' AS conferencia,
            'Pendente' AS status,
            COALESCE(br.prioridade, 'Média') AS prioridade,
            NOW() AS updated_at
        FROM base_responsaveis br
        WHERE
            br.cod IS NOT NULL
            AND br.cod <> ''
            AND NOT EXISTS (
                SELECT 1
                FROM controle_integracao ci
                WHERE ci.modulo = br.modulo
                  AND ci.cod = br.cod
                  AND ci.mes = %s
                  AND ci.ano = %s
            )
        """,
        (periodo_mes, periodo_ano, periodo_mes, periodo_ano),
    )

    # 2) ATUALIZA prioridade somente onde estiver vazia,
    #    usando a prioridade da base_responsaveis
    cur.execute(
        """
        UPDATE controle_integracao ci
        JOIN (
            SELECT
                modulo,
                cod,
                COALESCE(prioridade, 'Média') AS prioridade_base
            FROM base_responsaveis
            WHERE cod IS NOT NULL AND cod <> ''
        ) br
          ON br.modulo = ci.modulo
         AND br.cod    = ci.cod
        SET ci.prioridade = COALESCE(NULLIF(ci.prioridade, ''), br.prioridade_base)
        WHERE ci.mes = %s AND ci.ano = %s
        """,
        (periodo_mes, periodo_ano),
    )

    conn.commit()


def db_init_snapshot_periodo(periodo_mes: int, periodo_ano: int) -> None:
    """
    Versão OTIMIZADA em SQL:

    - Garante que, para o mês/ano informados, exista uma linha em controle_integracao
      para cada (modulo, cod) da base_responsaveis.
    - NÃO faz loop em Python; faz tudo em 2 queries grandes.

    Requisitos:
    - controle_integracao com chave única (PRIMARY KEY ou UNIQUE)
      em (modulo, cod, mes, ano).
    """

    with get_conn() as conn:
        cur = conn.cursor()

        # 1) Insere apenas os que ainda NÃO existem no snapshot desse mês/ano
        cur.execute(
            """
            INSERT INTO controle_integracao
                (modulo, cod, mes, ano,
                 liberacao, integracao, conferencia, status, prioridade, updated_at)
            SELECT
                br.modulo,
                br.cod,
                %s AS mes,
                %s AS ano,
                '' AS liberacao,
                '' AS integracao,
                '' AS conferencia,
                'Pendente' AS status,
                COALESCE(br.prioridade, 'Média') AS prioridade,
                NOW() AS updated_at
            FROM base_responsaveis br
            LEFT JOIN controle_integracao ci
                  ON ci.modulo = br.modulo
                 AND ci.cod    = br.cod
                 AND ci.mes    = %s
                 AND ci.ano    = %s
            WHERE br.cod IS NOT NULL
              AND br.cod <> ''
              AND ci.modulo IS NULL
            """,
            (periodo_mes, periodo_ano, periodo_mes, periodo_ano),
        )

        # 2) Garante prioridade preenchida pra todo mundo desse mês/ano
        cur.execute(
            """
            UPDATE controle_integracao ci
            JOIN base_responsaveis br
              ON br.modulo = ci.modulo
             AND br.cod    = ci.cod
            SET ci.prioridade = COALESCE(
                    NULLIF(ci.prioridade, ''),
                    COALESCE(br.prioridade, 'Média')
                )
            WHERE ci.mes = %s
              AND ci.ano = %s
            """,
            (periodo_mes, periodo_ano),
        )

        conn.commit()


def db_replace_base_responsaveis(modulo: str, registros: List[Dict]) -> None:
    """
    Apaga e reinsere toda a base do módulo em base_responsaveis.

    Espera uma lista de dicts com as chaves:
    Cod, Empresa, P1, P2, Status, Liberacao, Integracao, Conferencia

    (prioridade fica a cargo de outro fluxo, padrão = 'Média')
    """

    cleaned: List[Dict] = []
    seen = set()
    duplicates = set()

    for r in registros:
        cod = (r.get("Cod") or "").strip()
        emp = (r.get("Empresa") or "").strip()
        p1 = (r.get("P1") or "").strip()
        p2 = (r.get("P2") or "").strip()
        status = (r.get("Status") or "").strip()
        lib = (r.get("Liberacao") or "").strip()
        integ = (r.get("Integracao") or "").strip()
        conf = (r.get("Conferencia") or "").strip()

        # linha totalmente vazia → ignora
        if not cod and not emp:
            continue

        key = (modulo, cod)
        if key in seen:
            duplicates.add(cod)
            continue
        seen.add(key)

        cleaned.append(
            {
                "Cod": cod,
                "Empresa": emp,
                "P1": p1,
                "P2": p2,
                "Status": status,
                "Liberacao": lib,
                "Integracao": integ,
                "Conferencia": conf,
            }
        )

    if duplicates:
        cods_txt = ", ".join(sorted(duplicates))
        raise ValueError(
            f"Foram encontrados códigos duplicados para o módulo {modulo}:\n"
            f"{cods_txt}\n\n"
            "Mantenha apenas um registro por código e tente salvar novamente."
        )

    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM base_responsaveis WHERE modulo = %s", (modulo,))
        if cleaned:
            sql = """
                INSERT INTO base_responsaveis
                    (modulo, cod, empresa, responsavel1, responsavel2,
                     status, liberacao, integracao, conferencia, prioridade)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,'Média')
            """
            data = [
                (
                    modulo,
                    r["Cod"],
                    r["Empresa"],
                    r["P1"],
                    r["P2"],
                    r["Status"],
                    r["Liberacao"],
                    r["Integracao"],
                    r["Conferencia"],
                )
                for r in cleaned
            ]
            cur.executemany(sql, data)
        conn.commit()


def db_upsert_controle_integracao(
    modulo: str,
    cod: str,
    mes: int,
    ano: int,
    liberacao: str,
    integracao: str,
    conferencia: str,
    status: str,
    prioridade: str = "Média",
) -> None:
    """
    Grava/atualiza uma linha em controle_integracao.
    Chave: (modulo, cod, mes, ano).
    """
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO controle_integracao
                (modulo, cod, mes, ano,
                 liberacao, integracao, conferencia, status, prioridade, updated_at)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,NOW())
            ON DUPLICATE KEY UPDATE
                liberacao   = VALUES(liberacao),
                integracao  = VALUES(integracao),
                conferencia = VALUES(conferencia),
                status      = VALUES(status),
                prioridade  = VALUES(prioridade),
                updated_at  = NOW()
            """,
            (modulo, cod, mes, ano, liberacao, integracao, conferencia, status, prioridade),
        )
        conn.commit()


def db_delete_controle_integracao(modulo: str, cod: str, mes: int, ano: int) -> None:
    """
    Remove uma linha específica do snapshot mensal (sem apagar da base_responsaveis).
    """
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            DELETE FROM controle_integracao
            WHERE modulo = %s AND cod = %s AND mes = %s AND ano = %s
            """,
            (modulo, cod, mes, ano),
        )
        conn.commit()


# ============================================================
# CONTROLE DE INTEGRAÇÃO
# ============================================================


class ControleIntegracao(QDialog):
    """
    Tela principal de Controle de Integração.

    - Lê a base_responsaveis (Folha/Fiscal/Financeiro/Banco)
    - Gera/mescla snapshot mensal na tabela controle_integracao
    - Permite concluir/reverter etapas (Liberação/Integração/Conferência)
      respeitando a regra de dependência
    - Atualiza a tabela controle_integracao para uso no BI (Painel Extra)
    """

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setWindowTitle("IntegraFlow")
        self.resize(1100, 650)

        self._dados: List[Dict] = []
        self._dados_filtrados: List[Dict] = []

        # ====================================================
        # PERÍODO DEFAULT: MÊS/ANO ATUAIS (MÊS DE VIGÊNCIA)
        # ====================================================
        hoje = date.today()
        self.periodo_mes = hoje.month
        self.periodo_ano = hoje.year

        from PySide6 import QtGui
        self.setWindowIcon(QtGui.QIcon("croc_icon.ico"))

        self._build_ui()

        # 🔁 PRIMEIRA CARGA + AUTO-REFRESH
        self.refresh_view()           # carrega dados e aplica filtros
        self._setup_refresh_timer()   # configura timer de 30s

    def _setup_refresh_timer(self) -> None:
        """Configura o timer para atualizar o painel a cada 30 segundos."""
        self._refresh_timer = QTimer(self)
        self._refresh_timer.setInterval(30_000)  # 30 segundos
        self._refresh_timer.timeout.connect(self.refresh_view)
        self._refresh_timer.start()

    # -------------------- UI --------------------

    def _build_ui(self):
        layout = QVBoxLayout(self)

        lbl_titulo = QLabel("Controle de Integração", self)
        lbl_titulo.setAlignment(Qt.AlignCenter)
        lbl_titulo.setStyleSheet("font-size: 16px; font-weight: bold;")
        layout.addWidget(lbl_titulo)

        # filtros
        filtros = QHBoxLayout()

        lbl_emp = QLabel("Empresa:")
        self.edit_empresa = QLineEdit()
        self.edit_empresa.setPlaceholderText("Buscar por código ou nome...")

        lbl_periodo = QLabel("Período:")
        self.combo_mes = QComboBox()
        self.combo_mes.addItems(
            ["01", "02", "03", "04", "05", "06",
             "07", "08", "09", "10", "11", "12"]
        )
        self.combo_mes.setCurrentText(f"{self.periodo_mes:02d}")

        self.combo_ano = QComboBox()
        self.combo_ano.addItems([str(a) for a in range(2024, 2031)])
        self.combo_ano.setCurrentText(str(self.periodo_ano))

        lbl_mod = QLabel("Módulo:")
        self.combo_modulo = QComboBox()
        self.combo_modulo.addItems(["Todos", "Folha", "Fiscal", "Financeiro", "Banco"])

        lbl_pri = QLabel("Prioridade:")
        self.combo_prioridade = QComboBox()
        self.combo_prioridade.addItems(["Todas", "Top 10", "Alta", "Média", "Baixa"])

        lbl_st = QLabel("Status:")
        self.combo_status = QComboBox()
        self.combo_status.addItems(["Todos", "Pendente", "Em andamento", "Concluído"])

        btn_filtrar = QPushButton("Aplicar")
        btn_limpar = QPushButton("Limpar")
        self.btn_refresh = QPushButton("Atualizar")  # ⬅️ BOTÃO DE REFRESH

        filtros.addWidget(lbl_emp)
        filtros.addWidget(self.edit_empresa, stretch=2)

        filtros.addWidget(lbl_periodo)
        filtros.addWidget(self.combo_mes)
        filtros.addWidget(self.combo_ano)

        filtros.addWidget(lbl_mod)
        filtros.addWidget(self.combo_modulo)

        filtros.addWidget(lbl_pri)
        filtros.addWidget(self.combo_prioridade)

        filtros.addWidget(lbl_st)
        filtros.addWidget(self.combo_status)

        filtros.addWidget(btn_filtrar)
        filtros.addWidget(btn_limpar)
        filtros.addWidget(self.btn_refresh)  # ⬅️ NO LAYOUT

        layout.addLayout(filtros)

        # tabela principal
        self.table = QTableWidget()
        self.table.setColumnCount(10)
        self.table.setHorizontalHeaderLabels([
            "Cod", "Empresa", "Prioridade", "P1", "P2",
            "Módulo", "Status", "Liberação", "Integração", "Conferência"
        ])
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSortingEnabled(True)

        header = self.table.horizontalHeader()
        header.setStretchLastSection(True)
        header.setSectionResizeMode(QHeaderView.Interactive)

        layout.addWidget(self.table)

        # botões
        hbtn = QHBoxLayout()
        self.btn_concluir = QPushButton("Concluir atividade")
        self.btn_reverter = QPushButton("Reverter atividade")
        self.btn_excluir = QPushButton("Excluir tarefa (snapshot)")
        self.btn_base = QPushButton("Base")
        self.btn_fechar = QPushButton("Fechar")

        hbtn.addWidget(self.btn_concluir)
        hbtn.addWidget(self.btn_reverter)
        hbtn.addWidget(self.btn_excluir)
        hbtn.addStretch()
        hbtn.addWidget(self.btn_base)
        hbtn.addWidget(self.btn_fechar)

        layout.addLayout(hbtn)

        # conexões
        btn_filtrar.clicked.connect(self._aplicar_filtro)
        btn_limpar.clicked.connect(self._limpar_filtro)
        self.btn_refresh.clicked.connect(self.refresh_view)  # ⬅️ REFRESH MANUAL

        self.btn_concluir.clicked.connect(self._concluir_tarefa)
        self.btn_reverter.clicked.connect(self._reverter_tarefa)
        self.btn_excluir.clicked.connect(self._excluir_tarefa)
        self.btn_base.clicked.connect(self._abrir_base_responsaveis)
        self.btn_fechar.clicked.connect(self.close)

        self.table.cellDoubleClicked.connect(lambda *_: self._concluir_tarefa())

        self.combo_mes.currentTextChanged.connect(self._periodo_changed)
        self.combo_ano.currentTextChanged.connect(self._periodo_changed)

    # -------------------- FUNÇÕES AUXILIARES DE STATUS --------------------

    def _canonical_etapa(self, valor: str) -> str:
        """
        Normaliza texto de etapa (Liberação/Integração/Conferência)
        para um dos estados oficiais:
        - "" (vazio)
        - "Pendente"
        - "Concluído"
        - "S/M"
        - "Não-Aplicável"
        """
        v = (valor or "").strip()
        if not v:
            return ""

        low = v.lower()

        if low in ("pendente",):
            return "Pendente"
        if low in ("concluido", "concluído", "ok", "feito"):
            return "Concluído"
        if low in ("s/m", "sm", "sem movimento", "sem-movimento"):
            return "S/M"
        if low in (
            "não-aplicável",
            "nao-aplicavel",
            "não aplicável",
            "nao aplicavel",
            "n/a",
        ):
            return "Não-Aplicável"

        # valor diferente → mantém
        return v

    def _etapa_concluida(self, valor: str) -> bool:
        """
        Considera como "feito" para regra/status:
        - Concluído
        - S/M
        - Não-Aplicável
        """
        v = (valor or "").strip().lower()
        return v in {
            "concluido",
            "concluído",
            "s/m",
            "sm",
            "não-aplicável",
            "nao-aplicavel",
            "nao aplicavel",
        }

    def _calc_status_from_etapas(self, lib: str, integ: str, conf: str) -> str:
        """
        Status geral com base nas 3 etapas.

        Regra:
        - se TODAS as etapas foram concluídas (ou S/M / Não-Aplicável) → "Concluído"
        - se pelo menos uma foi feita → "Em andamento"
        - nenhuma → "Pendente"
        """
        lib_ok = self._etapa_concluida(self._canonical_etapa(lib))
        integ_ok = self._etapa_concluida(self._canonical_etapa(integ))
        conf_ok = self._etapa_concluida(self._canonical_etapa(conf))

        if lib_ok and integ_ok and conf_ok:
            return "Concluído"
        if lib_ok or integ_ok or conf_ok:
            return "Em andamento"
        return "Pendente"

    def _atualizar_status_item(self, item: Dict):
        lib = item.get("liberacao") or ""
        integ = item.get("integracao") or ""
        conf = item.get("conferencia") or ""
        item["status"] = self._calc_status_from_etapas(lib, integ, conf)

    # -------------------- CARREGAR DADOS --------------------

    def _periodo_changed(self):
        try:
            self.periodo_mes = int(self.combo_mes.currentText())
            self.periodo_ano = int(self.combo_ano.currentText())
        except ValueError:
            return
        # sempre recarrega do banco e reaplica filtro
        self.refresh_view()

    def _carregar_dados_de_bases(self):
        """
        Monta as tarefas a partir da base_responsaveis + snapshot mensal de controle_integracao.

        Agora OTIMIZADO para usar UMA ÚNICA CONEXÃO
        e pouquíssimas idas ao banco.
        """
        try:
            self.periodo_mes = int(self.combo_mes.currentText())
            self.periodo_ano = int(self.combo_ano.currentText())
        except ValueError:
            # fallback em caso de algo muito estranho: volta pra data atual
            hoje = date.today()
            self.periodo_mes = hoje.month
            self.periodo_ano = hoje.year

        dados: List[Dict] = []

        # usa UMA conexão para tudo: snapshot + bases de todos os módulos
        with get_conn() as conn:
            # 1) snapshot completo do período (versão SQL otimizada)
            _db_init_snapshot_periodo_conn(conn, self.periodo_mes, self.periodo_ano)

            # 2) snapshot do período (tudo em memória)
            snapshot = _db_load_controle_integracao_conn(conn, self.periodo_mes, self.periodo_ano)

            # 3) carrega bases por módulo, mas reaproveitando a MESMA conexão
            linhas_por_modulo: Dict[str, List[Dict]] = {}
            for modulo in ["Folha", "Fiscal", "Financeiro", "Banco"]:
                try:
                    linhas_por_modulo[modulo] = _db_load_base_responsaveis_conn(conn, modulo)
                except Exception as e:
                    QMessageBox.warning(self, "Erro", f"Erro ao carregar módulo {modulo}:\n{e}")
                    linhas_por_modulo[modulo] = []

        # 4) monta lista final em memória (sem mais idas ao banco)
        for modulo in ["Folha", "Fiscal", "Financeiro", "Banco"]:
            linhas = linhas_por_modulo.get(modulo, [])
            for row in linhas:
                cod = (row.get("cod") or "").strip()
                emp = (row.get("empresa") or "").strip()
                if not cod and not emp:
                    continue

                key = (modulo, cod)
                snap = snapshot.get(key, {})

                prioridade_raw = (
                    snap.get("prioridade")
                    or row.get("prioridade")
                    or "Média"
                )
                prioridade = (prioridade_raw or "").strip() or "Média"

                lib = snap.get("liberacao", row.get("liberacao", ""))
                integ = snap.get("integracao", row.get("integracao", ""))
                conf = snap.get("conferencia", row.get("conferencia", ""))

                # status vindo do snapshot e da base
                status_snap = (snap.get("status") or "").strip()
                status_base = (row.get("status") or "").strip()

                # regra de escolha:
                # - se snapshot está vazio ou é "pendente", preferimos o status da base (se houver)
                # - senão usamos o status do snapshot (já calculado pelas etapas)
                status_final = ""

                if status_snap and status_snap.lower() != "pendente":
                    status_final = status_snap
                elif status_base:
                    status_final = status_base
                else:
                    status_final = ""

                item = {
                    "cod": cod,
                    "empresa": emp,
                    "p1": (row.get("responsavel1") or "").strip(),
                    "p2": (row.get("responsavel2") or "").strip(),
                    "prioridade": prioridade,
                    "modulo": modulo,
                    "liberacao": self._canonical_etapa(lib),
                    "integracao": self._canonical_etapa(integ),
                    "conferencia": self._canonical_etapa(conf),
                    "status": status_final,
                }

                # se ainda não temos status (nem snapshot nem base),
                # calculamos a partir das etapas
                if not item["status"]:
                    self._atualizar_status_item(item)

                dados.append(item)

        self._dados = dados

    def refresh_view(self) -> None:
        """
        Recarrega os dados do banco para o período atual
        e reaplica os filtros na tela.
        """
        self._carregar_dados_de_bases()
        self._aplicar_filtro()

    # -------------------- FILTROS --------------------

    def _aplicar_filtro(self):
        txt = self.edit_empresa.text().lower().strip()
        fmod = self.combo_modulo.currentText()
        fpri = self.combo_prioridade.currentText()
        fst = self.combo_status.currentText()

        filtrados: List[Dict] = []
        for item in self._dados:
            if txt and txt not in item["cod"].lower() and txt not in item["empresa"].lower():
                continue
            if fmod != "Todos" and item["modulo"] != fmod:
                continue
            if fpri != "Todas" and item["prioridade"] != fpri:
                continue
            if fst != "Todos" and item["status"] != fst:
                continue
            filtrados.append(item)

        self._dados_filtrados = filtrados
        self._preencher_tabela()

    def _limpar_filtro(self):
        self.edit_empresa.clear()
        self.combo_modulo.setCurrentIndex(0)
        self.combo_prioridade.setCurrentIndex(0)
        self.combo_status.setCurrentIndex(0)
        self._aplicar_filtro()

    def _preencher_tabela(self):
        self.table.setRowCount(len(self._dados_filtrados))
        for r, item in enumerate(self._dados_filtrados):
            valores = [
                item["cod"],
                item["empresa"],
                item["prioridade"],
                item["p1"],
                item["p2"],
                item["modulo"],
                item["status"],
                item["liberacao"],
                item["integracao"],
                item["conferencia"],
            ]
            for c, v in enumerate(valores):
                self.table.setItem(r, c, QTableWidgetItem(str(v)))
        self.table.resizeColumnsToContents()

    # -------------------- AÇÕES --------------------

    def _linha_sel(self):
        row = self.table.currentRow()
        if row < 0 or row >= len(self._dados_filtrados):
            return None
        return self._dados_filtrados[row]

    def _save_item(self, item: Dict):
        """
        Atualiza status, grava snapshot em controle_integracao
        e recarrega os dados do banco (last write wins).
        """
        self._atualizar_status_item(item)

        try:
            db_upsert_controle_integracao(
                modulo=item["modulo"],
                cod=item["cod"],
                mes=self.periodo_mes,
                ano=self.periodo_ano,
                liberacao=item.get("liberacao") or "",
                integracao=item.get("integracao") or "",
                conferencia=item.get("conferencia") or "",
                status=item.get("status") or "",
                prioridade=item.get("prioridade") or "Média",
            )
        except Exception as e:
            QMessageBox.warning(
                self,
                "Aviso",
                f"Não foi possível gravar o snapshot em controle_integracao:\n{e}",
            )
            return

        # Sempre recarrega da fonte oficial (banco)
        self.refresh_view()

    def _concluir_tarefa(self):
        """
        Conclui UMA etapa por vez, obedecendo a regra:

        - 1º Liberação
        - 2º Integração (só se Liberação concluída / S-M / Não-Aplicável)
        - 3º Conferência (só se Integração concluída / S-M / Não-Aplicável)
        """
        item = self._linha_sel()
        if not item:
            QMessageBox.warning(self, "Selecione", "Nenhuma linha selecionada.")
            return

        lib = self._canonical_etapa(item.get("liberacao"))
        integ = self._canonical_etapa(item.get("integracao"))
        conf = self._canonical_etapa(item.get("conferencia"))

        etapa = None
        label = ""

        if not self._etapa_concluida(lib):
            etapa = "liberacao"
            label = "LIBERAÇÃO"
        elif not self._etapa_concluida(integ):
            if not self._etapa_concluida(lib):
                QMessageBox.warning(
                    self,
                    "Regra de dependência",
                    "Para concluir INTEGRAÇÃO, a LIBERAÇÃO precisa estar feita "
                    "(Concluído, S/M ou Não-Aplicável).",
                )
                return
            etapa = "integracao"
            label = "INTEGRAÇÃO"
        elif not self._etapa_concluida(conf):
            if not self._etapa_concluida(integ):
                QMessageBox.warning(
                    self,
                    "Regra de dependência",
                    "Para concluir CONFERÊNCIA, a INTEGRAÇÃO precisa estar feita "
                    "(Concluído, S/M ou Não-Aplicável).",
                )
                return
            etapa = "conferencia"
            label = "CONFERÊNCIA"
        else:
            QMessageBox.information(
                self,
                "Nada a concluir",
                "Todas as etapas (Liberação, Integração e Conferência) já estão concluídas "
                "para esta empresa.",
            )
            return

        resp = QMessageBox.question(
            self,
            "Concluir atividade",
            f"Deseja marcar a etapa {label} como CONCLUÍDA para:\n\n"
            f"Empresa: {item['empresa']}\n"
            f"Módulo: {item['modulo']}?",
        )
        if resp != QMessageBox.Yes:
            return

        item[etapa] = "Concluído"
        self._save_item(item)

    def _reverter_tarefa(self):
        """
        Reverte UMA etapa por vez (oposto do concluir):

        Ordem de reversão:
          1º Conferência  → limpa Conferência
          2º Integração   → limpa Integração
          3º Liberação    → limpa Liberação
        """
        item = self._linha_sel()
        if not item:
            QMessageBox.warning(self, "Selecione", "Nenhuma linha selecionada.")
            return

        lib = self._canonical_etapa(item.get("liberacao"))
        integ = self._canonical_etapa(item.get("integracao"))
        conf = self._canonical_etapa(item.get("conferencia"))

        concl_set = {
            "concluido",
            "concluído",
            "s/m",
            "sm",
            "não-aplicável",
            "nao-aplicavel",
            "nao aplicavel",
        }

        def _is_concl(v: str) -> bool:
            return (v or "").strip().lower() in concl_set

        etapa = None
        label = ""

        if _is_concl(conf):
            etapa = "conferencia"
            label = "CONFERÊNCIA"
        elif _is_concl(integ):
            etapa = "integracao"
            label = "INTEGRAÇÃO"
        elif _is_concl(lib):
            etapa = "liberacao"
            label = "LIBERAÇÃO"
        else:
            QMessageBox.information(
                self,
                "Nada para reverter",
                "Nenhuma etapa concluída (Liberação/Integração/Conferência) "
                "para reverter nesta empresa.",
            )
            return

        resp = QMessageBox.question(
            self,
            "Reverter atividade",
            f"Deseja REVERTER a etapa {label} para esta empresa?\n\n"
            f"Empresa: {item['empresa']}\n"
            f"Módulo: {item['modulo']}\n\n"
            "A etapa será limpa e o status geral será recalculado.",
        )
        if resp != QMessageBox.Yes:
            return

        item[etapa] = ""
        self._save_item(item)

    def _excluir_tarefa(self):
        """
        Remove a linha do snapshot do mês/ano atual.
        NÃO apaga da base_responsaveis (a empresa continua existindo).
        Na próxima virada de período, o snapshot volta a ser gerado.
        """
        item = self._linha_sel()
        if not item:
            QMessageBox.warning(self, "Selecione", "Nenhuma linha selecionada.")
            return

        resp = QMessageBox.question(
            self,
            "Excluir tarefa (snapshot)",
            f"Você tem certeza que deseja EXCLUIR o snapshot desta empresa para o mês/ano atual?\n\n"
            f"Empresa: {item['empresa']}\n"
            f"Módulo: {item['modulo']}\n"
            f"Mês/Ano: {self.periodo_mes:02d}/{self.periodo_ano}\n\n"
            "Isso NÃO remove a empresa da base, apenas o registro deste mês.",
        )
        if resp != QMessageBox.Yes:
            return

        try:
            db_delete_controle_integracao(
                modulo=item["modulo"],
                cod=item["cod"],
                mes=self.periodo_mes,
                ano=self.periodo_ano,
            )
        except Exception as e:
            QMessageBox.critical(
                self,
                "Erro",
                f"Erro ao excluir snapshot em controle_integracao:\n{e}",
            )
            return

        # Recarrega tudo do banco após exclusão
        self.refresh_view()

    def _abrir_base_responsaveis(self):
        mod = self.combo_modulo.currentText()
        if mod == "Todos":
            mod = "Folha"
        dlg = BaseResponsaveisDialog(self, modulo_inicial=mod)
        dlg.exec()
        # recarrega tudo depois de mexer na base
        self.refresh_view()


# ============================================================
# DIALOG DE EDIÇÃO DE LINHA DA BASE
# ============================================================


class QFormLayoutFixed(QVBoxLayout):
    """Layout simples imitando um FormLayout."""

    def addRow(self, label: str, widget):
        h = QHBoxLayout()
        lbl = QLabel(label)
        lbl.setMinimumWidth(90)
        h.addWidget(lbl)
        h.addWidget(widget)
        self.addLayout(h)


class RowEditDialog(QDialog):
    """Janela para editar uma linha da base (cod/empresa/p1/p2)."""

    def __init__(self, cod: str, emp: str, p1: str, p2: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Editar registro")
        self.setModal(True)
        self.resize(400, 220)

        lay = QVBoxLayout(self)

        form = QFormLayoutFixed()
        self.ed_cod = QLineEdit(cod)
        self.ed_emp = QLineEdit(emp)
        self.ed_p1 = QLineEdit(p1)
        self.ed_p2 = QLineEdit(p2)

        form.addRow("Cod:", self.ed_cod)
        form.addRow("Empresa:", self.ed_emp)
        form.addRow("P1:", self.ed_p1)
        form.addRow("P2:", self.ed_p2)
        lay.addLayout(form)

        btns = QHBoxLayout()
        btn_ok = QPushButton("Salvar")
        btn_cancel = QPushButton("Cancelar")
        btns.addStretch()
        btns.addWidget(btn_ok)
        btns.addWidget(btn_cancel)
        lay.addLayout(btns)

        btn_ok.clicked.connect(self.accept)
        btn_cancel.clicked.connect(self.reject)

    def get_values(self):
        return (
            self.ed_cod.text().strip(),
            self.ed_emp.text().strip(),
            self.ed_p1.text().strip(),
            self.ed_p2.text().strip(),
        )


# ============================================================
# JANELA BASE DE RESPONSÁVEIS
# ============================================================


class BaseResponsaveisDialog(QDialog):
    """
    CRUD da base_responsaveis.

    Colunas usadas internamente:
    Cod | Empresa | P1 | P2 | Status | Liberacao | Integracao | Conferencia
    """

    COLS = ["Cod", "Empresa", "P1", "P2", "Status", "Liberacao", "Integracao", "Conferencia"]

    def __init__(self, parent=None, modulo_inicial="Folha"):
        super().__init__(parent)

        self.setWindowTitle("Base de Responsáveis")
        self.resize(950, 540)

        self._modulo = modulo_inicial
        self._df = pd.DataFrame(columns=self.COLS)

        self._build_ui()
        self._load_banco()

    def _build_ui(self):
        layout = QVBoxLayout(self)

        # topo
        h = QHBoxLayout()
        h.addWidget(QLabel("Módulo:"))
        self.combo_modulo = QComboBox()
        self.combo_modulo.addItems(["Folha", "Fiscal", "Financeiro", "Banco"])
        self.combo_modulo.setCurrentText(self._modulo)
        h.addWidget(self.combo_modulo)
        h.addStretch()
        layout.addLayout(h)

        # tabela
        self.table = QTableWidget()
        self.table.setColumnCount(len(self.COLS))
        self.table.setHorizontalHeaderLabels(
            ["Cod", "Empresa", "P1", "P2", "Status", "Liberação", "Integração", "Conferência"]
        )
        self.table.setEditTriggers(QAbstractItemView.AllEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)

        header = self.table.horizontalHeader()
        header.setStretchLastSection(True)
        header.setSectionResizeMode(QHeaderView.Interactive)

        layout.addWidget(self.table)

        # botões
        b = QHBoxLayout()
        self.btn_add = QPushButton("Adicionar")
        self.btn_edit = QPushButton("Editar")
        self.btn_imp = QPushButton("Importar Base")
        self.btn_update_lib = QPushButton("Atualizar Liberação")
        self.btn_save = QPushButton("Salvar no sistema")
        self.btn_clear = QPushButton("Remover BASE")
        self.btn_close = QPushButton("Fechar")

        b.addWidget(self.btn_add)
        b.addWidget(self.btn_edit)
        b.addStretch()
        b.addWidget(self.btn_imp)
        b.addWidget(self.btn_update_lib)
        b.addWidget(self.btn_save)
        b.addWidget(self.btn_clear)
        b.addWidget(self.btn_close)
        layout.addLayout(b)

        # conexões
        self.combo_modulo.currentTextChanged.connect(self._trocar_modulo)
        self.btn_add.clicked.connect(self._add_row)
        self.btn_edit.clicked.connect(self._editar_linha)
        self.btn_imp.clicked.connect(self._import_excel)
        self.btn_update_lib.clicked.connect(self._atualizar_liberacao_por_planilha)
        self.btn_save.clicked.connect(self._salvar)
        self.btn_clear.clicked.connect(self._remover_base)
        self.btn_close.clicked.connect(self.close)

    # -------------------- BANCO --------------------

    def _load_banco(self):
        try:
            linhas = db_load_base_responsaveis(self._modulo)
            if linhas:
                df = pd.DataFrame(linhas)
                df = df.rename(columns={
                    "cod": "Cod",
                    "empresa": "Empresa",
                    "responsavel1": "P1",
                    "responsavel2": "P2",
                    "status": "Status",
                    "liberacao": "Liberacao",
                    "integracao": "Integracao",
                    "conferencia": "Conferencia",
                })
            else:
                df = pd.DataFrame(columns=self.COLS)
        except Exception as e:
            QMessageBox.warning(self, "Erro", f"Erro ao carregar:\n{e}")
            df = pd.DataFrame(columns=self.COLS)

        for c in self.COLS:
            if c not in df.columns:
                df[c] = ""

        self._df = df[self.COLS]
        self._fill_table()

    def _fill_table(self):
        self.table.setRowCount(len(self._df))
        for i in range(len(self._df)):
            for j, col in enumerate(self.COLS):
                val = self._df.iloc[i][col]
                val = "" if pd.isna(val) else str(val)
                self.table.setItem(i, j, QTableWidgetItem(val))
        self.table.resizeColumnsToContents()

    # -------------------- EVENTOS BÁSICOS --------------------

    def _trocar_modulo(self, novo):
        if QMessageBox.question(
            self,
            "Confirmar",
            "Trocar módulo e descartar alterações não salvas?"
        ) != QMessageBox.Yes:
            self.combo_modulo.blockSignals(True)
            self.combo_modulo.setCurrentText(self._modulo)
            self.combo_modulo.blockSignals(False)
            return

        self._modulo = novo
        self._load_banco()

    def _add_row(self):
        row = self.table.rowCount()
        self.table.insertRow(row)
        for col in range(len(self.COLS)):
            self.table.setItem(row, col, QTableWidgetItem(""))

    def _editar_linha(self):
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Editar", "Selecione uma linha para editar.")
            return

        cod = self._get_cell_text(row, 0)
        emp = self._get_cell_text(row, 1)
        p1 = self._get_cell_text(row, 2)
        p2 = self._get_cell_text(row, 3)

        dlg = RowEditDialog(cod, emp, p1, p2, self)
        if dlg.exec() != QDialog.Accepted:
            return

        cod_n, emp_n, p1_n, p2_n = dlg.get_values()
        self.table.setItem(row, 0, QTableWidgetItem(cod_n))
        self.table.setItem(row, 1, QTableWidgetItem(emp_n))
        self.table.setItem(row, 2, QTableWidgetItem(p1_n))
        self.table.setItem(row, 3, QTableWidgetItem(p2_n))

    def _get_cell_text(self, row: int, col: int) -> str:
        item = self.table.item(row, col)
        return item.text().strip() if item else ""

    # -------------------- IMPORTAR BASE COMPLETA --------------------

    def _normalize_base(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Normaliza a planilha de base para:

        Cod | Empresa | P1 | P2 | Status | Liberacao | Integracao | Conferencia
        """
        rename = {}
        for col in df.columns:
            cl = col.strip().lower()

            if cl.startswith("cod"):
                rename[col] = "Cod"
            elif "empresa" in cl:
                rename[col] = "Empresa"
            elif cl in ("p1", "p 1"):
                rename[col] = "P1"
            elif cl in ("p2", "p 2"):
                rename[col] = "P2"
            elif "status" in cl and "libera" not in cl:
                rename[col] = "Status"
            elif "libera" in cl:
                rename[col] = "Liberacao"
            elif "integra" in cl:
                rename[col] = "Integracao"
            elif "confer" in cl:
                rename[col] = "Conferencia"

        df = df.rename(columns=rename)

        for c in self.COLS:
            if c not in df.columns:
                df[c] = ""

        return df[self.COLS]

    def _import_excel(self):
        arq, _ = QFileDialog.getOpenFileName(
            self,
            "Importar base",
            "",
            "Excel (*.xlsx *.xls)"
        )
        if not arq:
            return

        try:
            df = pd.read_excel(arq, engine="calamine", dtype=str)
            df = self._normalize_base(df)

            self._df = df
            self._fill_table()

            QMessageBox.information(
                self,
                "Base importada",
                f"Base importada da planilha.\n"
                f"Linhas lidas: {len(df)}\n\n"
                "Clique em 'Salvar no sistema' para gravar no banco e atualizar o painel."
            )

        except Exception as e:
            if "calamine" in str(e).lower():
                QMessageBox.critical(
                    self,
                    "Erro",
                    "Para importar essa planilha você precisa instalar o pacote 'python-calamine'.\n\n"
                    "No terminal do seu projeto, rode:\n"
                    "pip install python-calamine"
                )
            else:
                QMessageBox.critical(self, "Erro", f"Erro ao importar:\n{e}")

    # -------------------- ATUALIZAR LIBERAÇÃO POR PLANILHA --------------------

    def _canonical_liberacao(self, valor: str) -> str:
        """
        Normaliza a coluna 'Liberação' vinda da planilha para:
        Pendente / Concluído / S/M / Não-Aplicável
        """
        v = (valor or "").strip()
        if not v:
            return ""

        low = v.lower()
        if low in ("pendente",):
            return "Pendente"
        if low in ("concluido", "concluído", "ok", "feito"):
            return "Concluído"
        if low in ("s/m", "sm", "sem movimento", "sem-movimento"):
            return "S/M"
        if low in (
            "não-aplicável",
            "nao-aplicavel",
            "nao aplicavel",
            "não aplicável",
            "n/a",
        ):
            return "Não-Aplicável"

        return valor

    def _atualizar_liberacao_por_planilha(self):
        """
        Lê uma planilha com as colunas:
        Cod | ... | Liberação

        e atualiza APENAS a coluna Liberação da base carregada (self._df).
        """
        arq, _ = QFileDialog.getOpenFileName(
            self,
            "Selecionar planilha de atualização de Liberação",
            "",
            "Excel (*.xlsx *.xls)"
        )
        if not arq:
            return

        try:
            df = pd.read_excel(arq, engine="calamine", dtype=str)
        except Exception as e:
            if "calamine" in str(e).lower():
                QMessageBox.critical(
                    self,
                    "Erro",
                    "Para importar essa planilha você precisa instalar o pacote 'python-calamine'.\n\n"
                    "No terminal do seu projeto, rode:\n"
                    "pip install python-calamine"
                )
            else:
                QMessageBox.critical(self, "Erro", f"Erro ao ler planilha:\n{e}")
            return

        # normaliza colunas apenas para Cod / Liberacao
        rename = {}
        for col in df.columns:
            cl = col.strip().lower()
            if cl.startswith("cod"):
                rename[col] = "Cod"
            elif "libera" in cl:
                rename[col] = "Liberacao"

        df = df.rename(columns=rename)
        if "Cod" not in df.columns or "Liberacao" not in df.columns:
            QMessageBox.warning(
                self,
                "Planilha inválida",
                "A planilha de atualização precisa ter pelo menos as colunas "
                "'Cod' e 'Liberação'.",
            )
            return

        mapa_lib = {}
        for _, row in df.iterrows():
            cod_raw = row.get("Cod")
            cod = "" if pd.isna(cod_raw) else str(cod_raw).strip()
            if not cod:
                continue
            val_raw = row.get("Liberacao")
            val = "" if pd.isna(val_raw) else str(val_raw).strip()
            mapa_lib[cod] = self._canonical_liberacao(val)

        if not mapa_lib:
            QMessageBox.information(self, "Atualizar Liberação", "Nenhum código válido encontrado na planilha.")
            return

        atualizados = 0
        nao_encontrados = []

        for cod_plan, val in mapa_lib.items():
            mask = self._df["Cod"].astype(str).str.strip() == cod_plan
            if mask.any():
                self._df.loc[mask, "Liberacao"] = val
                atualizados += int(mask.sum())
            else:
                nao_encontrados.append(cod_plan)

        self._fill_table()

        msg = (
            "Atualização de LIBERAÇÃO (na base) concluída.\n\n"
            f"Códigos distintos na planilha: {len(mapa_lib)}\n"
            f"Linhas atualizadas na base: {atualizados}\n"
            f"Códigos não encontrados na base: {len(nao_encontrados)}"
        )
        if nao_encontrados:
            preview = ", ".join(nao_encontrados[:15])
            msg += f"\n\nAlguns códigos não encontrados:\n{preview}"
            if len(nao_encontrados) > 15:
                msg += " ..."

        msg += "\n\nLembre-se de clicar em 'Salvar no sistema' para gravar no banco."
        QMessageBox.information(self, "Atualizar Liberação", msg)

    # -------------------- SALVAR / REMOVER BASE --------------------

    def _coletar_registros(self) -> List[Dict]:
        registros = []
        for i in range(self.table.rowCount()):
            r = {}
            vazio = True
            for j, col in enumerate(self.COLS):
                item = self.table.item(i, j)
                t = item.text().strip() if item else ""
                if t:
                    vazio = False
                r[col] = t
            if not vazio:
                registros.append(r)
        return registros

    def _salvar(self):
        registros = self._coletar_registros()
        try:
            db_replace_base_responsaveis(self._modulo, registros)
            QMessageBox.information(self, "OK", "Base salva no banco. O painel já pode usar essa base.")
        except ValueError as ve:
            QMessageBox.warning(self, "Base com duplicados", str(ve))
        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Erro ao salvar:\n{e}")

    def _remover_base(self):
        if QMessageBox.question(
            self,
            "Remover base",
            f"Você tem certeza que deseja REMOVER TODA a base do módulo '{self._modulo}'?\n"
            "Esta ação apagará todas as empresas e responsáveis desse módulo."
        ) != QMessageBox.Yes:
            return

        try:
            db_replace_base_responsaveis(self._modulo, [])
            self.table.setRowCount(0)
            self._df = pd.DataFrame(columns=self.COLS)
            QMessageBox.information(self, "Base removida", "Toda a base deste módulo foi excluída.")
        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Erro ao remover base:\n{e}")
