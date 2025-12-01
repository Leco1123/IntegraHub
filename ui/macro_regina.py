from PySide6 import QtWidgets, QtCore
from ui.popup import InfoPopup


class MacroRegina(QtWidgets.QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)

        # -------------------- JANELA PRINCIPAL --------------------
        self.setWindowTitle("IntegraBalanceX – Macro Regina")
        self.resize(480, 240)  # tamanho inicial
        self.setStyleSheet("background-color: #080C12;")  # fundo externo escuro

        # Remove o "?" da barra de título
        self.setWindowFlags(self.windowFlags() & ~QtCore.Qt.WindowContextHelpButtonHint)

        # -------------------- LAYOUT RAIZ (RESPONSIVO) --------------------
        root_layout = QtWidgets.QVBoxLayout(self)
        root_layout.setContentsMargins(20, 20, 20, 20)
        root_layout.setSpacing(0)

        # espaço em cima
        root_layout.addStretch()

        # -------------------- CARD INTERNO --------------------
        card = QtWidgets.QFrame(self)
        card.setStyleSheet("""
            QFrame {
                background-color: #0E141F;
                border: 3px solid #1E2533;
                border-radius: 6px;
            }
        """)

        card_layout = QtWidgets.QVBoxLayout(card)
        card_layout.setContentsMargins(18, 14, 18, 14)
        card_layout.setSpacing(8)

        # adiciona o card e depois centraliza ele horizontalmente
        root_layout.addWidget(card)
        root_layout.setAlignment(card, QtCore.Qt.AlignHCenter)

        # espaço embaixo
        root_layout.addStretch()

        # -------------------- ESTILOS --------------------
        self._estilizar_temas()

        # -------------------- TÍTULO --------------------
        lbl_title = QtWidgets.QLabel("Macro Regina")
        lbl_title.setObjectName("Titulo")
        lbl_title.setWordWrap(True)
        card_layout.addWidget(lbl_title)

        # -------------------- SUBTÍTULO --------------------
        lbl_sub = QtWidgets.QLabel("Ferramenta interna da IntegraHub.")
        lbl_sub.setObjectName("Subtitulo")
        lbl_sub.setWordWrap(True)
        card_layout.addWidget(lbl_sub)

        # Linha
        linha = QtWidgets.QFrame()
        linha.setFrameShape(QtWidgets.QFrame.HLine)
        linha.setStyleSheet("color: #1E2533; background-color: #1E2533;")
        card_layout.addWidget(linha)

        # -------------------- LINHA DE BOTÕES --------------------
        btn_row = QtWidgets.QHBoxLayout()
        btn_row.setSpacing(8)

        btn_row.addStretch()  # empurra os botões para a direita

        btn_info = QtWidgets.QPushButton("Abrir instruções")
        btn_info.setObjectName("BotaoPrincipal")
        btn_info.clicked.connect(self._open_info)
        btn_row.addWidget(btn_info)

        btn_close = QtWidgets.QPushButton("Fechar")
        btn_close.setObjectName("BotaoFechar")
        btn_close.clicked.connect(self.accept)
        btn_row.addWidget(btn_close)

        card_layout.addLayout(btn_row)

        # Centralizar janela na tela
        self._centralizar()

    # -------------------- POPUP --------------------
    def _open_info(self):
        html = """
        <h2>Macro Regina</h2>
        <p>
            Coloque aqui as instruções, links ou forma de execução da macro.<br><br>
            Exemplos:
            <ul>
                <li>Link para a planilha da Regina</li>
                <li>Passo a passo de uso</li>
                <li>Caminho na rede (K:\\...)</li>
            </ul>
        </p>
        """
        InfoPopup("Macro Regina", html, self).exec()

    # -------------------- TEMA / CSS --------------------
    def _estilizar_temas(self):
        self.setStyleSheet("""
            QDialog {
                background-color: #080C12;
            }
            QLabel#Titulo {
                color: #FFFFFF;
                font-size: 16px;
                font-weight: bold;
                font-family: 'Segoe UI';
            }
            QLabel#Subtitulo {
                color: #AEB6C1;
                font-size: 11px;
                font-family: 'Segoe UI';
            }
            QPushButton#BotaoPrincipal {
                background-color: #1E90FF;
                color: white;
                font-size: 12px;
                font-weight: bold;
                padding: 6px 14px;
                border-radius: 4px;
            }
            QPushButton#BotaoPrincipal:hover {
                background-color: #2A9CFF;
            }
            QPushButton#BotaoPrincipal:pressed {
                background-color: #0F70D0;
            }
            QPushButton#BotaoFechar {
                background-color: #1E2533;
                color: #AEB6C1;
                padding: 4px 10px;
                border-radius: 4px;
                font-size: 11px;
            }
            QPushButton#BotaoFechar:hover {
                background-color: #2A3544;
            }
        """)

    # -------------------- CENTRALIZAR NA TELA --------------------
    def _centralizar(self):
        screen = QtWidgets.QApplication.primaryScreen()
        if not screen:
            return
        geo = screen.availableGeometry()
        self.adjustSize()
        x = int((geo.width() - self.width()) / 2)
        y = int((geo.height() - self.height()) / 2)
        self.move(x, y)
