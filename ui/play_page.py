from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton, QComboBox


class PlayPage(QWidget):

    def __init__(self):

        super().__init__()

        layout = QVBoxLayout(self)

        self.title = QLabel("Minecraft Launcher")
        self.title.setObjectName("title")

        self.version_box = QComboBox()

        self.play_btn = QPushButton("PLAY")
        self.play_btn.setObjectName("playButton")

        layout.addWidget(self.title)
        layout.addWidget(self.version_box)
        layout.addWidget(self.play_btn)