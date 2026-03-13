from PySide6.QtWidgets import QWidget, QVBoxLayout, QPushButton
from PySide6.QtCore import Signal

class Sidebar(QWidget):
    version_selected = Signal(str)

    def __init__(self):
        super().__init__()
        self.layout = QVBoxLayout(self)
        self.layout.setSpacing(6)

        # Buttons
        self.release_btn = self.create_button("Latest Release")
        self.snapshot_btn = self.create_button("Latest Snapshot")
        self.custom_btn = self.create_button("Custom")

        self.layout.addStretch()
        self.custom_buttons = []

        # Connect
        self.release_btn.clicked.connect(lambda: self.version_selected.emit("latest_release"))
        self.snapshot_btn.clicked.connect(lambda: self.version_selected.emit("latest_snapshot"))
        self.custom_btn.clicked.connect(lambda: self.version_selected.emit("custom_menu"))

    def create_button(self, text):
        btn = QPushButton(text)
        btn.setCheckable(True)
        btn.setObjectName("sidebarButton")
        self.layout.addWidget(btn)
        return btn

    def add_custom_version(self, name, version):
        btn = self.create_button(name)
        btn.clicked.connect(lambda: self.version_selected.emit(version))
        self.custom_buttons.append(btn)