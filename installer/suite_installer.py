"""
Instalador y Gestor Modular GUI para Suite IA Local (Windows — Slate Equilibrado).
Permite instalar la Suite completa o componentes individuales sin permisos de Administrador,
presentando dinámicamente los beneficios de cada aplicación mediante un banner animado
y tarjetas interactivas adaptadas al escritorio activo.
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

from PyQt6.QtCore import (
    QEasingCurve,
    QObject,
    QPropertyAnimation,
    QRectF,
    QSize,
    Qt,
    QTimer,
    pyqtSignal,
)
from PyQt6.QtGui import QColor, QCursor, QFont, QGuiApplication, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QCheckBox,
    QFileDialog,
    QFrame,
    QGraphicsOpacityEffect,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from installer_assets import make_brand_icon, make_ui_icon, render_brand_logo_pixmap
from installer_core import (
    APP_VERSION,
    SUITE_CATALOG,
    SuiteInstallerEngine,
    _CATALOG_BY_ID,
)

_CATALOG_ORDER: List[str] = [item["id"] for item in SUITE_CATALOG]


class VectorCheckBox(QCheckBox):
    """Checkbox nítido en trazos vectoriales para evitar inconsistencias HiDPI en QSS."""

    def __init__(self, text: str = "", parent=None):
        super().__init__(text, parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._hovered = False
        self.setFont(QFont("Segoe UI", 9))

    def sizeHint(self) -> QSize:
        fm = self.fontMetrics()
        if not self.text():
            return QSize(20, 20)
        return QSize(28 + fm.horizontalAdvance(self.text()) + 6, max(22, fm.height() + 4))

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

        box_sz = 17.0
        y = (self.height() - box_sz) / 2.0
        box_rect = QRectF(1.0, y, box_sz, box_sz)

        checked = self.isChecked()
        enabled = self.isEnabled()

        if checked:
            fill = QColor("#2563EB" if enabled else "#93C5FD")
            border = QColor("#2563EB" if enabled else "#93C5FD")
        else:
            fill = QColor("#FFFFFF" if enabled else "#E2E8F0")
            border = QColor("#475569" if (self._hovered and enabled) else "#94A3B8")

        painter.setBrush(fill)
        painter.setPen(QPen(border, 1.5))
        painter.drawRoundedRect(box_rect, 4.5, 4.5)

        if checked:
            chk_pen = QPen(
                QColor("#FFFFFF"),
                2.0,
                Qt.PenStyle.SolidLine,
                Qt.PenCapStyle.RoundCap,
                Qt.PenJoinStyle.RoundJoin,
            )
            painter.setPen(chk_pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            path = QPainterPath()
            path.moveTo(4.8, y + 8.8)
            path.lineTo(7.8, y + 11.9)
            path.lineTo(13.8, y + 5.6)
            painter.drawPath(path)

        txt = self.text()
        if txt:
            painter.setPen(QColor("#0F172A" if enabled else "#64748B"))
            painter.setFont(self.font())
            text_rect = QRectF(25.0, 0.0, max(0.0, self.width() - 27.0), float(self.height()))
            painter.drawText(
                text_rect,
                Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                txt,
            )

        painter.end()


class ShowcaseBannerWidget(QFrame):
    """Banner superior animado que destaca capacidades y bondades de cada aplicación."""

    app_navigated = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("showcase_banner")
        self.current_app_id: str = _CATALOG_ORDER[0]
        self._installing: bool = False
        self._dot_buttons: Dict[str, QPushButton] = {}
        self._highlight_icons: List[QLabel] = []
        self._highlight_labels: List[QLabel] = []

        outer = QVBoxLayout(self)
        outer.setContentsMargins(14, 10, 14, 10)
        outer.setSpacing(0)

        self._content_host = QWidget(self)
        self._content_host.setStyleSheet("background: transparent;")
        self._opacity_effect = QGraphicsOpacityEffect(self._content_host)
        self._opacity_effect.setOpacity(1.0)
        self._content_host.setGraphicsEffect(self._opacity_effect)

        self._fade_anim = QPropertyAnimation(self._opacity_effect, b"opacity", self)
        self._fade_anim.setDuration(220)
        self._fade_anim.setEasingCurve(QEasingCurve.Type.OutCubic)

        content_layout = QHBoxLayout(self._content_host)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(14)

        # Insignia lateral izquierda 52x52
        self.lbl_icon = QLabel(self._content_host)
        self.lbl_icon.setFixedSize(52, 52)
        self.lbl_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        content_layout.addWidget(self.lbl_icon, 0, Qt.AlignmentFlag.AlignTop)

        # Columna principal: encabezado del módulo + tagline + grid 2x2 de bondades
        right_col = QVBoxLayout()
        right_col.setContentsMargins(0, 0, 0, 0)
        right_col.setSpacing(6)

        top_row = QHBoxLayout()
        top_row.setSpacing(8)

        self.lbl_category = QLabel("", self._content_host)
        top_row.addWidget(self.lbl_category)

        self.lbl_title = QLabel("", self._content_host)
        self.lbl_title.setStyleSheet(
            "font-size: 15px; font-weight: 700; color: #F8FAFC; background: transparent;"
        )
        top_row.addWidget(self.lbl_title)

        self.lbl_mode = QLabel("Destacado", self._content_host)
        top_row.addWidget(self.lbl_mode)

        top_row.addStretch()

        # Controles de carrusel (‹ ••••• ›)
        nav_row = QHBoxLayout()
        nav_row.setSpacing(4)

        self.btn_prev = QPushButton("", self._content_host)
        self.btn_prev.setObjectName("banner_nav_btn")
        self.btn_prev.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_prev.setFixedSize(24, 24)
        self.btn_prev.setIcon(make_ui_icon("chevron_left", "#E2E8F0", 13, stroke_width=2.0))
        self.btn_prev.setIconSize(QSize(13, 13))
        self.btn_prev.setToolTip("Aplicación anterior")
        self.btn_prev.clicked.connect(lambda: self._step(-1))
        nav_row.addWidget(self.btn_prev)

        for aid in _CATALOG_ORDER:
            dot = QPushButton("", self._content_host)
            dot.setObjectName("banner_dot_btn")
            dot.setCursor(Qt.CursorShape.PointingHandCursor)
            dot.setFixedSize(16, 10)
            dot.setToolTip(_CATALOG_BY_ID[aid]["name"])
            dot.clicked.connect(lambda _c, target=aid: self._emit_nav(target))
            self._dot_buttons[aid] = dot
            nav_row.addWidget(dot)

        self.btn_next = QPushButton("", self._content_host)
        self.btn_next.setObjectName("banner_nav_btn")
        self.btn_next.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_next.setFixedSize(24, 24)
        self.btn_next.setIcon(make_ui_icon("chevron_right", "#E2E8F0", 13, stroke_width=2.0))
        self.btn_next.setIconSize(QSize(13, 13))
        self.btn_next.setToolTip("Siguiente aplicación")
        self.btn_next.clicked.connect(lambda: self._step(1))
        nav_row.addWidget(self.btn_next)

        top_row.addLayout(nav_row)
        right_col.addLayout(top_row)

        self.lbl_tagline = QLabel("", self._content_host)
        self.lbl_tagline.setStyleSheet(
            "font-size: 12px; color: #CBD5E1; background: transparent;"
        )
        self.lbl_tagline.setWordWrap(True)
        right_col.addWidget(self.lbl_tagline)

        highlights_grid = QGridLayout()
        highlights_grid.setContentsMargins(0, 2, 0, 0)
        highlights_grid.setHorizontalSpacing(14)
        highlights_grid.setVerticalSpacing(4)
        highlights_grid.setColumnStretch(0, 1)
        highlights_grid.setColumnStretch(1, 1)

        for idx in range(4):
            cell = QHBoxLayout()
            cell.setContentsMargins(0, 0, 0, 0)
            cell.setSpacing(6)

            ico = QLabel(self._content_host)
            ico.setFixedSize(14, 14)
            ico.setStyleSheet("background: transparent;")
            cell.addWidget(ico, 0, Qt.AlignmentFlag.AlignTop)

            txt = QLabel("", self._content_host)
            txt.setStyleSheet(
                "font-size: 11px; font-weight: 500; color: #F1F5F9; background: transparent;"
            )
            txt.setWordWrap(True)
            cell.addWidget(txt, 1)

            self._highlight_icons.append(ico)
            self._highlight_labels.append(txt)
            highlights_grid.addLayout(cell, idx // 2, idx % 2)

        right_col.addLayout(highlights_grid)
        content_layout.addLayout(right_col, 1)
        outer.addWidget(self._content_host)

        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.set_app(_CATALOG_ORDER[0], installing=False, animate=False)

    def _step(self, delta: int):
        idx = _CATALOG_ORDER.index(self.current_app_id)
        next_id = _CATALOG_ORDER[(idx + delta) % len(_CATALOG_ORDER)]
        self._emit_nav(next_id)

    def _emit_nav(self, app_id: str):
        self.set_app(app_id, installing=self._installing, animate=True)
        self.app_navigated.emit(app_id)

    def set_app(self, app_id: str, installing: bool = False, animate: bool = True):
        if app_id not in _CATALOG_BY_ID:
            return
        self.current_app_id = app_id
        self._installing = installing
        spec = _CATALOG_BY_ID[app_id]

        b_start = spec.get("banner_start", "#15243D")
        b_end = spec.get("banner_end", "#1E3A5F")
        b_accent = spec.get("banner_accent", "#60A5FA")

        self.setStyleSheet(f"""
            QFrame#showcase_banner {{
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:1,
                    stop:0 {b_start}, stop:1 {b_end}
                );
                border: 1.5px solid {b_accent};
                border-radius: 12px;
            }}
            QPushButton#banner_nav_btn {{
                background-color: rgba(255, 255, 255, 0.10);
                border: 1px solid rgba(255, 255, 255, 0.16);
                border-radius: 6px;
                padding: 0px;
            }}
            QPushButton#banner_nav_btn:hover {{
                background-color: rgba(255, 255, 255, 0.22);
                border-color: rgba(255, 255, 255, 0.35);
            }}
        """)

        self.lbl_icon.setStyleSheet(
            f"background-color: rgba(255, 255, 255, 0.10); "
            f"border: 1px solid {b_accent}; border-radius: 12px;"
        )
        self.lbl_icon.setPixmap(
            make_ui_icon(spec.get("icon_key", "launcher"), b_accent, 26, stroke_width=1.9).pixmap(26, 26)
        )

        self.lbl_category.setText(spec.get("category", "MÓDULO"))
        self.lbl_category.setStyleSheet(
            f"color: {b_accent}; background-color: rgba(15, 23, 42, 0.45); "
            f"border: 1px solid {b_accent}; border-radius: 9px; "
            f"padding: 2px 8px; font-size: 10px; font-weight: 700;"
        )

        self.lbl_title.setText(spec["name"])
        if installing:
            self.lbl_mode.setText("Instalando ahora...")
            self.lbl_mode.setStyleSheet(
                "color: #ECFDF5; background-color: #047857; "
                "border: 1px solid #34D399; border-radius: 9px; "
                "padding: 2px 8px; font-size: 10px; font-weight: 700;"
            )
        else:
            self.lbl_mode.setText("Destacado")
            self.lbl_mode.setStyleSheet(
                "color: #E2E8F0; background-color: rgba(255, 255, 255, 0.12); "
                "border: 1px solid rgba(255, 255, 255, 0.18); border-radius: 9px; "
                "padding: 2px 8px; font-size: 10px; font-weight: 600;"
            )

        self.lbl_tagline.setText(spec.get("tagline", spec["description"]))

        highlights = list(spec.get("highlights") or [])
        check_pm = make_ui_icon("check", b_accent, 13, stroke_width=2.1).pixmap(13, 13)
        for i in range(4):
            if i < len(highlights):
                self._highlight_icons[i].setPixmap(check_pm)
                self._highlight_icons[i].setVisible(True)
                self._highlight_labels[i].setText(highlights[i])
                self._highlight_labels[i].setVisible(True)
            else:
                self._highlight_icons[i].setVisible(False)
                self._highlight_labels[i].setVisible(False)

        for aid, dot in self._dot_buttons.items():
            if aid == app_id:
                dot.setFixedSize(18, 7)
                dot.setStyleSheet(
                    f"background-color: {b_accent}; border: none; border-radius: 3px; padding: 0px;"
                )
            else:
                dot.setFixedSize(7, 7)
                dot.setStyleSheet(
                    "background-color: rgba(255, 255, 255, 0.30); border: none; border-radius: 3px; padding: 0px;"
                )

        if animate:
            self._fade_anim.stop()
            self._opacity_effect.setOpacity(0.28)
            self._fade_anim.setStartValue(0.28)
            self._fade_anim.setEndValue(1.0)
            self._fade_anim.start()
        else:
            self._fade_anim.stop()
            self._opacity_effect.setOpacity(1.0)


class AppCardWidget(QFrame):
    """Tarjeta interactiva de aplicación en la rejilla Bento."""

    clicked = pyqtSignal(str)

    def __init__(self, spec: Dict, parent=None):
        super().__init__(parent)
        self.app_id: str = spec["id"]
        self.spec = spec
        self.setObjectName("app_card")
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(11, 7, 11, 7)
        layout.setSpacing(4)

        top_row = QHBoxLayout()
        top_row.setSpacing(8)

        self.checkbox = VectorCheckBox("", self)
        self.checkbox.setChecked(bool(spec.get("default_selected", True)))
        top_row.addWidget(self.checkbox)

        icon_box = QLabel(self)
        icon_box.setFixedSize(30, 30)
        icon_box.setAlignment(Qt.AlignmentFlag.AlignCenter)
        accent_bg = spec.get("accent_bg", "#EFF6FF")
        accent_fg = spec.get("accent_fg", "#1D4ED8")
        icon_box.setStyleSheet(
            f"background-color: {accent_bg}; border-radius: 7px; "
            f"border: 1px solid rgba(15, 23, 42, 0.08);"
        )
        icon_box.setPixmap(
            make_ui_icon(spec.get("icon_key", "launcher"), accent_fg, 16, stroke_width=1.8).pixmap(16, 16)
        )
        top_row.addWidget(icon_box)

        self.lbl_name = QLabel(spec["name"], self)
        self.lbl_name.setStyleSheet(
            "font-size: 12.5px; font-weight: 700; color: #0F172A; background: transparent;"
        )
        self.lbl_name.setWordWrap(True)
        top_row.addWidget(self.lbl_name, 1)

        self.lbl_view_pill = QLabel("En vista", self)
        self.lbl_view_pill.setStyleSheet(
            f"background-color: {accent_bg}; color: {accent_fg}; "
            f"border: 1px solid {accent_fg}; border-radius: 8px; "
            f"padding: 1px 6px; font-size: 10px; font-weight: 700;"
        )
        self.lbl_view_pill.setVisible(False)
        top_row.addWidget(self.lbl_view_pill)

        self.status_badge = QLabel("Disponible", self)
        self.status_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        top_row.addWidget(self.status_badge)

        self.btn_run = QPushButton("Abrir", self)
        self.btn_run.setObjectName("btn_card_run")
        self.btn_run.setIcon(make_ui_icon("external", "#334155", 12))
        self.btn_run.setIconSize(QSize(12, 12))
        top_row.addWidget(self.btn_run)

        layout.addLayout(top_row)

        self.lbl_desc = QLabel(spec["description"], self)
        self.lbl_desc.setStyleSheet(
            "font-size: 11px; color: #475569; background: transparent;"
        )
        self.lbl_desc.setWordWrap(True)
        layout.addWidget(self.lbl_desc)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.app_id)
        super().mousePressEvent(event)

    def apply_visual_state(self, selected: bool, spotlighted: bool):
        accent_fg = self.spec.get("accent_fg", "#2563EB")
        self.lbl_view_pill.setVisible(spotlighted)
        if spotlighted:
            self.setStyleSheet(
                f"QFrame#app_card {{ background-color: #FFFFFF; "
                f"border: 2px solid {accent_fg}; border-radius: 10px; }}"
            )
        elif selected:
            self.setStyleSheet(
                "QFrame#app_card { background-color: #F4F7FB; "
                "border: 1.5px solid #94A3B8; border-radius: 10px; }"
                "QFrame#app_card:hover { background-color: #FAFCFF; border-color: #64748B; }"
            )
        else:
            self.setStyleSheet(
                "QFrame#app_card { background-color: #E9EFF6; "
                "border: 1px solid #C5D0DF; border-radius: 10px; }"
                "QFrame#app_card:hover { background-color: #F1F5F9; border-color: #94A3B8; }"
            )


class _WorkerSignals(QObject):
    progress = pyqtSignal(int, str)
    current_app = pyqtSignal(str)
    log = pyqtSignal(str)
    finished = pyqtSignal(bool, str)


class SuiteInstallerWindow(QMainWindow):
    def __init__(self, local_dist_dir: str = "", uninstall_mode: bool = False):
        super().__init__()
        self.engine = SuiteInstallerEngine(local_dist_dir=local_dist_dir or None)
        self.signals = _WorkerSignals()
        self._busy = False
        self._checkboxes: Dict[str, QCheckBox] = {}
        self._cards: Dict[str, AppCardWidget] = {}
        self._status_badges: Dict[str, QLabel] = {}
        self._launch_buttons: Dict[str, QPushButton] = {}
        self._installed_map: Dict[str, bool] = {}
        self._spotlight_id: str = _CATALOG_ORDER[0]

        self.setWindowTitle(f"Suite IA Local — Instalador Oficial v{APP_VERSION}")
        self.setWindowIcon(make_brand_icon())

        self._carousel_timer = QTimer(self)
        self._carousel_timer.setInterval(6500)
        self._carousel_timer.timeout.connect(self._advance_carousel)

        self._cooldown_timer = QTimer(self)
        self._cooldown_timer.setSingleShot(True)
        self._cooldown_timer.setInterval(14000)
        self._cooldown_timer.timeout.connect(self._resume_carousel_if_idle)

        self.signals.progress.connect(self._on_progress)
        self.signals.current_app.connect(self._on_installing_app)
        self.signals.log.connect(self._append_log)
        self.signals.finished.connect(self._on_worker_finished)

        self._init_ui(uninstall_mode=uninstall_mode)
        self._fit_to_desktop()
        self.refresh_statuses()
        self._spotlight_app(_CATALOG_ORDER[0], animate=False, user_triggered=False)
        self._carousel_timer.start()

    def _active_screen_geometry(self):
        screen = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
        if screen is not None:
            return screen.availableGeometry()
        return None

    def _fit_to_desktop(self):
        avail = self._active_screen_geometry()
        if avail is None:
            self.resize(820, 640)
            self.setMinimumSize(580, 440)
            return

        target_w = min(840, max(560, avail.width() - 40))
        target_h = min(650, max(440, avail.height() - 68))
        self.setMinimumSize(min(580, target_w), min(430, target_h))
        self.resize(target_w, target_h)

        x = avail.x() + max(0, (avail.width() - target_w) // 2)
        y = avail.y() + max(4, (avail.height() - target_h - 32) // 2)
        self.move(x, y)

    def _init_ui(self, uninstall_mode: bool = False):
        self.setStyleSheet("""
            QMainWindow, QWidget#central_host {
                background-color: #DCE3EC;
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
                background: #94A3B8;
                border-radius: 3px;
                min-height: 24px;
            }
            QScrollBar::handle:vertical:hover {
                background: #64748B;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
            QFrame#header_bar {
                background-color: #152236;
                border-bottom: 1px solid #0F172A;
            }
            QFrame#footer_bar {
                background-color: #CFD8E4;
                border-top: 1px solid #B8C4D4;
            }
            QFrame#panel_card {
                background-color: #E8EEF5;
                border: 1px solid #C5D0DF;
                border-radius: 10px;
            }
            QFrame#trust_pill {
                background-color: #0F352E;
                border: 1px solid #10B981;
                border-radius: 13px;
            }
            QFrame#segmented_group {
                background-color: #C7D2E0;
                border: 1px solid #B1BFCF;
                border-radius: 8px;
            }
            QPushButton {
                background-color: #EEF2F7;
                color: #1E293B;
                border: 1px solid #B8C4D4;
                border-radius: 7px;
                padding: 5px 11px;
                font-size: 12px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #FFFFFF;
                border-color: #94A3B8;
            }
            QPushButton:disabled {
                background-color: #E2E8F0;
                color: #94A3B8;
                border-color: #CBD5E1;
            }
            QPushButton#btn_card_run {
                padding: 3px 9px;
                font-size: 11px;
                border-radius: 6px;
            }
            QPushButton#seg_btn {
                background-color: transparent;
                color: #334155;
                border: none;
                border-radius: 6px;
                padding: 4px 11px;
                font-size: 11.5px;
                font-weight: 600;
            }
            QPushButton#seg_btn:checked {
                background-color: #FFFFFF;
                color: #0F172A;
                border: 1px solid #B8C4D4;
            }
            QPushButton#seg_btn:hover:!checked {
                color: #0F172A;
            }
            QPushButton#btn_primary {
                background-color: #2563EB;
                color: #FFFFFF;
                border: none;
                border-radius: 7px;
                padding: 7px 16px;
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
                background-color: #F8FAFC;
                color: #DC2626;
                border: 1px solid #FCA5A5;
                border-radius: 7px;
                padding: 6px 12px;
                font-size: 12px;
                font-weight: 600;
            }
            QPushButton#btn_danger_ghost:hover {
                background-color: #FEF2F2;
                border-color: #F87171;
            }
            QPushButton#btn_danger_ghost:disabled {
                color: #94A3B8;
                border-color: #CBD5E1;
                background-color: #E2E8F0;
            }
            QPushButton#btn_link {
                background-color: transparent;
                color: #1D4ED8;
                border: none;
                padding: 2px 4px;
                font-size: 11px;
                font-weight: 600;
            }
            QPushButton#btn_link:hover {
                color: #1E40AF;
                text-decoration: underline;
            }
            QProgressBar {
                background-color: #C5D0DF;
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
                background-color: #F1F5F9;
                color: #1E293B;
                border: 1px solid #C5D0DF;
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
        # 1. HEADER DEEP-NAVY CON LOGO VECTORIAL + INSIGNIA DE CONFIANZA
        # ------------------------------------------------------------------
        header = QFrame(central)
        header.setObjectName("header_bar")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(18, 9, 18, 9)
        header_layout.setSpacing(12)

        logo_lbl = QLabel(header)
        logo_lbl.setFixedSize(38, 38)
        logo_lbl.setPixmap(render_brand_logo_pixmap(38))
        logo_lbl.setStyleSheet("background: transparent;")
        header_layout.addWidget(logo_lbl)

        title_col = QVBoxLayout()
        title_col.setSpacing(1)
        lbl_brand = QLabel("Suite IA Local", header)
        lbl_brand.setStyleSheet(
            "font-size: 16.5px; font-weight: 700; color: #F8FAFC; background: transparent;"
        )
        title_col.addWidget(lbl_brand)

        lbl_sub = QLabel(f"Asistente de instalación oficial · Versión {APP_VERSION}", header)
        lbl_sub.setStyleSheet("font-size: 11.5px; color: #94A3B8; background: transparent;")
        title_col.addWidget(lbl_sub)
        header_layout.addLayout(title_col)

        header_layout.addStretch()

        trust_pill = QFrame(header)
        trust_pill.setObjectName("trust_pill")
        trust_layout = QHBoxLayout(trust_pill)
        trust_layout.setContentsMargins(10, 4, 12, 4)
        trust_layout.setSpacing(6)

        trust_ico = QLabel(trust_pill)
        trust_ico.setPixmap(make_ui_icon("shield_check", "#34D399", 14, stroke_width=2.0).pixmap(14, 14))
        trust_ico.setStyleSheet("background: transparent;")
        trust_layout.addWidget(trust_ico)

        trust_txt = QLabel("100% Local · Verificado SHA-256", trust_pill)
        trust_txt.setStyleSheet(
            "color: #A7F3D0; font-size: 11px; font-weight: 700; background: transparent;"
        )
        trust_layout.addWidget(trust_txt)
        header_layout.addWidget(trust_pill)

        root_layout.addWidget(header)

        # ------------------------------------------------------------------
        # 2. CUERPO CENTRAL (#DCE3EC) CON BANNER ANIMADO + REJILLA BENTO
        # ------------------------------------------------------------------
        body = QWidget(central)
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(18, 10, 18, 8)
        body_layout.setSpacing(8)

        self.showcase_banner = ShowcaseBannerWidget(body)
        self.showcase_banner.app_navigated.connect(self._on_banner_navigated)
        body_layout.addWidget(self.showcase_banner)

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
        self.lbl_selection_count.setStyleSheet("color: #334155; font-size: 11.5px; font-weight: 600;")
        top_controls.addWidget(self.lbl_selection_count)
        body_layout.addLayout(top_controls)

        # Rejilla Bento simétrica dentro de QScrollArea
        scroll = QScrollArea(body)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")

        grid_host = QWidget()
        grid_host.setStyleSheet("background: transparent;")
        bento_grid = QGridLayout(grid_host)
        bento_grid.setContentsMargins(1, 1, 4, 1)
        bento_grid.setHorizontalSpacing(8)
        bento_grid.setVerticalSpacing(6)
        bento_grid.setColumnStretch(0, 1)
        bento_grid.setColumnStretch(1, 1)

        positions = {
            "widget_lanzador": (0, 0, 1, 2),
            "asistente_reunion": (1, 0, 1, 1),
            "traductor_audio": (1, 1, 1, 1),
            "traductor_local": (2, 0, 1, 1),
            "visor_sesiones": (2, 1, 1, 1),
        }

        fallback_row = 3
        for spec in SUITE_CATALOG:
            aid = spec["id"]
            card = AppCardWidget(spec, grid_host)
            card.clicked.connect(lambda clicked_id: self._spotlight_app(clicked_id, animate=True, user_triggered=True))
            card.checkbox.toggled.connect(lambda checked, tid=aid: self._on_card_checkbox_toggled(tid, checked))
            card.btn_run.clicked.connect(lambda _c, tid=aid: self.engine.launch_app(tid))

            self._cards[aid] = card
            self._checkboxes[aid] = card.checkbox
            self._status_badges[aid] = card.status_badge
            self._launch_buttons[aid] = card.btn_run

            if aid in positions:
                r, c, rs, cs = positions[aid]
                bento_grid.addWidget(card, r, c, rs, cs)
            else:
                bento_grid.addWidget(card, fallback_row, 0, 1, 2)
                fallback_row += 1

        bento_grid.setRowStretch(fallback_row, 1)
        scroll.setWidget(grid_host)
        body_layout.addWidget(scroll, 1)

        # Panel de opciones de instalación y drawer técnico colapsable
        opts_card = QFrame(body)
        opts_card.setObjectName("panel_card")
        opts_layout = QVBoxLayout(opts_card)
        opts_layout.setContentsMargins(13, 9, 13, 9)
        opts_layout.setSpacing(6)

        chk_row = QHBoxLayout()
        chk_row.setSpacing(14)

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
        self.lbl_root.setStyleSheet("color: #475569; font-size: 11px; background: transparent;")
        meta_row.addWidget(self.lbl_root, 1)

        self.btn_advanced = QPushButton("Opciones avanzadas", opts_card)
        self.btn_advanced.setObjectName("btn_link")
        self.btn_advanced.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_advanced.setIcon(make_ui_icon("chevron_right", "#1D4ED8", 13))
        self.btn_advanced.setIconSize(QSize(13, 13))
        self.btn_advanced.clicked.connect(self._toggle_advanced_panel)
        meta_row.addWidget(self.btn_advanced)
        opts_layout.addLayout(meta_row)

        self.advanced_panel = QWidget(opts_card)
        adv_layout = QVBoxLayout(self.advanced_panel)
        adv_layout.setContentsMargins(0, 4, 0, 0)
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
        self.log_box.setMaximumHeight(78)
        adv_layout.addWidget(self.log_box)

        self.advanced_panel.hide()
        opts_layout.addWidget(self.advanced_panel)

        body_layout.addWidget(opts_card)

        # Estado de progreso
        status_col = QVBoxLayout()
        status_col.setSpacing(5)
        self.lbl_status = QLabel("Haz clic en cualquier tarjeta para explorar sus funciones.", body)
        self.lbl_status.setStyleSheet("color: #1E293B; font-size: 11.5px; font-weight: 600;")
        status_col.addWidget(self.lbl_status)

        self.progress_bar = QProgressBar(body)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setFixedHeight(8)
        status_col.addWidget(self.progress_bar)
        body_layout.addLayout(status_col)

        root_layout.addWidget(body, 1)

        # ------------------------------------------------------------------
        # 3. FOOTER CON ACCIONES PRINCIPALES
        # ------------------------------------------------------------------
        footer = QFrame(central)
        footer.setObjectName("footer_bar")
        footer_layout = QHBoxLayout(footer)
        footer_layout.setContentsMargins(18, 10, 18, 10)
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

    def closeEvent(self, event):
        self._carousel_timer.stop()
        self._cooldown_timer.stop()
        super().closeEvent(event)

    def _source_text(self) -> str:
        if self.engine.local_dist_dir:
            return f"Origen de paquetes: {self.engine.local_dist_dir}"
        return "Origen de paquetes: GitHub Releases oficiales (github.com/deybar)"

    def _toggle_advanced_panel(self):
        visible = not self.advanced_panel.isVisible()
        self.advanced_panel.setVisible(visible)
        ico_name = "chevron_down" if visible else "chevron_right"
        self.btn_advanced.setIcon(make_ui_icon(ico_name, "#1D4ED8", 13))
        avail = self._active_screen_geometry()
        if avail is not None:
            max_h = max(430, avail.height() - 56)
            if self.height() > max_h:
                self.resize(self.width(), max_h)

    def _pick_local_dist(self):
        chosen = QFileDialog.getExistingDirectory(self, "Seleccionar carpeta con paquetes -win64-portable.zip")
        if chosen:
            self.engine.local_dist_dir = os.path.abspath(chosen)
            self.lbl_source.setText(self._source_text())
            self._append_log(f"Origen local configurado: {self.engine.local_dist_dir}")

    def _advance_carousel(self):
        if self._busy:
            return
        idx = _CATALOG_ORDER.index(self._spotlight_id)
        next_id = _CATALOG_ORDER[(idx + 1) % len(_CATALOG_ORDER)]
        self._spotlight_app(next_id, animate=True, user_triggered=False)

    def _resume_carousel_if_idle(self):
        if not self._busy and not self._carousel_timer.isActive():
            self._carousel_timer.start()

    def _on_banner_navigated(self, app_id: str):
        self._spotlight_id = app_id
        self._refresh_card_styles()
        if not self._busy:
            self._carousel_timer.stop()
            self._cooldown_timer.start()

    def _spotlight_app(
        self,
        app_id: str,
        installing: bool = False,
        animate: bool = True,
        user_triggered: bool = False,
    ):
        if app_id not in self._cards:
            return
        self._spotlight_id = app_id
        self.showcase_banner.set_app(app_id, installing=installing, animate=animate)
        self._refresh_card_styles()
        if user_triggered and not self._busy:
            self._carousel_timer.stop()
            self._cooldown_timer.start()

    def _refresh_card_styles(self):
        selected = set(self._selected_ids())
        for aid, card in self._cards.items():
            card.apply_visual_state(
                selected=(aid in selected),
                spotlighted=(aid == self._spotlight_id),
            )

    def _on_card_checkbox_toggled(self, app_id: str, checked: bool):
        self._on_selection_changed()
        if checked:
            self._spotlight_app(app_id, animate=True, user_triggered=True)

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
        self._refresh_card_styles()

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
                    "border: 1px solid #A7F3D0; border-radius: 10px; "
                    "padding: 2px 7px; font-size: 10.5px; font-weight: 700;"
                )
                btn.setEnabled(True)
                btn.setVisible(True)
            else:
                badge.setText("Disponible")
                badge.setStyleSheet(
                    "background-color: #E2E8F0; color: #475569; "
                    "border: 1px solid #CBD5E1; border-radius: 10px; "
                    "padding: 2px 7px; font-size: 10.5px; font-weight: 600;"
                )
                btn.setEnabled(False)
                btn.setVisible(False)
        self._update_selection_summary()

    def _set_busy(self, busy: bool):
        self._busy = busy
        self.btn_install.setEnabled(not busy)
        self.btn_uninstall.setEnabled(not busy)
        self.btn_local_dir.setEnabled(not busy)
        self.chk_prepare_models.setEnabled(not busy)
        self.chk_desktop.setEnabled(not busy)
        if busy:
            self._carousel_timer.stop()
            self._cooldown_timer.stop()
        else:
            self._update_selection_summary()
            self._carousel_timer.start()

    def _selected_ids(self) -> List[str]:
        return [aid for aid, chk in self._checkboxes.items() if chk.isChecked()]

    def _on_installing_app(self, app_id: str):
        self._spotlight_app(app_id, installing=True, animate=True, user_triggered=False)

    def _on_progress(self, pct: int, msg: str):
        self.progress_bar.setValue(max(0, min(100, pct)))
        if msg:
            self.lbl_status.setText(msg)
            self._append_log(msg)

    def _append_log(self, msg: str):
        self.log_box.appendPlainText(msg)

    def _on_worker_finished(self, ok: bool, summary: str):
        self._set_busy(False)
        self.showcase_banner.set_app(self._spotlight_id, installing=False, animate=False)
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
                    self.signals.current_app.emit(aid)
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
