from PySide6 import QtWidgets
from ui.popup import InfoPopup

class MacroFolha(QtWidgets.QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Bob Lee")
        self.resize(600, 300)
        v = QtWidgets.QVBoxLayout(self)
        v.addWidget(QtWidgets.QLabel("Macro da Folha – em desenvolvimento."))
        v.addWidget(QtWidgets.QPushButton("Abrir instruções", clicked=self._open_info))
        v.addWidget(QtWidgets.QPushButton("Fechar", clicked=self.accept), alignment=0x0002)

    def _open_info(self):
        html = "<h2>Macro da Folha</h2><p>Checklist e próximos passos.</p>"
        InfoPopup("Macro da Folha", html, self).exec()
