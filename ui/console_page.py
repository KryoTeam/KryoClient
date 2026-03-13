from PySide6.QtWidgets import QWidget, QVBoxLayout, QTextEdit

class ConsolePage(QWidget):

    def __init__(self):
        super().__init__()

        layout = QVBoxLayout(self)

        self.console = QTextEdit()
        self.console.setReadOnly(True)

        layout.addWidget(self.console)

    def append(self, text):
        self.console.append(text)