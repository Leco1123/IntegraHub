from PySide6 import QtWidgets
from ui.popup import InfoPopup

class MacroFiscal(QtWidgets.QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("IntegraFiscal")
        self.resize(600, 300)
        v = QtWidgets.QVBoxLayout(self)
        v.addWidget(QtWidgets.QLabel("Macro Fiscal/Tributário – em desenvolvimento."))
        v.addWidget(QtWidgets.QPushButton("Abrir instruções", clicked=self._open_info))
        v.addWidget(QtWidgets.QPushButton("Fechar", clicked=self.accept), alignment=0x0002)

    def _open_info(self):
        html = "<h2>Macro Fiscal/Tributário</h2><p>Notas, CFOPs, regras e validações.</p>"
        InfoPopup("Macro Fiscal/Tributário", html, self).exec()
