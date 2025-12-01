from PySide6 import QtWidgets, QtCore

class InfoPopup(QtWidgets.QDialog):
    def __init__(self, title: str, html: str, parent=None, width=720, height=480):
        super().__init__(parent)
        from PySide6 import QtGui

        self.setWindowIcon(QtGui.QIcon("icon.ico"))
        self.setWindowTitle(title)
        self.resize(width, height)

        v = QtWidgets.QVBoxLayout(self)
        area = QtWidgets.QScrollArea()
        area.setWidgetResizable(True)
        content = QtWidgets.QWidget()
        lay = QtWidgets.QVBoxLayout(content)
        lbl = QtWidgets.QLabel()
        lbl.setTextFormat(QtCore.Qt.RichText)
        lbl.setTextInteractionFlags(QtCore.Qt.TextBrowserInteraction)
        lbl.setOpenExternalLinks(True)
        lbl.setWordWrap(True)
        lbl.setText(html)
        lay.addWidget(lbl)
        area.setWidget(content)

        v.addWidget(area)
        btn = QtWidgets.QPushButton("Fechar", clicked=self.accept)
        v.addWidget(btn, alignment=QtCore.Qt.AlignRight)
