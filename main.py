"""Fat32Formatter - startup (like Program.vb / Sub Main)."""
import os
import sys

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

import pystudio_runtime
from form1 import Form1, resource


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("FAT32 Formatter")
    app.setDesktopFileName("fat32formatter")     # dock icon on Ubuntu (Wayland)
    pystudio_runtime.setup_app(app)   # name, version and icon from the .pyproj
    app.setStyle("Fusion")                       # same look on Linux and Windows
    app.setWindowIcon(QIcon(resource("icon.svg")))
    form = Form1()
    form.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
