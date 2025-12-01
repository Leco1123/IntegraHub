# main.py
import sys
import traceback

from PySide6 import QtWidgets
from PySide6 import QtGui

import formatador_balancete
from theme import DARK_QSS
from ui.login_window import LoginWindow
from ui.main_window import MainWindow
from ui.admin_panel import AdminPanel
from ui.manuais_window import ManuaisWindow
from ui.macro_regina import MacroRegina
from ui.macro_folha import MacroFolha
from ui.macro_fiscal import MacroFiscal
from ui.controle_integracao import ControleIntegracao
from ui.painel_extra import PainelExtraDialog  # BI Dinâmico


class App(QtWidgets.QApplication):
    def __init__(self, argv):
        super().__init__(argv)
        self.setStyleSheet(DARK_QSS)
        self.setWindowIcon(QtGui.QIcon("croc_icon.ico"))

        self.login = LoginWindow()
        self.login.authenticated.connect(self._on_auth)
        self.login.show()

        self.main: MainWindow | None = None

    # -------------------------------------------------
    # Após login
    # -------------------------------------------------
    def _on_auth(self, role: str, username: str):
        """
        Chamado quando o LoginWindow emite authenticated(role, username).
        Aqui a gente passa o username para o MainWindow para aparecer na saudação.
        """
        try:
            # >>> CORRIGIDO: agora passamos também o user_name <<<
            self.main = MainWindow(role=role, user_name=username)

            self.main.open_admin.connect(self._show_admin)
            self.main.open_module.connect(self._open_module)

            self.login.close()
            self.main.show()
        except Exception as e:
            QtWidgets.QMessageBox.critical(
                None,
                "Erro ao abrir painel",
                f"{e}\n\n{traceback.format_exc()}",
            )

    # -------------------------------------------------
    # Painel de administração
    # -------------------------------------------------
    def _show_admin(self):
        if self.main is None:
            return

        dlg = AdminPanel(self.main)
        dlg.exec()

        # Recarrega os status & habilitação dos cards ao fechar o admin
        if hasattr(self.main, "reload_statuses"):
            self.main.reload_statuses()

    # -------------------------------------------------
    # Abertura dos módulos (cards)
    # -------------------------------------------------
    def _open_module(self, module_key: str):
        """
        module_key é o ID interno do módulo (regina, folha, fiscal, etc).
        """

        if self.main is None:
            return

        # Caso especial: IntegraBalanceX (Tkinter / xlwings)
        if module_key == "integrabalancex":
            try:
                formatador_balancete.abrir_formatador_balancete()
            except Exception as e:
                QtWidgets.QMessageBox.critical(
                    self.main,
                    "Erro ao abrir IntegraBalanceX",
                    f"{e}\n\n{traceback.format_exc()}",
                )
            return

        # Demais módulos: janelas Qt baseadas em QDialog
        dlg_map = {
            "regina":   MacroRegina,        # Macro Maritaca
            "folha":    MacroFolha,         # Macro Folha
            "fiscal":   MacroFiscal,        # Macro Fiscal
            "manuais":  ManuaisWindow,      # IntegraDocs
            "integracao": ControleIntegracao,  # IntegraFlow
            "admin":    PainelExtraDialog,  # IntegraAnalytics / BI Dinâmico
        }

        dlg_cls = dlg_map.get(module_key)
        if not dlg_cls:
            QtWidgets.QMessageBox.warning(
                self.main,
                "Módulo não configurado",
                f"O módulo interno '{module_key}' ainda não foi configurado no main.py.",
            )
            return

        try:
            dlg = dlg_cls(self.main)
            dlg.exec()
        except Exception as e:
            QtWidgets.QMessageBox.critical(
                self.main,
                "Erro ao abrir módulo",
                f"{e}\n\n{traceback.format_exc()}",
            )


if __name__ == "__main__":
    app = App(sys.argv)
    sys.exit(app.exec())
