from PySide6 import QtWidgets, QtCore
from PySide6.QtCore import Qt, QSettings
from auth_service import verify_user_credentials
from config import QSETTINGS_ORG, QSETTINGS_APP

class LoginWindow(QtWidgets.QDialog):
    authenticated = QtCore.Signal(str, str)  # role, username

    def __init__(self):
        super().__init__()
        from PySide6 import QtGui

        self.setWindowIcon(QtGui.QIcon("croc_icon.ico"))

        self.setWindowTitle("Login IntegraHub")
        self.setFixedSize(420, 250)
        v = QtWidgets.QVBoxLayout(self)

        title = QtWidgets.QLabel("<h2 style='margin:4px 0'>Bem-vindo</h2>")
        title.setAlignment(Qt.AlignCenter)
        v.addWidget(title)

        form = QtWidgets.QFormLayout()
        self.ed_user = QtWidgets.QLineEdit(placeholderText="Usuário")
        self.ed_pass = QtWidgets.QLineEdit(placeholderText="Senha"); self.ed_pass.setEchoMode(QtWidgets.QLineEdit.Password)
        form.addRow("Usuário:", self.ed_user); form.addRow("Senha:", self.ed_pass)
        v.addLayout(form)

        self.chk = QtWidgets.QCheckBox("Lembrar usuário"); v.addWidget(self.chk)
        self.btn = QtWidgets.QPushButton("Entrar"); v.addWidget(self.btn)
        self.lbl = QtWidgets.QLabel(""); self.lbl.setStyleSheet("color:#f88;"); v.addWidget(self.lbl)

        self.btn.clicked.connect(self._do_login)
        self.ed_user.returnPressed.connect(self._do_login)
        self.ed_pass.returnPressed.connect(self._do_login)
        self._load_saved()

    def _load_saved(self):
        s = QSettings(QSETTINGS_ORG, QSETTINGS_APP)
        u = s.value("username", "")
        self.ed_user.setText(u); self.chk.setChecked(bool(u))

    def _save(self, user: str):
        s = QSettings(QSETTINGS_ORG, QSETTINGS_APP)
        s.setValue("username", user if self.chk.isChecked() else "")

    def _do_login(self):
        u = self.ed_user.text().strip(); p = self.ed_pass.text().strip()
        if not u or not p:
            self.lbl.setText("Informe usuário e senha."); return
        role = verify_user_credentials(u, p)
        if not role:
            self.lbl.setText("Usuário/senha inválidos ou inativo."); return
        self._save(u)
        self.authenticated.emit(role, u)
        self.accept()
