"""
Instalador y Gestor Modular GUI para Suite IA Local (Windows — Modo Claro Profesional).
Permite instalar la Suite completa o componentes individuales sin permisos de Administrador,
con verificación SHA-256 e inicialización opcional de modelos de IA offline.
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

from PyQt6.QtCore import QObject, QPointF, QRectF, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QCheckBox,
    QFileDialog,
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QStyle,
    QStyleOptionButton,
    QVBoxLayout,
    QWidget,
)

from installer_assets import make_brand_icon, make_ui_icon, render_brand_logo_pixmap
from installer_core import APP_VERSION, SUITE_CATALOG, SuiteInstallerEngine


class VectorCheckBox(QCheckBox):
    """Checkbox nítido en trazos vectoriales para evitar inconsistencias HiDPI en QSS."""

    def __init__(self, text: str = "", parent=None):
        super().__init__(text, parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._hovered = False
        font = QFont("Segoe UI", 10)
        self.setFont(font)

    def sizeHint(self) -> QSize:
        fm = self.fontMetrics()
        if not self.text():
            return QSize(20, 20)
        return QSize(28 + fm.horizontalAdvance(self.text()) + 6, max(24, fm.height() + 6))

    def enterEvent(self, event):
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hovered = False
        self.update()
        super().leaveEvent(event)

    def hitButton(self, pos) -> bool:
        return self.rect().contains(pos)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        box_sz = 18.0
        y = (self.height() - box_sz) / 2.0
        box_rect = QRectF(1.0, y, box_sz, box_sz)

        checked = self.isChecked()
        enabled = self.isEnabled()

        if checked:
            fill = QColor("#2563EB" if enabled else "#93C5FD")
            border = QColor("#2563EB" if enabled else "#93C5FD")
        else:
            fill = QColor("#FFFFFF" if enabled else "#F1F5F9")
            border = QColor("#64748B" if (self._hovered and enabled) else "#CBD5E1")

        painter.setBrush(fill)
        painter.setPen(QPen(border, 1.5))
        painter.drawRoundedRect(box_rect, 5.0, 5.0)

        if checked:
            chk_pen = QPen(QColor("#FFFFFF"), 2.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
            painter.setPen(chk_pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            path = QPainterPath()
            path.moveTo(5.2, y + 9.4)
            path.lineTo(8.3, y + 12.6)
            path.lineTo(14.5, y + 6.0)
            painter.drawPath(path)

        txt = self.text()
        if txt:
            painter.setPen(QColor("#0F172A" if enabled else "#94A3B8"))
            painter.setFont(self.font())
            text_rect = QRectF(26.0, 0.0, max(0.0, self.width() - 28.0), float(self.height()))
            painter.drawText(text_rect, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, txt)

        painter.end()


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
        self._cards: Dict[str, QFrame] = {}
        self._status_badges: Dict[str, QLabel] = {}
        self._launch_buttons: Dict[str, QPushButton] = {}
        self._installed_map: Dict[str, bool] = {}

        self.setWindowTitle(f"Suite IA Local — Instalador Oficial v{APP_VERSION}")
        self.setWindowIcon(make_brand_icon())
        self.resize(800, 735)
        self.setMinimumSize(700, 620)

        self.signals.progress.connect(self._on_progress)
        self.signals.log.connect(self._append_log)
        self.signals.finished.connect(self._on_worker_finished)

        self._init_ui(uninstall_mode=uninstall_mode)
        self.refresh_statuses()

    def _init_ui(self, uninstall_mode: bool = False):
        self.setStyleSheet("""
            QMainWindow, QWidget#central_host {
                background-color: #F8FAFC;
            }
            QWidget {
                color: #0F172A;
                font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
            }
            QScrollBar:vertical {
                background: transparent;
                width: 7px;
                margin: 2px;
            }
            QScrollBar::handle:vertical {
                background: #CBD5E1;
                border-radius: 3px;
                min-height: 24px;
            }
            QScrollBar::handle:vertical:hover {
                background: #94A3B8;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
            QFrame#header_bar {
                background-color: #FFFFFF;
                border-bottom: 1px solid #E2E8F0;
            }
            QFrame#footer_bar {
                background-color: #FFFFFF;
                border-top: 1px solid #E2E8F0;
            }
            QFrame#panel_card {
                background-color: #FFFFFF;
                border: 1px solid #E2E8F0;
                border-radius: 10px;
            }
            QFrame#trust_pill {
                background-color: #ECFDF5;
                border: 1px solid #A7F3D0;
                border-radius: 13px;
            }
            QFrame#segmented_group {
                background-color: #E2E8F0;
                border: 1px solid #CBD5E1;
                border-radius: 8px;
            }
            QPushButton {
                background-color: #FFFFFF;
                color: #334155;
                border: 1px solid #CBD5E1;
                border-radius: 7px;
                padding: 6px 12px;
                font-size: 12px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #F1F5F9;
                border-color: #94A3B8;
            }
            QPushButton:disabled {
                background-color: #F8FAFC;
                color: #94A3B8;
                border-color: #E2E8F0;
            }
            QPushButton#seg_btn {
                background-color: transparent;
                color: #475569;
                border: none;
                border-radius: 6px;
                padding: 5px 12px;
                font-size: 12px;
                font-weight: 600;
            }
            QPushButton#seg_btn:checked {
                background-color: #FFFFFF;
                color: #0F172A;
                border: 1px solid #CBD5E1;
            }
            QPushButton#seg_btn:hover:!checked {
                color: #0F172A;
            }
            QPushButton#btn_primary {
                background-color: #2563EB;
                color: #FFFFFF;
                border: none;
                border-radius: 7px;
                padding: 8px 18px;
                font-size: 12px;
                font-weight: 600;
            }
            QPushButton#btn_primary:hover {
                background-color: #1D4ED8;
            }
            QPushButton#btn_primary:pressed {
                background-color: #1E40AF;
            }
            QPushButton#btn_primary:disabled {
                background-color: #93C5FD;
                color: #FFFFFF;
            }
            QPushButton#btn_danger_ghost {
                background-color: #FFFFFF;
                color: #DC2626;
                border: 1px solid #FECACA;
                border-radius: 7px;
                padding: 7px 12px;
                font-size: 12px;
                font-weight: 600;
            }
            QPushButton#btn_danger_ghost:hover {
                background-color: #FEF2F2;
                border-color: #FCA5A5;
            }
            QPushButton#btn_danger_ghost:disabled {
                color: #CBD5E1;
                border-color: #E2E8F0;
                background-color: #F8FAFC;
            }
            QPushButton#btn_link {
                background-color: transparent;
                color: #2563EB;
                border: none;
                padding: 2px 4px;
                font-size: 11px;
                font-weight: 600;
            }
            QPushButton#btn_link:hover {
                color: #1D4ED8;
                text-decoration: underline;
            }
            QProgressBar {
                background-color: #E2E8F0;
                border: none;
                border-radius: 4px;
                height: 8px;
                text-align: center;
                color: transparent;
            }
            QProgressBar::chunk {
                background-color: #2563EB;
                border-radius: 4px;
            }
            QPlainTextEdit {
                background-color: #F8FAFC;
                color: #334155;
                border: 1px solid #E2E8F0;
                border-radius: 6px;
                font-family: Consolas, monospace;
                font-size: 11px;
                padding: 6px;
            }
        """)

        central = QWidget(self)
        central.setObjectName("central_host")
        self.setCentralWidget(central)
        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # ------------------------------------------------------------------
        # 1. HEADER BLANCO CON LOGO VECTORIAL + INSIGNIA DE CONFIANZA
        # ------------------------------------------------------------------
        header = QFrame(central)
        header.setObjectName("header_bar")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(24, 16, 24, 16)
        header_layout.setSpacing(14)

        logo_lbl = QLabel(header)
        logo_lbl.setFixedSize(44, 44)
        logo_lbl.setPixmap(render_brand_logo_pixmap(44))
        logo_lbl.setStyleSheet("background: transparent;")
        header_layout.addWidget(logo_lbl)

        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        lbl_brand = QLabel("Suite IA Local", header)
        lbl_brand.setStyleSheet("font-size: 18px; font-weight: 700; color: #0F172A; background: transparent;")
        title_col.addWidget(lbl_brand)

        lbl_sub = QLabel(f"Asistente de instalación oficial · Versión {APP_VERSION}", header)
        lbl_sub.setStyleSheet("font-size: 12px; color: #64748B; background: transparent;")
        title_col.addWidget(lbl_sub)
        header_layout.addLayout(title_col)

        header_layout.addStretch()

        trust_pill = QFrame(header)
        trust_pill.setObjectName("trust_pill")
        trust_layout = QHBoxLayout(trust_pill)
        trust_layout.setContentsMargins(10, 5, 12, 5)
        trust_layout.setSpacing(6)

        trust_ico = QLabel(trust_pill)
        trust_ico.setPixmap(make_ui_icon("shield_check", "#047857", 15, stroke_width=1.9).pixmap(15, 15))
        trust_ico.setStyleSheet("background: transparent;")
        trust_layout.addWidget(trust_ico)

        trust_txt = QLabel("100% Local · Verificado SHA-256", trust_pill)
        trust_txt.setStyleSheet("color: #047857; font-size: 11px; font-weight: 700; background: transparent;")
        trust_layout.addWidget(trust_txt)
        header_layout.addWidget(trust_pill)

        root_layout.addWidget(header)

        # ------------------------------------------------------------------
        # 2. CUERPO CENTRAL (#F8FAFC)
        # ------------------------------------------------------------------
        body = QWidget(central)
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(24, 16, 24, 14)
        body_layout.setSpacing(12)

        # Barra de perfiles rápidos + contador
        top_controls = QHBoxLayout()
        top_controls.setSpacing(10)

        seg_frame = QFrame(body)
        seg_frame.setObjectName("segmented_group")
        seg_layout = QHBoxLayout(seg_frame)
        seg_layout.setContentsMargins(3, 3, 3, 3)
        seg_layout.setSpacing(2)

        self.preset_group = QButtonGroup(self)
        self.preset_group.setExclusive(True)

        self.btn_preset_all = QPushButton("Suite completa", seg_frame)
        self.btn_preset_all.setObjectName("seg_btn")
        self.btn_preset_all.setCheckable(True)
        self.btn_preset_all.setChecked(True)
        self.btn_preset_all.clicked.connect(lambda: self._select_preset("all"))
        self.preset_group.addButton(self.btn_preset_all)
        seg_layout.addWidget(self.btn_preset_all)

        self.btn_preset_essential = QPushButton("Esenciales", seg_frame)
        self.btn_preset_essential.setObjectName("seg_btn")
        self.btn_preset_essential.setCheckable(True)
        self.btn_preset_essential.clicked.connect(lambda: self._select_preset("essential"))
        self.preset_group.addButton(self.btn_preset_essential)
        seg_layout.addWidget(self.btn_preset_essential)

        self.btn_preset_custom = QPushButton("Personalizada", seg_frame)
        self.btn_preset_custom.setObjectName("seg_btn")
        self.btn_preset_custom.setCheckable(True)
        self.btn_preset_custom.clicked.connect(lambda: self._select_preset("none"))
        self.preset_group.addButton(self.btn_preset_custom)
        seg_layout.addWidget(self.btn_preset_custom)

        top_controls.addWidget(seg_frame)
        top_controls.addStretch()

        self.lbl_selection_count = QLabel("", body)
        self.lbl_selection_count.setStyleSheet("color: #64748B; font-size: 12px; font-weight: 600;")
        top_controls.addWidget(self.lbl_selection_count)
        body_layout.addLayout(top_controls)

        # Lista de tarjetas de aplicaciones
        scroll = QScrollArea(body)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")

        list_host = QWidget()
        list_host.setStyleSheet("background: transparent;")
        list_layout = QVBoxLayout(list_host)
        list_layout.setContentsMargins(2, 2, 4, 2)
        list_layout.setSpacing(8)

        for spec in SUITE_CATALOG:
            card = QFrame(list_host)
            card.setObjectName("app_card")
            shadow = QGraphicsDropShadowEffect(card)
            shadow.setBlurRadius(12)
            shadow.setColor(QColor(15, 23, 42, 16))
            shadow.setOffset(0, 2)
            card.setGraphicsEffect(shadow)

            row = QHBoxLayout(card)
            row.setContentsMargins(14, 9, 14, 9)
            row.setSpacing(12)

            chk = VectorCheckBox("", card)
            chk.setChecked(bool(spec.get("default_selected", True)))
            chk.toggled.connect(self._on_selection_changed)
            self._checkboxes[spec["id"]] = chk
            row.addWidget(chk)

            # Badge de icono vectorial (sin emojis)
            icon_box = QLabel(card)
            icon_box.setFixedSize(38, 38)
            icon_box.setAlignment(Qt.AlignmentFlag.AlignCenter)
            accent_bg = spec.get("accent_bg", "#EFF6FF")
            accent_fg = spec.get("accent_fg", "#1D4ED8")
            icon_box.setStyleSheet(
                f"background-color: {accent_bg}; border-radius: 9px; border: 1px solid rgba(15,23,42,0.06);"
            )
            icon_key = spec.get("icon_key", "launcher")
            icon_box.setPixmap(make_ui_icon(icon_key, accent_fg, 19, stroke_width=1.8).pixmap(19, 19))
            row.addWidget(icon_box)

            info_col = QVBoxLayout()
            info_col.setSpacing(2)
            lbl_name = QLabel(spec["name"], card)
            lbl_name.setStyleSheet("font-size: 13px; font-weight: 700; color: #0F172A; background: transparent;")
            info_col.addWidget(lbl_name)

            lbl_desc = QLabel(spec["description"], card)
            lbl_desc.setStyleSheet("font-size: 11.5px; color: #475569; background: transparent;")
            lbl_desc.setWordWrap(True)
            info_col.addWidget(lbl_desc)
            row.addLayout(info_col, 1)

            badge = QLabel("Disponible", card)
            badge.setFixedWidth(112)
            badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self._status_badges[spec["id"]] = badge
            row.addWidget(badge)

            btn_run = QPushButton("Abrir", card)
            btn_run.setIcon(make_ui_icon("external", "#334155", 13))
            btn_run.setIconSize(QSize(13, 13))
            btn_run.clicked.connect(lambda _c, aid=spec["id"]: self.engine.launch_app(aid))
            self._launch_buttons[spec["id"]] = btn_run
            row.addWidget(btn_run)

            self._cards[spec["id"]] = card
            list_layout.addWidget(card)

        list_layout.addStretch()
        scroll.setWidget(list_host)
        body_layout.addWidget(scroll, 1)

        # Panel de opciones de instalación y drawer técnico colapsable
        opts_card = QFrame(body)
        opts_card.setObjectName("panel_card")
        opts_layout = QVBoxLayout(opts_card)
        opts_layout.setContentsMargins(14, 11, 14, 11)
        opts_layout.setSpacing(8)

        chk_row = QHBoxLayout()
        chk_row.setSpacing(18)

        self.chk_prepare_models = VectorCheckBox(
            "Pre-descargar modelos de IA requeridos (listo 100% offline)",
            opts_card,
        )
        self.chk_prepare_models.setChecked(True)
        chk_row.addWidget(self.chk_prepare_models)

        chk_row.addStretch()

        self.chk_desktop = VectorCheckBox("Crear accesos en el Escritorio", opts_card)
        self.chk_desktop.setChecked(False)
        chk_row.addWidget(self.chk_desktop)
        opts_layout.addLayout(chk_row)

        meta_row = QHBoxLayout()
        meta_row.setSpacing(8)
        self.lbl_root = QLabel(
            f"Destino: {self.engine.install_root} (sin permisos de Administrador)",
            opts_card,
        )
        self.lbl_root.setStyleSheet("color: #64748B; font-size: 11px; background: transparent;")
        meta_row.addWidget(self.lbl_root, 1)

        self.btn_advanced = QPushButton("Opciones avanzadas", opts_card)
        self.btn_advanced.setObjectName("btn_link")
        self.btn_advanced.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_advanced.setIcon(make_ui_icon("chevron_right", "#2563EB", 13))
        self.btn_advanced.setIconSize(QSize(13, 13))
        self.btn_advanced.clicked.connect(self._toggle_advanced_panel)
        meta_row.addWidget(self.btn_advanced)
        opts_layout.addLayout(meta_row)

        # Drawer avanzado (oculto por defecto para mantener limpia la interfaz)
        self.advanced_panel = QWidget(opts_card)
        adv_layout = QVBoxLayout(self.advanced_panel)
        adv_layout.setContentsMargins(0, 6, 0, 0)
        adv_layout.setSpacing(6)

        src_row = QHBoxLayout()
        self.lbl_source = QLabel(self._source_text(), self.advanced_panel)
        self.lbl_source.setStyleSheet("color: #334155; font-size: 11px; background: transparent;")
        src_row.addWidget(self.lbl_source, 1)

        self.btn_local_dir = QPushButton("Elegir carpeta local (.zip)...", self.advanced_panel)
        self.btn_local_dir.clicked.connect(self._pick_local_dist)
        src_row.addWidget(self.btn_local_dir)
        adv_layout.addLayout(src_row)

        self.log_box = QPlainTextEdit(self.advanced_panel)
        self.log_box.setReadOnly(True)
        self.log_box.setMaximumHeight(90)
        adv_layout.addWidget(self.log_box)

        self.advanced_panel.hide()
        opts_layout.addWidget(self.advanced_panel)

        body_layout.addWidget(opts_card)

        # Estado de progreso
        status_col = QVBoxLayout()
        status_col.setSpacing(6)
        self.lbl_status = QLabel("Listo para instalar los componentes seleccionados.", body)
        self.lbl_status.setStyleSheet("color: #334155; font-size: 12px; font-weight: 500;")
        status_col.addWidget(self.lbl_status)

        self.progress_bar = QProgressBar(body)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setFixedHeight(8)
        status_col.addWidget(self.progress_bar)
        body_layout.addLayout(status_col)

        root_layout.addWidget(body, 1)

        # ------------------------------------------------------------------
        # 3. FOOTER BLANCO CON ACCIONES PRINCIPALES
        # ------------------------------------------------------------------
        footer = QFrame(central)
        footer.setObjectName("footer_bar")
        footer_layout = QHBoxLayout(footer)
        footer_layout.setContentsMargins(24, 12, 24, 12)
        footer_layout.setSpacing(10)

        self.btn_open_dir = QPushButton("Carpeta de instalación", footer)
        self.btn_open_dir.setIcon(make_ui_icon("folder", "#334155", 14))
        self.btn_open_dir.setIconSize(QSize(14, 14))
        self.btn_open_dir.clicked.connect(self._open_install_root)
        footer_layout.addWidget(self.btn_open_dir)

        self.btn_uninstall = QPushButton("Desinstalar", footer)
        self.btn_uninstall.setObjectName("btn_danger_ghost")
        self.btn_uninstall.setIcon(make_ui_icon("trash", "#DC2626", 14))
        self.btn_uninstall.setIconSize(QSize(14, 14))
        self.btn_uninstall.clicked.connect(self.start_uninstall)
        footer_layout.addWidget(self.btn_uninstall)

        footer_layout.addStretch()

        self.btn_close = QPushButton("Cerrar", footer)
        self.btn_close.clicked.connect(self.close)
        footer_layout.addWidget(self.btn_close)

        self.btn_install = QPushButton("Instalar Suite (5)", footer)
        self.btn_install.setObjectName("btn_primary")
        self.btn_install.setIcon(make_ui_icon("download", "#FFFFFF", 15))
        self.btn_install.setIconSize(QSize(15, 15))
        self.btn_install.clicked.connect(self.start_install)
        footer_layout.addWidget(self.btn_install)

        root_layout.addWidget(footer)

        self._update_selection_summary()
        if uninstall_mode:
            self.lbl_status.setText("Modo desinstalación: selecciona los módulos instalados que deseas quitar.")
            self._append_log("Modo desinstalación activado.")

    def _source_text(self) -> str:
        if self.engine.local_dist_dir:
            return f"Origen de paquetes: {self.engine.local_dist_dir}"
        return "Origen de paquetes: GitHub Releases oficiales (github.com/deybar)"

    def _toggle_advanced_panel(self):
        visible = not self.advanced_panel.isVisible()
        self.advanced_panel.setVisible(visible)
        ico_name = "chevron_down" if visible else "chevron_right"
        self.btn_advanced.setIcon(make_ui_icon(ico_name, "#2563EB", 13))

    def _pick_local_dist(self):
        chosen = QFileDialog.getExistingDirectory(self, "Seleccionar carpeta con paquetes -win64-portable.zip")
        if chosen:
            self.engine.local_dist_dir = os.path.abspath(chosen)
            self.lbl_source.setText(self._source_text())
            self._append_log(f"Origen local configurado: {self.engine.local_dist_dir}")

    def _select_preset(self, preset: str):
        essential = {"widget_lanzador", "asistente_reunion"}
        for aid, chk in self._checkboxes.items():
            chk.blockSignals(True)
            if preset == "all":
                chk.setChecked(True)
            elif preset == "essential":
                chk.setChecked(aid in essential)
            else:
                chk.setChecked(False)
            chk.blockSignals(False)

        if preset == "all":
            self.btn_preset_all.setChecked(True)
        elif preset == "essential":
            self.btn_preset_essential.setChecked(True)
        else:
            self.btn_preset_custom.setChecked(True)
        self._update_selection_summary()

    def _on_selection_changed(self):
        selected = set(self._selected_ids())
        all_ids = set(self._checkboxes.keys())
        if selected == all_ids:
            self.btn_preset_all.setChecked(True)
        elif selected == {"widget_lanzador", "asistente_reunion"}:
            self.btn_preset_essential.setChecked(True)
        else:
            self.btn_preset_custom.setChecked(True)
        self._update_selection_summary()

    def _update_selection_summary(self):
        selected = self._selected_ids()
        total = len(self._checkboxes)
        count = len(selected)
        self.lbl_selection_count.setText(f"{count} de {total} componentes seleccionados")

        for aid, card in self._cards.items():
            is_sel = aid in selected
            if is_sel:
                card.setStyleSheet(
                    "QFrame#app_card { background-color: #FFFFFF; border: 1.5px solid #93C5FD; border-radius: 10px; }"
                )
            else:
                card.setStyleSheet(
                    "QFrame#app_card { background-color: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 10px; }"
                )

        if not self._busy:
            self.btn_install.setEnabled(count > 0)
            if count == total:
                self.btn_install.setText(f"Instalar Suite ({count})")
            elif count > 0:
                self.btn_install.setText(f"Instalar seleccionados ({count})")
            else:
                self.btn_install.setText("Selecciona componentes")

            any_installed_selected = any(self._installed_map.get(aid, False) for aid in selected)
            self.btn_uninstall.setEnabled(any_installed_selected)

    def refresh_statuses(self):
        for st in self.engine.get_all_statuses():
            aid = st["id"]
            self._installed_map[aid] = bool(st["installed"])
            badge = self._status_badges[aid]
            btn = self._launch_buttons[aid]
            if st["installed"]:
                ver = st["version"] or APP_VERSION
                badge.setText(f"Instalado · {ver}")
                badge.setStyleSheet(
                    "background-color: #ECFDF5; color: #047857; "
                    "border: 1px solid #A7F3D0; border-radius: 11px; "
                    "padding: 3px 8px; font-size: 11px; font-weight: 700;"
                )
                btn.setEnabled(True)
            else:
                badge.setText("Disponible")
                badge.setStyleSheet(
                    "background-color: #F1F5F9; color: #475569; "
                    "border: 1px solid #E2E8F0; border-radius: 11px; "
                    "padding: 3px 8px; font-size: 11px; font-weight: 600;"
                )
                btn.setEnabled(False)
        self._update_selection_summary()

    def _set_busy(self, busy: bool):
        self._busy = busy
        self.btn_install.setEnabled(not busy)
        self.btn_uninstall.setEnabled(not busy)
        self.btn_local_dir.setEnabled(not busy)
        self.chk_prepare_models.setEnabled(not busy)
        self.chk_desktop.setEnabled(not busy)
        if not busy:
            self._update_selection_summary()

    def _selected_ids(self) -> List[str]:
        return [aid for aid, chk in self._checkboxes.items() if chk.isChecked()]

    def _on_progress(self, pct: int, msg: str):
        self.progress_bar.setValue(max(0, min(100, pct)))
        if msg:
            self.lbl_status.setText(msg)
            self._append_log(msg)

    def _append_log(self, msg: str):
        self.log_box.appendPlainText(msg)

    def _on_worker_finished(self, ok: bool, summary: str):
        self._set_busy(False)
        self.progress_bar.setValue(100 if ok else 0)
        self.lbl_status.setText(summary)
        self._append_log(summary)
        self.refresh_statuses()

    def start_install(self):
        if self._busy:
            return
        targets = self._selected_ids()
        if not targets:
            self.lbl_status.setText("Selecciona al menos una aplicación para instalar.")
            return
        desktop = self.chk_desktop.isChecked()
        prepare_models = self.chk_prepare_models.isChecked()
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
                        prepare_models=prepare_models,
                        progress_cb=lambda pct, msg, i=idx, t=total: self.signals.progress.emit(
                            int(((i - 1) * 100 + pct) / t), msg
                        ),
                    )
                    installed_count += 1
                self.signals.finished.emit(
                    True,
                    f"Instalación completada ({installed_count} componente(s) verificados).",
                )
            except Exception as exc:
                self.signals.finished.emit(False, f"Error durante la instalación: {exc}")

        threading.Thread(target=_worker, daemon=True).start()

    def start_uninstall(self):
        if self._busy:
            return
        targets = [aid for aid in self._selected_ids() if self._installed_map.get(aid, False)]
        if not targets:
            self.lbl_status.setText("Selecciona al menos un componente instalado para desinstalar.")
            return
        self._set_busy(True)

        def _worker():
            try:
                for aid in targets:
                    self.engine.uninstall_app(aid)
                    self.signals.log.emit(f"Desinstalado: {aid}")
                self.signals.finished.emit(True, "Desinstalación completada.")
            except Exception as exc:
                self.signals.finished.emit(False, f"Error al desinstalar: {exc}")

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
