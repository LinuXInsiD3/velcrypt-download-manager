from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QApplication, QComboBox, QDialog, QDialogButtonBox, QFileDialog,
    QFormLayout, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMainWindow,
    QMessageBox, QPushButton, QProgressBar, QSpinBox, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QWidget,
)

from vdm.aria2 import Aria2Client, Aria2Daemon, Aria2Error


def human_bytes(value: int) -> str:
    amount = float(value)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if amount < 1024 or unit == "TB":
            return f"{amount:.1f} {unit}"
        amount /= 1024
    return f"{amount:.1f} TB"


class AddDownloadDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Tambah Download")
        self.setMinimumWidth(520)
        layout = QFormLayout(self)
        self.url = QLineEdit()
        self.url.setPlaceholderText("https://example.com/file.zip")
        self.connections = QSpinBox()
        self.connections.setRange(1, 16)
        self.connections.setValue(8)
        self.directory = QLineEdit(str(Path.home() / "Downloads"))
        browse = QPushButton("Pilih…")
        browse.clicked.connect(self.choose_directory)
        dir_row = QHBoxLayout()
        dir_row.addWidget(self.directory, 1)
        dir_row.addWidget(browse)
        layout.addRow("URL:", self.url)
        layout.addRow("Koneksi:", self.connections)
        layout.addRow("Simpan ke:", dir_row)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Cancel |
            QDialogButtonBox.StandardButton.Add
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def choose_directory(self):
        folder = QFileDialog.getExistingDirectory(self, "Pilih folder", self.directory.text())
        if folder:
            self.directory.setText(folder)


