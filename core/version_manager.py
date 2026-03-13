import minecraft_launcher_lib

class VersionManager:

    def __init__(self, minecraft_directory):
        self.minecraft_directory = minecraft_directory

    def get_versions(self):

        versions = minecraft_launcher_lib.utils.get_version_list()

        return [v["id"] for v in versions if v["type"] == "release"]

    def install_version(self, version, callback):

        callback("Installing Minecraft " + version)

        minecraft_launcher_lib.install.install_minecraft_version(
            version,
            self.minecraft_directory
        )

        callback("Installation finished")