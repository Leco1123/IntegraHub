# ui/admin_panel.py
from PySide6 import QtWidgets, QtCore
from auth_service import list_users, create_user, update_user, delete_user, reset_password
from db import get_conn

STATUS_CHOICES = ["Pronto", "Atualizando", "Em Desenvolvimento"]

# MODULES:
#  - primeiro valor: ID interno (igual ao module_key do status_store/main)
#  - segundo valor: nome exibido no painel (você pode mudar à vontade)
MODULES = [
    ("regina",         "Macro Maritaca"),
    ("folha",          "Macro Folha"),
    ("fiscal",         "Macro Fiscal"),
    ("balancete",      "BalanceFx"),
    ("manuais",        "IntegraDocs"),
    ("integracao",     "IntegraFlow"),
    ("integrabalancex","IntegraBalanceX"),
    ("admin",          "IntegraAnalytics"),
]


class AdminPanel(QtWidgets.QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("IntegraAdmin Hub")
        self.resize(980, 560)
        from PySide6 import QtGui

        self.setWindowIcon(QtGui.QIcon("croc_icon.ico"))

        tabs = QtWidgets.QTabWidget(self)
        tabs.addTab(self._tab_users(), "Usuários")
        tabs.addTab(self._tab_status(), "Status & Acesso")

        lay = QtWidgets.QVBoxLayout(self)
        lay.addWidget(tabs)
        lay.addWidget(QtWidgets.QPushButton("Fechar", clicked=self.accept), alignment=QtCore.Qt.AlignRight)


    # ---------------------- Aba Usuários ----------------------
    def _tab_users(self):
        w = QtWidgets.QWidget()
        v = QtWidgets.QVBoxLayout(w)

        self.users_table = QtWidgets.QTableWidget()
        self.users_table.setColumnCount(6)
        self.users_table.setHorizontalHeaderLabels(["ID", "Usuário", "Função", "Ativo", "Criado em", "Último login"])
        self.users_table.horizontalHeader().setStretchLastSection(True)
        v.addWidget(self.users_table)

        h = QtWidgets.QHBoxLayout()
        b1 = QtWidgets.QPushButton("Recarregar", clicked=self._users_load)
        b2 = QtWidgets.QPushButton("Novo Usuário", clicked=self._user_new)
        b3 = QtWidgets.QPushButton("Editar Usuário", clicked=self._user_edit)
        b4 = QtWidgets.QPushButton("Excluir", clicked=self._user_del)
        b5 = QtWidgets.QPushButton("Redefinir Senha", clicked=self._user_reset)
        for b in (b1, b2, b3, b4, b5):
            h.addWidget(b)
        v.addLayout(h)

        self._users_load()
        return w

    def _users_load(self):
        users = list_users()
        self.users_table.setRowCount(len(users))
        for i, u in enumerate(users):
            self.users_table.setItem(i, 0, QtWidgets.QTableWidgetItem(str(u["id"])))
            self.users_table.setItem(i, 1, QtWidgets.QTableWidgetItem(u["username"]))
            self.users_table.setItem(i, 2, QtWidgets.QTableWidgetItem(u["role"]))
            self.users_table.setItem(i, 3, QtWidgets.QTableWidgetItem("Sim" if u["is_active"] else "Não"))
            self.users_table.setItem(i, 4, QtWidgets.QTableWidgetItem(str(u["created_at"])))
            self.users_table.setItem(i, 5, QtWidgets.QTableWidgetItem(str(u["last_login_at"] or "")))

    def _users_sel_id(self):
        row = self.users_table.currentRow()
        if row < 0:
            QtWidgets.QMessageBox.warning(self, "Atenção", "Selecione um usuário.")
            return None
        return int(self.users_table.item(row, 0).text())

    def _user_new(self):
        d = UserEdit(self, is_new=True)
        if d.exec() == QtWidgets.QDialog.Accepted:
            u, p, r, a = d.data()
            create_user(u, p, r, 1 if a else 0)
            QtWidgets.QMessageBox.information(self, "OK", "Usuário criado.")
            self._users_load()

    def _user_edit(self):
        uid = self._users_sel_id()
        if not uid:
            return
        row = self.users_table.currentRow()
        role = self.users_table.item(row, 2).text()
        active = self.users_table.item(row, 3).text() == "Sim"
        d = UserEdit(self, is_new=False, role=role, active=active)
        if d.exec() == QtWidgets.QDialog.Accepted:
            _, _, r, a = d.data()
            update_user(uid, r, 1 if a else 0)
            QtWidgets.QMessageBox.information(self, "OK", "Usuário atualizado.")
            self._users_load()

    def _user_del(self):
        uid = self._users_sel_id()
        if not uid:
            return
        if QtWidgets.QMessageBox.question(self, "Confirmação", "Excluir este usuário?") == QtWidgets.QMessageBox.Yes:
            delete_user(uid)
            QtWidgets.QMessageBox.information(self, "OK", "Usuário excluído.")
            self._users_load()

    def _user_reset(self):
        uid = self._users_sel_id()
        if not uid:
            return
        new_pass, ok = QtWidgets.QInputDialog.getText(self, "Nova senha", "Digite a nova senha:")
        if ok and new_pass:
            reset_password(uid, new_pass)
            QtWidgets.QMessageBox.information(self, "OK", "Senha redefinida.")

    # ---------------------- Aba Status & Acesso ----------------------
    def _tab_status(self):
        w = QtWidgets.QWidget()
        v = QtWidgets.QVBoxLayout(w)

        self.status_table = QtWidgets.QTableWidget()
        self.status_table.setColumnCount(3)
        self.status_table.setHorizontalHeaderLabels(["Módulo", "Status", "Permitir abrir"])
        self.status_table.horizontalHeader().setStretchLastSection(True)
        v.addWidget(self.status_table)

        h = QtWidgets.QHBoxLayout()
        btn_reload = QtWidgets.QPushButton("Recarregar", clicked=self._status_load)
        btn_save = QtWidgets.QPushButton("Salvar alterações", clicked=self._status_save)
        h.addWidget(btn_reload)
        h.addStretch(1)
        h.addWidget(btn_save)
        v.addLayout(h)

        self._status_load()
        return w

    def _status_load(self):
        # defaults baseados no ID interno
        data = {mod_key: {"status": "Em Desenvolvimento", "enabled": 0} for mod_key, _ in MODULES}
        # manuais começa como pronto/habilitado
        if "manuais" in data:
            data["manuais"]["status"] = "Pronto"
            data["manuais"]["enabled"] = 1

        with get_conn() as conn:
            cur = conn.cursor()
            cur.execute("""
                CREATE TABLE IF NOT EXISTS painel_status (
                    module VARCHAR(255) PRIMARY KEY,
                    status VARCHAR(50) NOT NULL,
                    enabled TINYINT NOT NULL DEFAULT 1
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """)
            # garante linhas iniciais com o ID interno
            for mod_key, _ in MODULES:
                cur.execute("""
                    INSERT INTO painel_status (module, status, enabled)
                    VALUES (%s, %s, %s)
                    ON DUPLICATE KEY UPDATE module = module
                """, (mod_key, data[mod_key]["status"], data[mod_key]["enabled"]))
            conn.commit()

            cur.execute("SELECT module, status, enabled FROM painel_status")
            for module_key, status, enabled in cur.fetchall():
                if module_key in data:
                    data[module_key]["status"] = status
                    data[module_key]["enabled"] = int(enabled)

        # popula tabela visual
        self.status_table.setRowCount(len(MODULES))
        for i, (module_key, display_name) in enumerate(MODULES):
            # coluna 0: nome visível (não editável)
            it = QtWidgets.QTableWidgetItem(display_name)
            it.setFlags(it.flags() ^ QtCore.Qt.ItemIsEditable)
            self.status_table.setItem(i, 0, it)

            # coluna 1: combo de status
            cb = QtWidgets.QComboBox()
            cb.addItems(STATUS_CHOICES)
            cb.setCurrentText(data[module_key]["status"])
            cb.currentTextChanged.connect(lambda s, row=i: self._on_status_changed(row, s))
            self.status_table.setCellWidget(i, 1, cb)

            # coluna 2: checkbox permitir abrir
            chk = QtWidgets.QCheckBox("abrir")
            chk.setChecked(bool(data[module_key]["enabled"]))
            self.status_table.setCellWidget(i, 2, chk)

    def _on_status_changed(self, row: int, status: str):
        # regra automática: Pronto => habilita; outros => desabilita (admin pode forçar se desmarcar manualmente depois)
        chk = self.status_table.cellWidget(row, 2)
        if isinstance(chk, QtWidgets.QCheckBox):
            chk.setChecked(True if status == "Pronto" else False)

    def _status_save(self):
        rows = self.status_table.rowCount()
        payload = []
        for r in range(rows):
            # pega o ID interno a partir da posição na lista MODULES
            module_key = MODULES[r][0]
            cb = self.status_table.cellWidget(r, 1)
            chk = self.status_table.cellWidget(r, 2)
            status = cb.currentText()
            enabled = 1 if chk.isChecked() else 0
            payload.append((module_key, status, enabled))

        with get_conn() as conn:
            cur = conn.cursor()
            cur.executemany("""
                INSERT INTO painel_status (module, status, enabled)
                VALUES (%s, %s, %s)
                ON DUPLICATE KEY UPDATE status=VALUES(status), enabled=VALUES(enabled)
            """, payload)
            conn.commit()

        QtWidgets.QMessageBox.information(self, "Sucesso", "Status e acessos salvos.")


class UserEdit(QtWidgets.QDialog):
    def __init__(self, parent=None, is_new=True, role="user", active=True):
        super().__init__(parent)
        self.setWindowTitle("Novo Usuário" if is_new else "Editar Usuário")
        form = QtWidgets.QFormLayout(self)
        self.ed_user = QtWidgets.QLineEdit()
        self.ed_pass = QtWidgets.QLineEdit()
        self.ed_pass.setEchoMode(QtWidgets.QLineEdit.Password)
        self.cb_role = QtWidgets.QComboBox()
        self.cb_role.addItems(["user", "admin"])
        self.cb_role.setCurrentText(role)
        self.chk_active = QtWidgets.QCheckBox("Ativo")
        self.chk_active.setChecked(active)

        form.addRow("Usuário:", self.ed_user)
        if is_new:
            form.addRow("Senha:", self.ed_pass)
        form.addRow("Função:", self.cb_role)
        form.addRow("", self.chk_active)

        bb = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        form.addRow(bb)

    def data(self):
        return (
            self.ed_user.text().strip(),
            self.ed_pass.text().strip(),
            self.cb_role.currentText(),
            self.chk_active.isChecked(),
        )
