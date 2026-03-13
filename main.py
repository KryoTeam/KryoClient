from PySide6.QtWidgets import QApplication
import sys
from ui.main_window import MainWindow
from utils.config import load_config

if __name__ == "__main__":
    app = QApplication(sys.argv)

    config = load_config()
    window = MainWindow(config)
    window.show()

    sys.exit(app.exec())