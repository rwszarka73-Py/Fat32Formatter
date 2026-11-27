"""Form1 - FAT32 Formatter (like Form1.vb).

The layout lives in form1.ui. PyStudio regenerates ui_form1.py from it
automatically - don't edit ui_form1.py by hand (like Form1.Designer.vb).
"""
import os
import sys
import tempfile

from PySide6.QtCore import Qt, QThread, QTimer, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QMessageBox

import drives
import fat32
import pystudio_runtime
from pystudio_runtime import Form
import theme
from formatter import FormatJob, is_admin, relaunch_as_admin
from ui_form1 import Ui_Form1

CLUSTERS = [("Default", 0), ("4 KB", 4096), ("8 KB", 8192), ("16 KB", 16384),
            ("32 KB", 32768), ("64 KB", 65536)]


def resource(name):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


class DriveScanner(QThread):
    """Lists drives in the background so the window never freezes (PowerShell takes a second)."""
    found = Signal(list)

    def __init__(self, show_all, parent=None):
        super().__init__(parent)
        self.show_all = show_all

    def run(self):
        self.found.emit(drives.list_drives(self.show_all))


class Form1(Form):
    def __init__(self):
        super().__init__()
        self.ui = Ui_Form1()
        self.ui.setupUi(self)   # builds the controls (like InitializeComponent)
        pystudio_runtime.setup_form(self)   # Anchor, StartPosition, FormBorderStyle...

        self.drives = []
        self.scanner = None
        self.job = None
        self.label_edited = False

        self.apply_theme()
        self.setFixedSize(self.size())
        for text, size in CLUSTERS:
            self.ui.cboCluster.addItem(text, size)
        self.ui.chkCheck.setVisible(not drives.IS_WINDOWS)     # Windows' quick format only
        self.ui.cboDrive.setPlaceholderText("Looking for drives...")

        # Events
        self.ui.btnRefresh.clicked.connect(self.scan_drives)
        self.ui.chkShowAll.toggled.connect(self.scan_drives)
        self.ui.cboDrive.currentIndexChanged.connect(self.show_drive_details)
        self.ui.txtLabel.textEdited.connect(self.label_typed)
        self.ui.btnFormat.clicked.connect(self.start_format)

        # Linux: watch for drives being plugged in (lsblk is instant). Windows: Refresh button.
        self.timer = QTimer(self)
        self.timer.timeout.connect(lambda: self.scan_drives(quiet=True))
        if not drives.IS_WINDOWS:
            self.timer.start(2500)
        self.show_drive_details()
        self.scan_drives()

    # ------------------------------------------------------------------ looks
    def apply_theme(self):
        paths = []
        for name, svg in (("check", theme.CHECK_SVG), ("chevron", theme.CHEVRON_SVG)):
            path = os.path.join(tempfile.gettempdir(), f"fat32formatter_{name}.svg")
            try:
                with open(path, "w") as f:
                    f.write(svg)
            except OSError:
                pass
            paths.append(path)
        self.setStyleSheet(theme.stylesheet(*paths))
        icon = QIcon(resource("icon.svg"))
        self.setWindowIcon(icon)
        self.ui.lblIcon.setPixmap(icon.pixmap(60, 60))
        self.ui.lblDetails.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        self.ui.lblDetails.setTextFormat(Qt.RichText)
        for w in (self.ui.btnRefresh, self.ui.btnFormat, self.ui.cboDrive, self.ui.cboCluster,
                  self.ui.chkShowAll, self.ui.chkCheck):
            w.setCursor(Qt.PointingHandCursor)

    def set_status(self, text, color=None):
        self.ui.lblStatus.setText(text)
        self.ui.lblStatus.setStyleSheet(f"color: {color};" if color else "")

    # ------------------------------------------------------------------ drives
    def scan_drives(self, quiet=False):
        if self.job or (self.scanner and self.scanner.isRunning()):
            return
        if not quiet:
            self.set_status("Looking for drives...")
        self.scanner = DriveScanner(self.ui.chkShowAll.isChecked(), self)
        self.scanner.found.connect(lambda found: self.drives_found(found, quiet))
        self.scanner.start()

    def drives_found(self, found, quiet):
        if self.job:
            return
        old_keys = [d.key() for d in self.drives]
        new_keys = [d.key() for d in found]
        changed = old_keys != new_keys or [d.volumes for d in self.drives] != [d.volumes for d in found]
        if changed:
            current = self.selected_drive()
            self.drives = found
            cbo = self.ui.cboDrive
            cbo.blockSignals(True)
            cbo.clear()
            for d in found:
                cbo.addItem(("🔒  " if d.system else "") + d.title)
            if found:
                ids = [d.id for d in found]
                cbo.setCurrentIndex(ids.index(current.id) if current and current.id in ids else 0)
            else:
                cbo.setCurrentIndex(-1)
                cbo.setPlaceholderText("No USB drives or SD cards found — plug one in")
            cbo.blockSignals(False)
            self.show_drive_details()
        if not quiet or changed:
            n = len(found)
            self.set_status(f"{n} drive{'s' if n != 1 else ''} found." if n else "Ready")

    def selected_drive(self):
        i = self.ui.cboDrive.currentIndex()
        return self.drives[i] if 0 <= i < len(self.drives) else None

    def show_drive_details(self):
        d = self.selected_drive()
        ok = d is not None and not d.system
        self.ui.btnFormat.setEnabled(ok)
        if d is None:
            self.ui.lblDetails.setText("Plug in a USB drive or SD card. It will show up here.")
            self.ui.lblWarning.setText("⚠  Everything on the selected drive will be erased.")
            return
        parts = [x for x in (d.bus, drives.human_size(d.size), d.id if not drives.IS_WINDOWS else f"Disk {d.id}") if x]
        lines = [" · ".join(parts)]
        if d.volumes:
            vols = []
            for where, label, fs in d.volumes[:3]:
                bits = [b for b in (label and f"<b>{label}</b>", fs.upper() if fs else "", where) if b]
                vols.append(" ".join(bits))
            lines.append("Now: " + ",  ".join(vols) + (" …" if len(d.volumes) > 3 else ""))
        else:
            lines.append("Now: no file system")
        if d.size > 32 * 1024 ** 3:
            lines.append(f"<span style='color:{theme.ACCENT}'>Over 32 GB — FAT32 works, but single files "
                         "are still limited to 4 GB.</span>")
        if d.system:
            lines = [f"<span style='color:{theme.ERROR}'><b>This is your system drive.</b> "
                     "It's protected and can't be formatted.</span>"] + lines
        self.ui.lblDetails.setText("<br>".join(lines))
        self.ui.lblWarning.setText(f"⚠  Everything on <b>{d.name}</b> ({drives.human_size(d.size)}) will be erased.")
        if not self.label_edited:
            current = next((v[1] for v in d.volumes if v[1]), "")
            self.ui.txtLabel.setText(fat32.clean_label(current) or "USB")

    def label_typed(self, text):
        self.label_edited = True
        clean = fat32.clean_label(text) if text.strip() else ""
        if clean != text:
            pos = self.ui.txtLabel.cursorPosition()
            self.ui.txtLabel.setText(clean)
            self.ui.txtLabel.setCursorPosition(min(pos, len(clean)))

    # ------------------------------------------------------------------ format
    def start_format(self):
        d = self.selected_drive()
        if d is None or d.system:
            return
        if drives.IS_WINDOWS and not is_admin():
            r = QMessageBox.question(self, "Administrator rights needed",
                                     "Formatting a drive needs administrator rights.\n\n"
                                     "Restart FAT32 Formatter as administrator?",
                                     QMessageBox.Yes | QMessageBox.Cancel, QMessageBox.Yes)
            if r == QMessageBox.Yes and relaunch_as_admin():
                self.close()
            return
        cluster = self.ui.cboCluster.currentData() or 0
        try:                                              # catch impossible combinations before erasing anything
            fat32.plan(max(d.size - 1024 * 1024, 0), d.sector_size, cluster)
        except fat32.Fat32Error as e:
            QMessageBox.warning(self, "Can't format as FAT32", str(e))
            return

        box = QMessageBox(self)
        box.setIcon(QMessageBox.Warning)
        box.setWindowTitle("Erase this drive?")
        box.setText(f"<b>Everything on {d.name} ({drives.human_size(d.size)}) will be erased.</b>")
        vols = ", ".join(" ".join(x for x in (v[0], v[1]) if x) for v in d.volumes if v[0] or v[1])
        box.setInformativeText((f"Current contents: {vols}\n\n" if vols else "") +
                               "This can't be undone. Continue?")
        erase = box.addButton("Erase and Format", QMessageBox.DestructiveRole)
        box.addButton(QMessageBox.Cancel)
        box.setDefaultButton(QMessageBox.Cancel)
        box.exec()
        if box.clickedButton() is not erase:
            return

        self.set_busy(True)
        self.ui.progressBar.setRange(0, 100)
        self.ui.progressBar.setValue(0)
        self.job = FormatJob(d, self.ui.txtLabel.text(), cluster, self.ui.chkCheck.isChecked(), self)
        self.job.progress.connect(self.format_progress)
        self.job.finished_ok.connect(self.format_done)
        self.job.failed.connect(self.format_failed)
        self.job.start()

    def format_progress(self, pct, text):
        bar = self.ui.progressBar
        if pct < 0:
            bar.setRange(0, 0)                    # busy animation
        else:
            bar.setRange(0, 100)
            bar.setValue(pct)
        self.set_status(text)

    def format_done(self, message):
        self.ui.progressBar.setRange(0, 100)
        self.ui.progressBar.setValue(100)
        self.set_status("✓  " + message, theme.SUCCESS)
        self.finish_job()

    def format_failed(self, message):
        self.ui.progressBar.setRange(0, 100)
        self.ui.progressBar.setValue(0)
        self.set_status("✕  " + message, theme.ERROR)
        if not message.startswith("Canceled"):
            QMessageBox.critical(self, "Format failed", message)
        self.finish_job()

    def finish_job(self):
        self.job = None
        self.set_busy(False)
        self.label_edited = False
        QTimer.singleShot(1500, lambda: self.scan_drives(quiet=True))

    def set_busy(self, busy):
        for w in (self.ui.cboDrive, self.ui.btnRefresh, self.ui.chkShowAll, self.ui.txtLabel,
                  self.ui.cboCluster, self.ui.chkCheck, self.ui.btnFormat):
            w.setEnabled(not busy)
        self.ui.btnFormat.setText("Formatting..." if busy else "Format as FAT32")
        if not busy:
            self.show_drive_details()

    def closeEvent(self, event):
        if self.job and self.job.isRunning():
            QMessageBox.information(self, "Still formatting",
                                    "Please wait until formatting finishes before closing.")
            event.ignore()
            return
        super().closeEvent(event)
