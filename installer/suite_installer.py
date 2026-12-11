"""
Instalador y Gestor Modular GUI para Suite IA Local (Windows).
Permite instalar la suite completa o herramientas individuales sin permisos de Administrador.
"""

import argparse
import os
import sys
import threading
from typing import Dict, List

if "--version" in sys.argv:
    print("SuiteIALocal-Installer v2.0.0")
    sys.exit(0)

INSTALLER_DIR = os.path.dirname(os.path.abspath(__file__))
if INSTALLER_DIR not in sys.path:
    sys.path.insert(0, INSTALLER_DIR)

from PyQt6.QtCore import QObject, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QIcon, QPainter, QPixmap
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from installer_core import APP_VERSION, SUITE_CATALOG, SuiteInstallerEngine


def _build_installer_icon() -> QPixmap:
    pm = QPixmap(32, 32)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setBrush(QColor("#121214"))
    p.setPen(QColor("#38bdf8"))
    p.drawRoundedRect(2, 2, 28, 28, 8, 8)
    p.setPen(QColor("#38bdf8"))
    p.setFont(QFont("Segoe UI Emoji", 13, QFont.Weight.Bold))
    p.drawText(pm.rect(), Qt.AlignmentFlag.AlignCenter, "⚡")
    p.end()
    return pm


class _WorkerSignals(QObject):
    progress = pyqtSignal(int, str)
    log = pyqtSignal(str)
    finished = pyqtSignal(bool, str)


