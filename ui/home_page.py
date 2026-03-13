from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton, QComboBox


class HomePage(QWidget):

    def __init__(self):
        super().__init__()

        layout = QVBoxLayout(self)

        self.title = QLabel("Minecraft Launcher")

        self.version_box = QComboBox()

        self.play_btn = QPushButton("PLAY")

        layout.addWidget(self.title)
        layout.addWidget(self.version_box)
        layout.addWidget(self.play_btn)