from datetime import datetime

from PySide6 import QtWidgets, QtCore, QtGui
from db import get_conn

# Cores por status
STATUS_COLORS = {
    "Pronto": "#00FF88",
    "Atualizando": "#FFD43B",
    "Em Desenvolvimento": "#FF4B4B",
}

MODULES = [
    ("regina",         "Macro Maritaca"),
    ("folha",          "Macro Bob Lee"),
    ("fiscal",         "IntegraFiscal"),
    ("balancete",      "BalanceFx"),
    ("manuais",        "IntegraDocs"),
    ("integracao",     "IntegraFlow"),
    ("integrabalancex","IntegraBalanceX"),
    ("admin",          "IntegraAnalytics"),
]

ADMIN_TITLE = "IntegraAdmin Hub"


class CardWidget(QtWidgets.QFrame):
    clicked = QtCore.Signal()

    def __init__(self, module_name: str, status: str = "Pronto",
                 enabled: bool = True, parent=None):
        super().__init__(parent)
        self.module_name = module_name
        self.status = status
        self.enabled_flag = enabled

        self.setObjectName("card")
        self.setCursor(QtCore.Qt.PointingHandCursor)

        self._build_ui()
        self._apply_all()

    def _div(self):
        d = QtWidgets.QFrame()
        d.setFrameShape(QtWidgets.QFrame.HLine)
        d.setStyleSheet("background:#2A3445;min-height:6px;")
        d.setFixedHeight(6)
        d.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents, True)
        return d

    def _build_ui(self):
        # tamanho para caber 4 por linha num 1280 de largura
        self.setFixedSize(290, 170)
        self.setStyleSheet(
            "QFrame#card { background-color:#0E141F; "
            "border:3px solid #1E90FF; border-radius:22px; }"
        )

        v = QtWidgets.QVBoxLayout(self)
        v.setContentsMargins(18, 14, 18, 14)
        v.setSpacing(8)

        # Título
        self.title = QtWidgets.QLabel(self.module_name)
        self.title.setStyleSheet("color:#fff;font-weight:800;font-size:12.5pt;")
        self.title.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents, True)
        v.addWidget(self.title)

        v.addWidget(self._div())

        # Status
        self.status_lbl = QtWidgets.QLabel(f"STATUS · {self.status.strip().upper()}")
        self.status_lbl.setStyleSheet("color:#AEB6C1;font-size:9.5pt;")
        self.status_lbl.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents, True)
        v.addWidget(self.status_lbl)

        v.addWidget(self._div())

        # Último acesso (placeholder por enquanto)
        self.last_lbl = QtWidgets.QLabel("ÚLTIMO ACESSO · —")
        self.last_lbl.setStyleSheet("color:#8E99A8;font-size:8.8pt;")
        self.last_lbl.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents, True)
        v.addWidget(self.last_lbl)

        # Sombra
        self._shadow = QtWidgets.QGraphicsDropShadowEffect(self)
        self._shadow.setBlurRadius(38)
        self._shadow.setOffset(0, 9)
        self.setGraphicsEffect(self._shadow)

        # Badge “bloqueado”
        self.lock_badge = QtWidgets.QLabel("BLOQUEADO")
        self.lock_badge.setStyleSheet(
            "color:#ff8888; background:rgba(255,80,80,0.15); "
            "border:1px solid #ff5555; padding:2px 8px; border-radius:6px;"
        )
        self.lock_badge.setAlignment(QtCore.Qt.AlignRight)
        v.addWidget(self.lock_badge, alignment=QtCore.Qt.AlignRight)
        self.lock_badge.setVisible(False)

    # -------- Estilos --------
    def _apply_status_style(self):
        color = STATUS_COLORS.get(self.status, "#1E90FF")
        self._shadow.setColor(QtGui.QColor(color))
        self.setStyleSheet(
            f"QFrame#card {{ background-color:#0E141F; "
            f"border:3px solid {color}; border-radius:22px; }}"
        )
        self.status_lbl.setText(f"STATUS · {self.status.strip().upper()}")

    def _apply_enabled_style(self):
        if self.enabled_flag:
            self.setGraphicsEffect(self._shadow)
            self.setWindowOpacity(1.0)
            self.setCursor(QtCore.Qt.PointingHandCursor)
            self.lock_badge.setVisible(False)
        else:
            self.setWindowOpacity(0.74)
            self.setCursor(QtCore.Qt.ForbiddenCursor)
            self.lock_badge.setVisible(True)

    def _apply_all(self):
        self._apply_status_style()
        self._apply_enabled_style()

    # Chamado pelo painel quando lê do banco
    def set_from_db(self, status: str, enabled: int):
        self.status = status
        self.enabled_flag = bool(int(enabled))
        self._apply_all()

    # Clique no card
    def mousePressEvent(self, e: QtGui.QMouseEvent):
        if e.button() == QtCore.Qt.LeftButton:
            if self.enabled_flag:
                self.clicked.emit()
            else:
                QtWidgets.QMessageBox.information(
                    self,
                    "Módulo bloqueado",
                    "Este módulo está bloqueado no momento pelo administrador.",
                )
        super().mousePressEvent(e)


