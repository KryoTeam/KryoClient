import threading
import subprocess
import minecraft_launcher_lib

class Launcher:

    def __init__(self, minecraft_dir, logger):
        self.minecraft_dir = minecraft_dir
        self.logger = logger

    def launch(self, version, username, ram=4096, loader="vanilla"):
        thread = threading.Thread(
            target=self._launch,
            args=(version, username, ram, loader)
        )
        thread.start()

    def _launch(self, version, username, ram, loader):
        try:
            # Install if missing
            minecraft_launcher_lib.install.install_minecraft_version(version, self.minecraft_dir)

            # Launch options
            options = {
                "username": username,
                "uuid": "",
                "token": "",
                "jvmArguments": [f"-Xmx{ram}M"]
            }

            command = minecraft_launcher_lib.command.get_minecraft_command(
                version,
                self.minecraft_dir,
                options
            )

            process = subprocess.Popen(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True
            )

            for line in process.stdout:
                self.logger(line.strip())

        except Exception as e:
            self.logger(f"[ERROR] {e}")