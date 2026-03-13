import os
import sys
import threading
import json
import requests
import subprocess
import time

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QLabel, QPushButton,
    QTextEdit, QComboBox, QLineEdit, QFileDialog, QStackedWidget
)
from PySide6.QtGui import QPixmap, QIcon
from PySide6.QtCore import Qt, QSize

import minecraft_launcher_lib
from core.launcher import Launcher
from utils.logger import Logger
from pypresence import Presence

# ---------------- CONFIG ----------------
USERS_FILE = "users.json"
CUSTOM_INSTALLS_FILE = "custom_installations.json"
LOGIN_BG = "assets/images/login_bg.png"
QSS_FILE = "assets/styles.qss"
DISCORD_CLIENT_ID = "1482013986852442152"  # <--- Replace with your Discord App ID


def load_stylesheet(path):
    if os.path.exists(path):
        with open(path, "r") as f:
            return f.read()
    return ""


class MainWindow(QMainWindow):
    def __init__(self, config):
        super().__init__()
        self.config = config
        self.minecraft_dir = "./minecraft"
        self.selected_version = None
        self.selected_loader = "vanilla"
        self.custom_installations = []

        # Load users and custom installations
        self.load_users()
        self.load_custom_installations()

        self.setWindowTitle("KryoClient")
        self.resize(1200, 700)

        root = QWidget()
        self.setCentralWidget(root)
        main_layout = QHBoxLayout(root)

        # ---------------- SIDEBAR ----------------
        self.sidebar = QWidget()
        self.sidebar.setFixedWidth(230)
        sidebar_layout = QVBoxLayout(self.sidebar)
        sidebar_layout.setSpacing(5)
        sidebar_layout.setContentsMargins(5, 5, 5, 5)

        # Profile widget
        self.profile_widget = QWidget()
        profile_layout = QHBoxLayout(self.profile_widget)
        profile_layout.setContentsMargins(0, 0, 0, 0)
        profile_layout.setSpacing(5)

        self.skin_label = QLabel()
        self.skin_label.setFixedSize(32, 32)
        self.user_button = QPushButton(self.selected_user)
        self.user_button.setFlat(True)
        self.user_button.clicked.connect(lambda: self.pages.setCurrentWidget(self.user_page))

        profile_layout.addWidget(self.skin_label)
        profile_layout.addWidget(self.user_button)
        profile_layout.addStretch()
        sidebar_layout.addWidget(self.profile_widget)
        self.load_skin(self.selected_user)

        # Sidebar main buttons
        self.release_btn = QPushButton("Latest Release")
        self.snapshot_btn = QPushButton("Latest Snapshot")
        self.custom_btn = QPushButton("Custom")
        self.sidebar_buttons = [self.release_btn, self.snapshot_btn, self.custom_btn]

        for btn in self.sidebar_buttons:
            btn.setCheckable(True)
            sidebar_layout.addWidget(btn)

        sidebar_layout.addStretch(1)

        # ---------------- HORIZONTAL ICON BUTTONS ----------------
        self.icon_button_container = QWidget()
        icon_layout = QHBoxLayout(self.icon_button_container)
        icon_layout.setContentsMargins(0, 0, 0, 0)
        icon_layout.setSpacing(5)
        self.icon_button_container.setFixedHeight(50)

        self.open_version_btn = QPushButton()
        self.open_mods_btn = QPushButton()
        self.settings_btn = QPushButton()

        buttons = [self.open_version_btn, self.open_mods_btn, self.settings_btn]
        icons = ["assets/icons/folder.png", "assets/icons/mods.png", "assets/icons/settings.png"]
        tooltips = ["Open version folder", "Open mods folder", "Settings"]

        sidebar_width = 230
        spacing = 5
        button_width = (sidebar_width - spacing * 2) / 3

        for i, btn in enumerate(buttons):
            btn.setIcon(QIcon(icons[i]))
            btn.setIconSize(QSize(32, 32))
            btn.setFixedSize(int(button_width), 40)
            btn.setFlat(True)
            btn.setToolTip(tooltips[i])
            icon_layout.addWidget(btn)

        self.open_version_btn.clicked.connect(self.open_version_folder)
        self.open_mods_btn.clicked.connect(self.open_mods_folder)
        self.settings_btn.clicked.connect(self.toggle_settings_page)

        sidebar_layout.addWidget(self.icon_button_container)

        # Play button
        self.play_btn = QPushButton("PLAY\nNo version selected")
        self.play_btn.setMinimumHeight(70)
        sidebar_layout.addWidget(self.play_btn)

        main_layout.addWidget(self.sidebar)

        # ---------------- STACKED PAGES ----------------
        self.pages = QStackedWidget()
        main_layout.addWidget(self.pages)

        self.launcher_page = self.build_launcher_page()
        self.creator_page = self.build_creator_page()
        self.user_page = self.build_user_page()

        self.pages.addWidget(self.launcher_page)
        self.pages.addWidget(self.creator_page)
        self.pages.addWidget(self.user_page)
        self.pages.setCurrentWidget(self.launcher_page)

        # ---------------- CONNECTIONS ----------------
        self.release_btn.clicked.connect(self.select_latest_release)
        self.snapshot_btn.clicked.connect(self.select_latest_snapshot)
        self.custom_btn.clicked.connect(self.toggle_creator)
        self.play_btn.clicked.connect(self.launch_game)

        # Launcher instance
        self.launcher = Launcher(self.minecraft_dir, Logger(self.append_log))

        # Add saved custom installations to sidebar
        for install in self.custom_installations:
            btn = QPushButton(install["name"])
            btn.setCheckable(True)
            btn.clicked.connect(lambda checked, i=install: self.select_custom_installation(
                i["name"], i["version"], i["loader"], i["dir"]
            ))
            self.sidebar.layout().insertWidget(3 + self.custom_installations.index(install), btn)

        # Apply QSS
        self.apply_stylesheet(QSS_FILE)

        # ---------------- Discord RPC ----------------
        self.discord_rpc = None
        self.discord_connected = False
        self.init_discord_rpc()

    # ---------------- DISCORD RPC ----------------
    def init_discord_rpc(self):
        try:
            self.discord_rpc = Presence(DISCORD_CLIENT_ID)
            self.discord_rpc.connect()
            self.discord_connected = True
            self.update_discord_rpc("Launcher Opened", "Idle")
        except Exception as e:
            self.append_log(f"Discord RPC failed: {e}")

    def update_discord_rpc(self, state="Idle", details=None):
        if not self.discord_connected:
            return

        large_image = "icon.png"
        large_text = "KryoClient"
        small_image = "icon.png"
        small_text = f"Version: {self.selected_version or 'None'}"

        try:
            self.discord_rpc.update(
                state=state,
                details=details or f"{self.selected_loader} {self.selected_version or 'None'}",
                large_image=large_image,
                large_text=large_text,
                small_image=small_image,
                small_text=small_text,
                start=time.time()
            )
        except Exception as e:
            self.append_log(f"Failed to update Discord RPC: {e}")

    # ---------------- USERS ----------------
    def load_users(self):
        if os.path.exists(USERS_FILE):
            with open(USERS_FILE, "r") as f:
                data = json.load(f)
                self.users = data.get("users", [{"username": "Player"}])
                self.selected_user = data.get("last_selected", self.users[0]["username"])
        else:
            self.users = [{"username": "Player"}]
            self.selected_user = "Player"
            self.save_users()

    def save_users(self):
        data = {
            "users": self.users,
            "last_selected": self.selected_user
        }
        with open(USERS_FILE, "w") as f:
            json.dump(data, f, indent=4)

    # ---------------- GLOBAL CUSTOM INSTALLATIONS ----------------
    def load_custom_installations(self):
        if os.path.exists(CUSTOM_INSTALLS_FILE):
            with open(CUSTOM_INSTALLS_FILE, "r") as f:
                self.custom_installations = json.load(f)
        else:
            self.custom_installations = []

    def save_custom_installations(self):
        with open(CUSTOM_INSTALLS_FILE, "w") as f:
            json.dump(self.custom_installations, f, indent=4)

    # ---------------- SKIN ----------------
    def load_skin(self, username):
        try:
            r = requests.get(f"https://mc-heads.net/avatar/{username}/64")
            pixmap = QPixmap()
            pixmap.loadFromData(r.content)
            self.skin_label.setPixmap(pixmap.scaled(32, 32))
            self.user_button.setText(username)
        except:
            pixmap = QPixmap(32, 32)
            pixmap.fill(Qt.gray)
            self.skin_label.setPixmap(pixmap)

    # ---------------- LAUNCHER PAGE ----------------
    def build_launcher_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(5)

        self.tabs = QTextEdit()
        self.tabs.setReadOnly(True)
        layout.addWidget(self.tabs)

        return page

    # ---------------- CUSTOM INSTALLER ----------------
    def build_creator_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(5)

        self.close_btn = QPushButton("X Close")
        self.close_btn.setFixedWidth(80)
        self.close_btn.clicked.connect(lambda: self.pages.setCurrentWidget(self.launcher_page))
        layout.addWidget(self.close_btn, alignment=Qt.AlignRight)

        layout.addWidget(QLabel("Installation Name"))
        self.name_input = QLineEdit()
        layout.addWidget(self.name_input)

        layout.addWidget(QLabel("Loader"))
        self.loader_box = QComboBox()
        self.loader_box.addItems(["vanilla", "fabric", "forge", "neoforge"])
        layout.addWidget(self.loader_box)

        layout.addWidget(QLabel("Version"))
        self.version_box = QComboBox()
        versions = minecraft_launcher_lib.utils.get_version_list()
        for v in versions:
            self.version_box.addItem(v["id"])
        layout.addWidget(self.version_box)

        dir_layout = QHBoxLayout()
        self.dir_label = QLabel(self.minecraft_dir)
        self.dir_btn = QPushButton("Select Directory")
        self.dir_btn.clicked.connect(self.select_directory)
        dir_layout.addWidget(self.dir_label)
        dir_layout.addWidget(self.dir_btn)
        layout.addLayout(dir_layout)

        self.create_btn = QPushButton("Create Installation")
        self.create_btn.clicked.connect(self.create_custom_installation)
        layout.addWidget(self.create_btn)

        layout.addStretch()
        return page

    def toggle_creator(self):
        if self.pages.currentWidget() == self.creator_page:
            self.pages.setCurrentWidget(self.launcher_page)
        else:
            self.pages.setCurrentWidget(self.creator_page)

    def select_directory(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Minecraft Directory")
        if folder:
            self.minecraft_dir = folder
            self.dir_label.setText(folder)

    def create_custom_installation(self):
        name = self.name_input.text()
        version = self.version_box.currentText()
        loader = self.loader_box.currentText()
        directory = self.minecraft_dir

        btn = QPushButton(name)
        btn.setCheckable(True)
        btn.clicked.connect(lambda checked, n=name, v=version, l=loader, d=directory: self.select_custom_installation(n, v, l, d))
        self.sidebar.layout().insertWidget(3 + len(self.custom_installations), btn)

        self.custom_installations.append({"name": name, "version": version, "loader": loader, "dir": directory})
        self.save_custom_installations()
        self.append_log(f"Created installation: {name}")
        self.pages.setCurrentWidget(self.launcher_page)

    def select_custom_installation(self, name, version, loader, directory):
        self.selected_version = version
        self.selected_loader = loader
        self.minecraft_dir = directory
        self.update_play_button()
        self.update_discord_rpc("Playing Minecraft", f"{loader} {version}")

    # ---------------- SIDEBAR BUTTONS ----------------
    def select_latest_release(self):
        for b in self.sidebar_buttons:
            b.setChecked(False)
        self.release_btn.setChecked(True)
        versions = minecraft_launcher_lib.utils.get_version_list()
        for v in versions:
            if v["type"] == "release":
                self.selected_version = v["id"]
                break
        self.selected_loader = "vanilla"
        self.update_play_button()
        self.update_discord_rpc("Playing Minecraft", f"Release {self.selected_version}")

    def select_latest_snapshot(self):
        for b in self.sidebar_buttons:
            b.setChecked(False)
        self.snapshot_btn.setChecked(True)
        versions = minecraft_launcher_lib.utils.get_version_list()
        for v in versions:
            if v["type"] == "snapshot":
                self.selected_version = v["id"]
                break
        self.selected_loader = "vanilla"
        self.update_play_button()
        self.update_discord_rpc("Playing Minecraft", f"Snapshot {self.selected_version}")

    # ---------------- PLAY BUTTON ----------------
    def update_play_button(self):
        self.play_btn.setText(f"PLAY\n{self.selected_loader} {self.selected_version}")

    def append_log(self, text):
        self.tabs.append(text)

    def launch_game(self):
        if not self.selected_version:
            self.append_log("No version selected")
            return
        self.append_log(f"Launching {self.selected_version}")
        self.update_discord_rpc("In Game", f"{self.selected_loader} {self.selected_version}")
        threading.Thread(target=lambda: self.launcher.launch(
            self.selected_version, self.selected_user, loader=self.selected_loader
        )).start()

    # ---------------- USER PAGE ----------------
    def build_user_page(self):
        page = QWidget()
        layout = QHBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        left = QVBoxLayout()
        left.setContentsMargins(20, 20, 20, 20)
        left.setSpacing(5)
        title = QLabel("KryoClient")
        left.addWidget(title)

        self.user_box = QComboBox()
        for u in self.users:
            self.user_box.addItem(u["username"])
        self.user_box.setCurrentText(self.selected_user)
        left.addWidget(self.user_box)

        self.logout_btn = QPushButton("Logout")
        left.addWidget(self.logout_btn)

        self.login_btn = QPushButton("Play")
        left.addWidget(self.login_btn)

        left.addWidget(QLabel("Create User"))
        self.new_user_input = QLineEdit()
        left.addWidget(self.new_user_input)
        self.new_user_btn = QPushButton("Login")
        left.addWidget(self.new_user_btn)

        left.addStretch()

        right = QLabel()
        if os.path.exists(LOGIN_BG):
            pixmap = QPixmap(LOGIN_BG).scaled(600, 700, Qt.KeepAspectRatioByExpanding)
            right.setPixmap(pixmap)
        right.setFixedWidth(600)

        layout.addLayout(left)
        layout.addWidget(right)

        self.new_user_btn.clicked.connect(self.create_user)
        self.logout_btn.clicked.connect(self.delete_user)
        self.login_btn.clicked.connect(self.select_user)

        return page

    def create_user(self):
        username = self.new_user_input.text()
        if username:
            self.users.append({"username": username})
            self.user_box.addItem(username)
            self.selected_user = username
            self.load_skin(username)
            self.save_users()
            self.pages.setCurrentWidget(self.launcher_page)

    def delete_user(self):
        username = self.user_box.currentText()
        if username in [u["username"] for u in self.users]:
            self.users = [u for u in self.users if u["username"] != username]
            self.user_box.removeItem(self.user_box.currentIndex())
            if self.users:
                self.selected_user = self.users[0]["username"]
            else:
                self.selected_user = "Player"
                self.users = [{"username": self.selected_user}]
            self.load_skin(self.selected_user)
            self.save_users()

    def select_user(self):
        self.selected_user = self.user_box.currentText()
        self.load_skin(self.selected_user)
        self.save_users()
        self.pages.setCurrentWidget(self.launcher_page)

    # ---------------- FOLDER & SETTINGS BUTTONS ----------------
    def open_version_folder(self):
        if not self.selected_version:
            self.append_log("No version selected")
            return
        version_folder = os.path.join(self.minecraft_dir, "versions", self.selected_version)
        os.makedirs(version_folder, exist_ok=True)
        self.open_folder(version_folder)
        self.append_log(f"Opened version folder: {version_folder}")

    def open_mods_folder(self):
        if not self.selected_version:
            self.append_log("No version selected")
            return
        version_folder = os.path.join(self.minecraft_dir, "versions", self.selected_version)
        mods_folder = os.path.join(version_folder, "mods")
        if not os.path.exists(mods_folder):
            mods_folder = os.path.join(version_folder, "resourcepacks")
            os.makedirs(mods_folder, exist_ok=True)
        self.open_folder(mods_folder)
        self.append_log(f"Opened mods/resourcepacks folder: {mods_folder}")

    def open_folder(self, path):
        path = os.path.abspath(path)
        if not os.path.exists(path):
            os.makedirs(path, exist_ok=True)
        if sys.platform == "win32":
            os.startfile(path)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path])

    def toggle_settings_page(self):
        try:
            from ui.settings_page import SettingsPage
            if not hasattr(self, "settings_page"):
                self.settings_page = SettingsPage()
                self.pages.addWidget(self.settings_page)
            if self.pages.currentWidget() == self.settings_page:
                self.pages.setCurrentWidget(self.launcher_page)
            else:
                self.pages.setCurrentWidget(self.settings_page)
        except Exception as e:
            self.append_log(f"Failed to open settings page: {e}")

    # ---------------- STYLESHEET ----------------
    def apply_stylesheet(self, path=QSS_FILE):
        stylesheet = load_stylesheet(path)
        if stylesheet:
            self.setStyleSheet(stylesheet)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow(config={})
    window.show()
    sys.exit(app.exec())