class SuiteInstallerWindow(QMainWindow):
    def __init__(self, local_dist_dir: str = "", uninstall_mode: bool = False):
        super().__init__()
        self.engine = SuiteInstallerEngine(local_dist_dir=local_dist_dir or None)
        self.signals = _WorkerSignals()
        self._busy = False
        self._checkboxes: Dict[str, QCheckBox] = {}
        self._status_badges: Dict[str, QLabel] = {}
        self._launch_buttons: Dict[str, QPushButton] = {}

        self.setWindowTitle(f"Suite IA Local v{APP_VERSION} — Instalador Modular (Windows)")
        self.setWindowIcon(QIcon(_build_installer_icon()))
        self.resize(740, 620)
        self.setMinimumSize(640, 520)

        self.signals.progress.connect(self._on_progress)
        self.signals.log.connect(self._append_log)
        self.signals.finished.connect(self._on_worker_finished)

        self._init_ui(uninstall_mode=uninstall_mode)
        self.refresh_statuses()

    def _init_ui(self, uninstall_mode: bool = False):
        self.setStyleSheet("""
            QMainWindow, QWidget {
                background-color: #09090b;
                color: #f4f4f5;
                font-family: 'Segoe UI', system-ui, sans-serif;
            }
            QFrame#box {
                background-color: #121214;
                border: 1px solid #27272a;
                border-radius: 10px;
            }
            QPushButton {
                background-color: #18181b;
                color: #e4e4e7;
                border: 1px solid #3f3f46;
                border-radius: 6px;
                padding: 6px 12px;
                font-size: 12px;
                font-weight: 600;
            }
            QPushButton:hover { background-color: #27272a; border-color: #52525b; }
            QPushButton:disabled { color: #71717a; border-color: #27272a; }
            QPushButton#btn_install {
                background-color: #0284c7;
                color: #ffffff;
                border: none;
                padding: 8px 16px;
            }
            QPushButton#btn_install:hover { background-color: #0369a1; }
            QPushButton#btn_uninstall {
                background-color: #3f1d1d;
                color: #fca5a5;
                border: 1px solid #991b1b;
            }
            QPlainTextEdit {
                background-color: #09090b;
                color: #cbd5e1;
                border: 1px solid #27272a;
                border-radius: 6px;
                font-family: Consolas, monospace;
                font-size: 11px;
                padding: 6px;
            }
            QProgressBar {
                background-color: #18181b;
                border: 1px solid #27272a;
                border-radius: 5px;
                text-align: center;
                height: 18px;
                color: #f4f4f5;
                font-size: 11px;
            }
            QProgressBar::chunk { background-color: #38bdf8; border-radius: 4px; }
        """)

        central = QWidget(self)
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        # Cabecera
        hdr_frame = QFrame(central)
        hdr_frame.setObjectName("box")
        hdr_layout = QVBoxLayout(hdr_frame)
        hdr_layout.setContentsMargins(14, 12, 14, 12)
        hdr_layout.setSpacing(4)

        title = QLabel("⚡ Suite IA Local — Instalador y Gestor Modular", hdr_frame)
        title.setStyleSheet("color: #38bdf8; font-size: 16px; font-weight: 800;")
        hdr_layout.addWidget(title)

        self.lbl_root = QLabel(
            f"Ruta sin permisos de Administrador: {self.engine.install_root}",
            hdr_frame,
        )
        self.lbl_root.setStyleSheet("color: #a1a1aa; font-size: 11px;")
        hdr_layout.addWidget(self.lbl_root)

        self.lbl_source = QLabel(self._source_text(), hdr_frame)
        self.lbl_source.setStyleSheet("color: #34d399; font-size: 11px;")
        hdr_layout.addWidget(self.lbl_source)
        layout.addWidget(hdr_frame)

        # Controles rápidos de selección
        sel_row = QHBoxLayout()
        btn_all = QPushButton("Suite Completa (5 apps)", central)
        btn_all.clicked.connect(lambda: self._select_preset("all"))
        sel_row.addWidget(btn_all)

        btn_min = QPushButton("Solo Esenciales", central)
        btn_min.clicked.connect(lambda: self._select_preset("essential"))
        sel_row.addWidget(btn_min)

        btn_none = QPushButton("Ninguna", central)
        btn_none.clicked.connect(lambda: self._select_preset("none"))
        sel_row.addWidget(btn_none)

        sel_row.addStretch()

        self.chk_desktop = QCheckBox("Accesos en Escritorio", central)
        sel_row.addWidget(self.chk_desktop)

        self.btn_local_dir = QPushButton("Origen local (.zip)...", central)
        self.btn_local_dir.clicked.connect(self._pick_local_dist)
        sel_row.addWidget(self.btn_local_dir)
        layout.addLayout(sel_row)

        # Lista modular de aplicaciones
        scroll = QScrollArea(central)
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")
        list_host = QWidget()
        list_layout = QVBoxLayout(list_host)
        list_layout.setContentsMargins(0, 0, 0, 0)
        list_layout.setSpacing(8)

        for spec in SUITE_CATALOG:
            card = QFrame(list_host)
            card.setObjectName("box")
            row = QHBoxLayout(card)
            row.setContentsMargins(12, 9, 12, 9)
            row.setSpacing(10)

            chk = QCheckBox(card)
            chk.setChecked(bool(spec.get("default_selected", True)))
            self._checkboxes[spec["id"]] = chk
            row.addWidget(chk)

            info_col = QVBoxLayout()
            info_col.setSpacing(2)
            lbl_name = QLabel(spec["name"], card)
            lbl_name.setStyleSheet("font-size: 13px; font-weight: 700; color: #f4f4f5;")
            info_col.addWidget(lbl_name)

            lbl_desc = QLabel(spec["description"], card)
            lbl_desc.setStyleSheet("font-size: 11px; color: #a1a1aa;")
            lbl_desc.setWordWrap(True)
            info_col.addWidget(lbl_desc)
            row.addLayout(info_col, 1)

            badge = QLabel("Comprobando...", card)
            badge.setFixedWidth(120)
            badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self._status_badges[spec["id"]] = badge
            row.addWidget(badge)

            btn_run = QPushButton("Abrir", card)
            btn_run.clicked.connect(lambda _c, aid=spec["id"]: self.engine.launch_app(aid))
            self._launch_buttons[spec["id"]] = btn_run
            row.addWidget(btn_run)

            list_layout.addWidget(card)

        list_layout.addStretch()
        scroll.setWidget(list_host)
        layout.addWidget(scroll, 1)

        # Progreso y log
        self.progress_bar = QProgressBar(central)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        layout.addWidget(self.progress_bar)

        self.log_box = QPlainTextEdit(central)
        self.log_box.setReadOnly(True)
        self.log_box.setMaximumHeight(110)
        layout.addWidget(self.log_box)

        # Botonera principal
        footer = QHBoxLayout()
        self.btn_install = QPushButton("⬇ Instalar / Actualizar Seleccionadas", central)
        self.btn_install.setObjectName("btn_install")
        self.btn_install.clicked.connect(self.start_install)
        footer.addWidget(self.btn_install)

        self.btn_uninstall = QPushButton("🗑 Desinstalar Seleccionadas", central)
        self.btn_uninstall.setObjectName("btn_uninstall")
        self.btn_uninstall.clicked.connect(self.start_uninstall)
        footer.addWidget(self.btn_uninstall)

        footer.addStretch()

        self.btn_open_dir = QPushButton("📂 Carpeta", central)
        self.btn_open_dir.clicked.connect(self._open_install_root)
        footer.addWidget(self.btn_open_dir)

        self.btn_close = QPushButton("Cerrar", central)
        self.btn_close.clicked.connect(self.close)
        footer.addWidget(self.btn_close)
        layout.addLayout(footer)

        if uninstall_mode:
            self._append_log("Modo desinstalación: selecciona los módulos a eliminar y pulsa Desinstalar.")

    def _source_text(self) -> str:
        if self.engine.local_dist_dir:
            return f"Origen: Paquetes locales ({self.engine.local_dist_dir})"
        return "Origen: GitHub Releases oficiales (github.com/deybar)"

    def _pick_local_dist(self):
        chosen = QFileDialog.getExistingDirectory(self, "Seleccionar carpeta con paquetes -win64-portable.zip")
        if chosen:
            self.engine.local_dist_dir = os.path.abspath(chosen)
            self.lbl_source.setText(self._source_text())
            self._append_log(f"Origen local configurado: {self.engine.local_dist_dir}")

    def _select_preset(self, preset: str):
        essential = {"widget_lanzador", "asistente_reunion"}
        for aid, chk in self._checkboxes.items():
            if preset == "all":
                chk.setChecked(True)
            elif preset == "essential":
                chk.setChecked(aid in essential)
            else:
                chk.setChecked(False)

    def refresh_statuses(self):
        for st in self.engine.get_all_statuses():
            aid = st["id"]
            badge = self._status_badges[aid]
            btn = self._launch_buttons[aid]
            if st["installed"]:
                ver = st["version"] or "Instalada"
                badge.setText(f"● {ver}")
                badge.setStyleSheet(
                    "background-color: rgba(16,185,129,0.2); color: #34d399; "
                    "border: 1px solid #10b981; border-radius: 5px; padding: 3px; font-size: 11px; font-weight: 700;"
                )
                btn.setEnabled(True)
            else:
                badge.setText("No instalada")
                badge.setStyleSheet(
                    "background-color: #18181b; color: #71717a; "
                    "border: 1px solid #27272a; border-radius: 5px; padding: 3px; font-size: 11px;"
                )
                btn.setEnabled(False)

    def _set_busy(self, busy: bool):
        self._busy = busy
        self.btn_install.setEnabled(not busy)
        self.btn_uninstall.setEnabled(not busy)
        self.btn_local_dir.setEnabled(not busy)

    def _selected_ids(self) -> List[str]:
        return [aid for aid, chk in self._checkboxes.items() if chk.isChecked()]

    def _on_progress(self, pct: int, msg: str):
        self.progress_bar.setValue(max(0, min(100, pct)))
        if msg:
            self._append_log(msg)

    def _append_log(self, msg: str):
        self.log_box.appendPlainText(msg)

    def _on_worker_finished(self, ok: bool, summary: str):
        self._set_busy(False)
        self.progress_bar.setValue(100 if ok else 0)
        self._append_log(summary)
        self.refresh_statuses()

    def start_install(self):
        if self._busy:
            return
        targets = self._selected_ids()
        if not targets:
            self._append_log("Selecciona al menos una aplicación para instalar.")
            return
        desktop = self.chk_desktop.isChecked()
        self._set_busy(True)
        self.progress_bar.setValue(0)

        def _worker():
            installed_count = 0
            try:
                total = len(targets)
                for idx, aid in enumerate(targets, start=1):
                    self.signals.log.emit(f"[{idx}/{total}] Procesando {aid}...")
                    self.engine.install_app(
                        aid,
                        create_desktop_shortcuts=desktop,
                        progress_cb=lambda pct, msg, i=idx, t=total: self.signals.progress.emit(
                            int(((i - 1) * 100 + pct) / t), msg
                        ),
                    )
                    installed_count += 1
                self.signals.finished.emit(True, f"[OK] Instalación completada ({installed_count} componente(s)).")
            except Exception as exc:
                self.signals.finished.emit(False, f"[ERROR] {exc}")

        threading.Thread(target=_worker, daemon=True).start()

    def start_uninstall(self):
        if self._busy:
            return
        targets = self._selected_ids()
        if not targets:
            self._append_log("Selecciona al menos una aplicación para desinstalar.")
            return
        self._set_busy(True)

        def _worker():
            try:
                for aid in targets:
                    self.engine.uninstall_app(aid)
                    self.signals.log.emit(f"Desinstalado: {aid}")
                self.signals.finished.emit(True, "[OK] Desinstalación completada.")
            except Exception as exc:
                self.signals.finished.emit(False, f"[ERROR] {exc}")

        threading.Thread(target=_worker, daemon=True).start()

    def _open_install_root(self):
        os.makedirs(self.engine.install_root, exist_ok=True)
        if os.name == "nt":
            os.startfile(self.engine.install_root)


def main():
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--local-dist", default="")
    parser.add_argument("--uninstall", action="store_true")
    args, _ = parser.parse_known_args()

    app = QApplication(sys.argv)
    win = SuiteInstallerWindow(local_dist_dir=args.local_dist, uninstall_mode=args.uninstall)
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
