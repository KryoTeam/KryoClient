from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel,
    QSlider, QPushButton, QFileDialog
)
from PySide6.QtCore import Qt


class SettingsPage(QWidget):

    def __init__(self):
        super().__init__()

        layout = QVBoxLayout(self)

        self.ram_label = QLabel("RAM Allocation")
        self.ram_slider = QSlider(Qt.Horizontal)
        self.ram_slider.setRange(512, 8192)

        self.java_btn = QPushButton("Select Java Path")
        self.dir_btn = QPushButton("Select Game Directory")

        layout.addWidget(self.ram_label)
        layout.addWidget(self.ram_slider)
        layout.addWidget(self.java_btn)
        layout.addWidget(self.dir_btn)
        layout.addStretch()

        self.java_btn.clicked.connect(self.select_java)
        self.dir_btn.clicked.connect(self.select_directory)

    def select_java(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select Java")
        if path:
            self.parent().config["java_path"] = path

    def select_directory(self):
        path = QFileDialog.getExistingDirectory(self, "Select Directory")
        if path:
            self.parent().config["game_directory"] = path