class MainWindow(QtWidgets.QMainWindow):
    open_admin = QtCore.Signal()
    open_module = QtCore.Signal(str)

    def __init__(self, role: str, user_name: str):
        """
        Agora user_name é OBRIGATÓRIO.
        Se você não passar, o Python vai dar TypeError.
        """
        super().__init__()

        self.role = role
        self.user_name = user_name  # <- SEM default

        # cards indexados pelo module_key
        self.cards: dict[str, CardWidget] = {}

        self._build_ui()
        self._load_statuses()

    def _build_ui(self):
        self.setWindowTitle("IntegraHub")
        self.resize(1280, 860)
        self.setStyleSheet("QMainWindow { background-color: #080C12; }")

        central = QtWidgets.QWidget()
        root = QtWidgets.QVBoxLayout(central)
        root.setContentsMargins(26, 16, 26, 22)
        root.setSpacing(16)

        # Título com saudação dinâmica
        self.title = QtWidgets.QLabel(self._get_saudacao_texto())
        self.title.setAlignment(QtCore.Qt.AlignHCenter)
        self.title.setStyleSheet(
            "color:#fff;font-weight:900;font-size:18pt;letter-spacing:.5px;"
        )
        root.addWidget(self.title)

        # GRID dos módulos
        grid = QtWidgets.QGridLayout()
        grid.setHorizontalSpacing(28)
        grid.setVerticalSpacing(22)
        root.addLayout(grid)

        # Defaults antes de ler do banco: por ID interno
        defaults: dict[str, tuple[str, int]] = {
            mod_key: ("Em Desenvolvimento", 0) for mod_key, _ in MODULES
        }
        # IntegraDocs liberado por padrão
        defaults["manuais"] = ("Pronto", 1)

        COLS = 4  # 4 colunas x 2 linhas

        for i, (mod_key, display_name) in enumerate(MODULES):
            status, enabled = defaults.get(mod_key, ("Em Desenvolvimento", 0))
            card = CardWidget(display_name, status, bool(enabled))

            # IMPORTANTE: clicked não passa parâmetro -> usar lambda k=mod_key
            card.clicked.connect(lambda _checked=False, k=mod_key: self.open_module.emit(k))

            self.cards[mod_key] = card
            r, c = divmod(i, COLS)
            grid.addWidget(card, r, c)

        # Card de Administração embaixo, centralizado
        self.admin_card = CardWidget(ADMIN_TITLE, "Acesso Total", True)
        self.admin_card.setFixedSize(520, 175)
        self.admin_card.clicked.connect(self._on_admin)
        root.addWidget(self.admin_card, alignment=QtCore.Qt.AlignHCenter)

        self.setCentralWidget(central)

    # -------- Saudação --------
    def _get_saudacao_texto(self) -> str:
        """Retorna 'Bom dia / Boa tarde / Boa noite, Nome! ✊' baseado no horário."""
        hora = datetime.now().hour
        if 5 <= hora < 12:
            saud = "Bom dia"
        elif 12 <= hora < 18:
            saud = "Boa tarde"
        else:
            saud = "Boa noite"
        return f"{saud}, {self.user_name}! ✊"

    def set_user_name(self, name: str):
        """Permite atualizar o nome depois, se precisar."""
        self.user_name = name
        if hasattr(self, "title"):
            self.title.setText(self._get_saudacao_texto())

    # Clique no card de Administração
    def _on_admin(self):
        if self.role == "admin":
            self.open_admin.emit()
        else:
            QtWidgets.QMessageBox.warning(
                self,
                "Acesso negado",
                "Somente usuários com permissão de administrador podem acessar este painel.",
            )

    # Lê status + enabled do banco e aplica nos cards
    def _load_statuses(self):
        with get_conn() as conn:
            cur = conn.cursor()
            cur.execute("SELECT module, status, enabled FROM painel_status")
            for module, status, enabled in cur.fetchall():
                mod_key = str(module).lower()
                if mod_key in self.cards:
                    self.cards[mod_key].set_from_db(status, enabled)

    def reload_statuses(self):
        self._load_statuses()