class MainWindow(QMainWindow):
    def __init__(self, client: Aria2Client, daemon: Aria2Daemon):
        super().__init__()
        self.client = client
        self.daemon = daemon
        self.setWindowTitle("Velcrypt Download Manager")
        self.resize(1050, 650)
        self.setMinimumSize(780, 480)
        self._build_ui()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh_downloads)
        self.timer.start(1000)
        self.refresh_downloads()

    def _build_ui(self):
        central = QWidget()
        root = QVBoxLayout(central)
        root.setContentsMargins(18, 16, 18, 16)
        root.setSpacing(12)

        header = QHBoxLayout()
        brand = QVBoxLayout()
        title = QLabel("VELCRYPT <span style='color:#49a6ff'>DOWNLOAD MANAGER</span>")
        title.setObjectName("brand")
        subtitle = QLabel("Alpha • Powered by aria2")
        subtitle.setObjectName("muted")
        brand.addWidget(title)
        brand.addWidget(subtitle)
        header.addLayout(brand)
        header.addStretch()
        self.speed_label = QLabel("↓ 0 B/s")
        self.speed_label.setObjectName("speed")
        header.addWidget(self.speed_label)
        root.addLayout(header)

        toolbar = QHBoxLayout()
        add_btn = QPushButton("＋  Tambah URL")
        add_btn.setObjectName("primary")
        add_btn.clicked.connect(self.add_download)
        pause_btn = QPushButton("Ⅱ  Pause")
        pause_btn.clicked.connect(self.pause_selected)
        resume_btn = QPushButton("▶  Resume")
        resume_btn.clicked.connect(self.resume_selected)
        remove_btn = QPushButton("✕  Hapus")
        remove_btn.clicked.connect(self.remove_selected)
        toolbar.addWidget(add_btn)
        toolbar.addWidget(pause_btn)
        toolbar.addWidget(resume_btn)
        toolbar.addWidget(remove_btn)
        toolbar.addStretch()
        self.filter_box = QComboBox()
        self.filter_box.addItems(["Semua download", "Aktif", "Selesai", "Menunggu"])
        self.filter_box.currentIndexChanged.connect(self.refresh_downloads)
        toolbar.addWidget(self.filter_box)
        root.addLayout(toolbar)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Nama file", "Status", "Progress", "Ukuran", "Kecepatan"])
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for col in range(1, 5):
            self.table.horizontalHeader().setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)
        self.table.setAlternatingRowColors(True)
        root.addWidget(self.table, 1)

        footer = QHBoxLayout()
        self.status_label = QLabel("Siap")
        self.status_label.setObjectName("muted")
        footer.addWidget(self.status_label)
        footer.addStretch()
        footer.addWidget(QLabel("VDM 0.1.0 Alpha"))
        root.addLayout(footer)
        self.setCentralWidget(central)

        menu = self.menuBar().addMenu("File")
        quit_action = QAction("Keluar", self)
        quit_action.triggered.connect(self.close)
        menu.addAction(quit_action)

        self.setStyleSheet("""
            QMainWindow, QWidget { background:#111827; color:#e5e7eb; font-size:13px; }
            QMenuBar, QMenu { background:#172033; color:#e5e7eb; }
            QMenuBar::item:selected, QMenu::item:selected { background:#26364f; }
            QLabel#brand { font-size:19px; font-weight:800; letter-spacing:1px; }
            QLabel#muted { color:#94a3b8; }
            QLabel#speed { color:#67c1ff; font-size:15px; font-weight:700; padding:8px 12px; }
            QPushButton { background:#263449; border:1px solid #35465f; border-radius:7px; padding:9px 13px; }
            QPushButton:hover { background:#344761; }
            QPushButton#primary { background:#1676d2; border-color:#2589e8; font-weight:700; }
            QPushButton#primary:hover { background:#2389e8; }
            QLineEdit, QSpinBox, QComboBox { background:#1b2739; border:1px solid #35465f; border-radius:6px; padding:7px; }
            QTableWidget { background:#151f2f; alternate-background-color:#192538; gridline-color:#29384d; border:1px solid #29384d; border-radius:8px; }
            QHeaderView::section { background:#202e43; color:#cbd5e1; padding:10px; border:0; }
            QTableWidget::item { padding:7px; }
            QTableWidget::item:selected { background:#1e4c79; }
            QProgressBar { background:#263449; border:0; border-radius:5px; text-align:center; min-width:130px; color:#fff; }
            QProgressBar::chunk { background:#1686e5; border-radius:5px; }
        """)

    def add_download(self):
        dialog = AddDownloadDialog(self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        url = dialog.url.text().strip()
        if not url.startswith(("http://", "https://", "ftp://", "sftp://")):
            QMessageBox.warning(self, "URL tidak valid", "Masukkan URL HTTP, HTTPS, FTP, atau SFTP yang valid.")
            return
        folder = Path(dialog.directory.text()).expanduser()
        if not folder.exists():
            try:
                folder.mkdir(parents=True, exist_ok=True)
            except OSError as exc:
                QMessageBox.critical(self, "Folder gagal dibuat", str(exc))
                return
        options = {
            "dir": str(folder),
            "split": str(dialog.connections.value()),
            "max-connection-per-server": str(dialog.connections.value()),
            "continue": "true",
        }
        try:
            gid = self.client.call("aria2.addUri", [[url], options])
            self.status_label.setText(f"Download ditambahkan • GID {gid[:8]}")
            self.refresh_downloads()
        except Aria2Error as exc:
            QMessageBox.critical(self, "Gagal menambahkan download", str(exc))

    def _selected_gid(self):
        row = self.table.currentRow()
        if row < 0:
            return None
        item = self.table.item(row, 0)
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def pause_selected(self):
        self._run_selected("aria2.pause")

    def resume_selected(self):
        self._run_selected("aria2.unpause")

    def _run_selected(self, method):
        gid = self._selected_gid()
        if not gid:
            return
        try:
            self.client.call(method, [gid])
            self.refresh_downloads()
        except Aria2Error as exc:
            QMessageBox.warning(self, "Operasi gagal", str(exc))

    def remove_selected(self):
        gid = self._selected_gid()
        if not gid:
            return
        try:
            status = self.client.call("aria2.tellStatus", [gid, ["status"]])
            if status.get("status") in ("active", "waiting", "paused"):
                self.client.call("aria2.remove", [gid])
            else:
                self.client.call("aria2.removeDownloadResult", [gid])
            self.refresh_downloads()
        except Aria2Error as exc:
            QMessageBox.warning(self, "Gagal menghapus", str(exc))

    def refresh_downloads(self):
        try:
            active = self.client.call("aria2.tellActive", [[
                "gid", "status", "totalLength", "completedLength",
                "downloadSpeed", "files", "errorMessage"
            ]])
            waiting = self.client.call("aria2.tellWaiting", [0, 100, [
                "gid", "status", "totalLength", "completedLength",
                "downloadSpeed", "files", "errorMessage"
            ]])
            stopped = self.client.call("aria2.tellStopped", [0, 100, [
                "gid", "status", "totalLength", "completedLength",
                "downloadSpeed", "files", "errorMessage"
            ]])
            tasks = active + waiting + stopped
            total_speed = sum(int(x.get("downloadSpeed", 0)) for x in active)
            self.speed_label.setText(f"↓ {human_bytes(total_speed)}/s")
            filter_index = self.filter_box.currentIndex()
            if filter_index == 1:
                tasks = [x for x in tasks if x["status"] == "active"]
            elif filter_index == 2:
                tasks = [x for x in tasks if x["status"] == "complete"]
            elif filter_index == 3:
                tasks = [x for x in tasks if x["status"] in ("waiting", "paused")]
            self.table.setRowCount(len(tasks))
            for row, task in enumerate(tasks):
                files = task.get("files") or []
                name = Path(files[0].get("path", "Unknown file")).name if files else "Unknown file"
                total = int(task.get("totalLength", 0))
                done = int(task.get("completedLength", 0))
                percent = int(done * 100 / total) if total else 0
                status = task.get("status", "unknown")
                if status == "error":
                    status = "Gagal"
                elif status == "complete":
                    status = "Selesai"
                elif status == "active":
                    status = "Mengunduh"
                elif status == "waiting":
                    status = "Menunggu"
                elif status == "paused":
                    status = "Dijeda"
                name_item = QTableWidgetItem(name)
                name_item.setData(Qt.ItemDataRole.UserRole, task["gid"])
                self.table.setItem(row, 0, name_item)
                self.table.setItem(row, 1, QTableWidgetItem(status))
                bar = QProgressBar()
                bar.setRange(0, 100)
                bar.setValue(percent)
                bar.setFormat(f"{percent}%")
                self.table.setCellWidget(row, 2, bar)
                self.table.setItem(row, 3, QTableWidgetItem(f"{human_bytes(done)} / {human_bytes(total)}"))
                speed = int(task.get("downloadSpeed", 0))
                self.table.setItem(row, 4, QTableWidgetItem(f"{human_bytes(speed)}/s" if speed else "—"))
            self.status_label.setText(f"{len(tasks)} item ditampilkan")
        except Aria2Error as exc:
            self.status_label.setText(f"Menunggu aria2: {exc}")

    def closeEvent(self, event):
        self.timer.stop()
        self.daemon.stop()
        event.accept()


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Velcrypt Download Manager")
    download_dir = Path.home() / "Downloads"
    daemon = Aria2Daemon(download_dir)
    try:
        daemon.start()
    except Aria2Error as exc:
        QMessageBox.critical(None, "VDM tidak dapat dimulai", str(exc))
        return
    window = MainWindow(Aria2Client(), daemon)
    window.show()
    sys.exit(app.exec())
