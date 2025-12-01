import sys; print("PY:", sys.executable)
from PySide6.QtWidgets import QApplication, QLabel

app = QApplication(sys.argv)
w = QLabel("PySide6 OK! 🚀")
w.resize(240, 80)
w.show()
sys.exit(app.exec())
