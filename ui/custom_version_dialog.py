from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QLabel,
    QComboBox,
    QPushButton
)

import minecraft_launcher_lib


class CustomVersionDialog(QDialog):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("Create Custom Version")

        layout = QVBoxLayout(self)

        self.combo = QComboBox()

        versions = minecraft_launcher_lib.utils.get_version_list()

        for v in versions:
            self.combo.addItem(v["id"])

        self.create_btn = QPushButton("Create")

        layout.addWidget(QLabel("Select Minecraft Version"))
        layout.addWidget(self.combo)
        layout.addWidget(self.create_btn)