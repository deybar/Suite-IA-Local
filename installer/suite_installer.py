"""
Instalador y Gestor Modular GUI para Suite IA Local (Windows — Santuario Luminoso).
Permite instalar la Suite completa o componentes individuales sin permisos de Administrador,
combinando privacidad local soberana con acabados de nivel profesional.
"""

import argparse
import os
import sys
import threading
from typing import Dict, List, Tuple

if "--version" in sys.argv:
    print("SuiteIALocal-Installer v2.0.1")
    sys.exit(0)

INSTALLER_DIR = os.path.dirname(os.path.abspath(__file__))
if INSTALLER_DIR not in sys.path:
    sys.path.insert(0, INSTALLER_DIR)

if "--check-imports" in sys.argv:
    try:
        from PyQt6 import QtWidgets  # noqa: F401
        import installer_assets  # noqa: F401
        import installer_core  # noqa: F401
        print("IMPORTS_OK", flush=True)
        sys.exit(0)
    except Exception as exc:
        print(f"IMPORT_CHECK_FAILED: {exc}", flush=True)
        sys.exit(1)

from PyQt6.QtCore import (
    QEasingCurve,
    QObject,
    QPointF,
    QPropertyAnimation,
    QRectF,
    QSize,
    Qt,
    QTimer,
    pyqtSignal,
)
from PyQt6.QtGui import (
    QColor,
    QCursor,
    QFont,
    QFontDatabase,
    QGuiApplication,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)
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

from installer_assets import (
    make_brand_icon,
    make_duotone_app_icon,
    make_ui_icon,
    render_brand_logo_pixmap,
)
from installer_core import (
    APP_VERSION,
    SUITE_CATALOG,
    SuiteInstallerEngine,
    _CATALOG_BY_ID,
)

_CATALOG_ORDER: List[str] = [item["id"] for item in SUITE_CATALOG]


def _resolve_ui_fonts() -> Tuple[str, str]:
    """Resuelve Segoe UI Variable en Windows 11 con fallback automático a Segoe UI en Win 10."""
    try:
        families = set(QFontDatabase.families())
    except Exception:
        families = set()
    display_fam = "Segoe UI Variable Display" if "Segoe UI Variable Display" in families else "Segoe UI"
    text_fam = "Segoe UI Variable Text" if "Segoe UI Variable Text" in families else "Segoe UI"
    return display_fam, text_fam


class WatercolorCanvas(QWidget):
    """Lienzo porcelana mate (#EAEFF6) con dos aguadas minerales sutiles en esquinas opuestas."""

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(self.rect())
        w = max(1.0, rect.width())
        h = max(1.0, rect.height())

        painter.fillRect(rect, QColor("#EAEFF6"))

        washes = [
            (QPointF(w * 0.90, h * 0.14), max(w, h) * 0.56, QColor(56, 189, 248, 26)),
            (QPointF(w * 0.10, h * 0.88), max(w, h) * 0.56, QColor(99, 102, 241, 22)),
        ]
        for center, rad, color in washes:
            rg = QRadialGradient(center, rad)
            rg.setColorAt(0.0, color)
            rg.setColorAt(1.0, QColor(color.red(), color.green(), color.blue(), 0))
            painter.fillRect(rect, rg)

        painter.end()


class WatercolorHeaderBar(QFrame):
    """Encabezado obsidiana (#0B1120) con aurora sutil tras El Núcleo Soberano."""

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(self.rect())
        w = max(1.0, rect.width())
        h = max(1.0, rect.height())

        painter.fillRect(rect, QColor("#0B1120"))

        auroras = [
            (QPointF(w * 0.10, h * 0.50), w * 0.28, QColor(30, 58, 138, 85)),
            (QPointF(w * 0.88, h * 0.45), w * 0.26, QColor(14, 116, 144, 45)),
        ]
        for center, rad, color in auroras:
            rg = QRadialGradient(center, rad)
            rg.setColorAt(0.0, color)
            rg.setColorAt(1.0, QColor(color.red(), color.green(), color.blue(), 0))
            painter.fillRect(rect, rg)

        painter.end()


class VectorCheckBox(QCheckBox):
    """Checkbox vectorial nítido calibrado para el sistema Santuario Luminoso."""

    def __init__(self, text: str = "", parent=None, font_family: str = "Segoe UI"):
        super().__init__(text, parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._hovered = False
        self.setFont(QFont(font_family, 9))

    def sizeHint(self) -> QSize:
        fm = self.fontMetrics()
        if not self.text():
            return QSize(18, 18)
        return QSize(25 + fm.horizontalAdvance(self.text()) + 4, max(20, fm.height() + 4))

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

        box_sz = 16.0
        y = (self.height() - box_sz) / 2.0
        box_rect = QRectF(1.0, y, box_sz, box_sz)

        checked = self.isChecked()
        enabled = self.isEnabled()

        if checked:
            fill = QColor("#1E40AF" if enabled else "#93C5FD")
            border = QColor("#1E40AF" if enabled else "#93C5FD")
        else:
            fill = QColor("#FFFFFF" if enabled else "#E2E8F0")
            border = QColor("#475569" if (self._hovered and enabled) else "#94A3B8")

        painter.setBrush(fill)
        painter.setPen(QPen(border, 1.4))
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
            path.moveTo(4.5, y + 8.3)
            path.lineTo(7.4, y + 11.3)
            path.lineTo(13.2, y + 5.2)
            painter.drawPath(path)

        txt = self.text()
        if txt:
            painter.setPen(QColor("#0F172A" if enabled else "#64748B"))
            painter.setFont(self.font())
            text_rect = QRectF(23.0, 0.0, max(0.0, self.width() - 24.0), float(self.height()))
            painter.drawText(
                text_rect,
                Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                txt,
            )

        painter.end()


class ShowcaseBannerWidget(QFrame):
    """Banner Hero acuarela animado sin bordes con velo oscuro izq-a-der para contraste AAA."""

    app_navigated = pyqtSignal(str)

    def __init__(self, display_font: str = "Segoe UI", text_font: str = "Segoe UI", parent=None):
        super().__init__(parent)
        self.setObjectName("showcase_banner")
        self._display_font = display_font
        self._text_font = text_font
        self.current_app_id: str = _CATALOG_ORDER[0]
        self._installing: bool = False
        self._dot_buttons: Dict[str, QPushButton] = {}
        self._highlight_icons: List[QLabel] = []
        self._highlight_labels: List[QLabel] = []
        self._wc_colors: List[str] = list(SUITE_CATALOG[0]["wc_colors"])

        self.setStyleSheet("""
            QFrame#showcase_banner {
                background: transparent;
                border: none;
            }
            QPushButton#banner_nav_btn {
                background-color: rgba(255, 255, 255, 0.14);
                border: none;
                border-radius: 6px;
                padding: 0px;
            }
            QPushButton#banner_nav_btn:hover {
                background-color: rgba(255, 255, 255, 0.28);
            }
        """)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(14, 8, 14, 8)
        outer.setSpacing(0)

        self._content_host = QWidget(self)
        self._content_host.setObjectName("banner_content_host")
        self._content_host.setStyleSheet("QWidget#banner_content_host { background: transparent; }")
        self._opacity_effect = QGraphicsOpacityEffect(self._content_host)
        self._opacity_effect.setOpacity(1.0)
        self._content_host.setGraphicsEffect(self._opacity_effect)

        self._fade_anim = QPropertyAnimation(self._opacity_effect, b"opacity", self)
        self._fade_anim.setDuration(160)
        self._fade_anim.setEasingCurve(QEasingCurve.Type.OutCubic)

        content_layout = QHBoxLayout(self._content_host)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(13)

        # Medallón translúcido cristalino con icono duotono (cero parches blancos sólidos)
        self.lbl_icon = QLabel(self._content_host)
        self.lbl_icon.setFixedSize(46, 46)
        self.lbl_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_icon.setStyleSheet(
            "background-color: rgba(255, 255, 255, 0.12); "
            "border: 1px solid rgba(255, 255, 255, 0.24); "
            "border-radius: 12px;"
        )
        content_layout.addWidget(self.lbl_icon, 0, Qt.AlignmentFlag.AlignTop)

        right_col = QVBoxLayout()
        right_col.setContentsMargins(0, 0, 0, 0)
        right_col.setSpacing(3)

        # Línea 1: Eyebrow kicker plano + controles de carrusel
        eyebrow_row = QHBoxLayout()
        eyebrow_row.setSpacing(8)

        self.lbl_category = QLabel("", self._content_host)
        eyebrow_row.addWidget(self.lbl_category)
        eyebrow_row.addStretch()

        nav_row = QHBoxLayout()
        nav_row.setSpacing(4)

        self.btn_prev = QPushButton("", self._content_host)
        self.btn_prev.setObjectName("banner_nav_btn")
        self.btn_prev.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_prev.setFixedSize(22, 22)
        self.btn_prev.setIcon(make_ui_icon("chevron_left", "#F8FAFC", 12, stroke_width=2.0))
        self.btn_prev.setIconSize(QSize(12, 12))
        self.btn_prev.setToolTip("Aplicación anterior")
        self.btn_prev.clicked.connect(lambda: self._step(-1))
        nav_row.addWidget(self.btn_prev)

        for aid in _CATALOG_ORDER:
            dot = QPushButton("", self._content_host)
            dot.setObjectName("banner_dot_btn")
            dot.setCursor(Qt.CursorShape.PointingHandCursor)
            dot.setFixedSize(16, 8)
            dot.setToolTip(_CATALOG_BY_ID[aid]["name"])
            dot.clicked.connect(lambda _c, target=aid: self._emit_nav(target))
            self._dot_buttons[aid] = dot
            nav_row.addWidget(dot)

        self.btn_next = QPushButton("", self._content_host)
        self.btn_next.setObjectName("banner_nav_btn")
        self.btn_next.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_next.setFixedSize(22, 22)
        self.btn_next.setIcon(make_ui_icon("chevron_right", "#F8FAFC", 12, stroke_width=2.0))
        self.btn_next.setIconSize(QSize(12, 12))
        self.btn_next.setToolTip("Siguiente aplicación")
        self.btn_next.clicked.connect(lambda: self._step(1))
        nav_row.addWidget(self.btn_next)

        eyebrow_row.addLayout(nav_row)
        right_col.addLayout(eyebrow_row)

        # Línea 2: Título principal + badge dinámico (solo visible durante instalación)
        title_row = QHBoxLayout()
        title_row.setSpacing(8)

        self.lbl_title = QLabel("", self._content_host)
        self.lbl_title.setStyleSheet(
            f"font-family: '{self._display_font}'; font-size: 16px; "
            "font-weight: 700; color: #F8FAFC; background: transparent;"
        )
        title_row.addWidget(self.lbl_title)

        self.lbl_mode = QLabel("Instalando ahora...", self._content_host)
        self.lbl_mode.setStyleSheet(
            f"font-family: '{self._text_font}'; font-size: 10px; font-weight: 700; "
            "color: #ECFDF5; background-color: #059669; "
            "border: none; border-radius: 8px; padding: 2px 8px;"
        )
        self.lbl_mode.setVisible(False)
        title_row.addWidget(self.lbl_mode)
        title_row.addStretch()
        right_col.addLayout(title_row)

        # Línea 3: Propuesta de valor
        self.lbl_tagline = QLabel("", self._content_host)
        self.lbl_tagline.setStyleSheet(
            f"font-family: '{self._text_font}'; font-size: 12px; color: #CBD5E1; background: transparent;"
        )
        self.lbl_tagline.setWordWrap(True)
        right_col.addWidget(self.lbl_tagline)

        # Línea 4: Grid 2x2 de bondades clave
        highlights_grid = QGridLayout()
        highlights_grid.setContentsMargins(0, 2, 0, 0)
        highlights_grid.setHorizontalSpacing(14)
        highlights_grid.setVerticalSpacing(2)
        highlights_grid.setColumnStretch(0, 1)
        highlights_grid.setColumnStretch(1, 1)

        for idx in range(4):
            cell = QHBoxLayout()
            cell.setContentsMargins(0, 0, 0, 0)
            cell.setSpacing(6)

            ico = QLabel(self._content_host)
            ico.setFixedSize(13, 13)
            ico.setStyleSheet("background: transparent;")
            cell.addWidget(ico, 0, Qt.AlignmentFlag.AlignTop)

            txt = QLabel("", self._content_host)
            txt.setStyleSheet(
                f"font-family: '{self._text_font}'; font-size: 11px; "
                "font-weight: 500; color: #F1F5F9; background: transparent;"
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

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(self.rect())
        w = max(1.0, rect.width())
        h = max(1.0, rect.height())

        clip = QPainterPath()
        clip.addRoundedRect(rect, 14.0, 14.0)
        painter.save()
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setClipPath(clip)

        c0 = QColor(self._wc_colors[0])
        c1 = QColor(self._wc_colors[1])
        c2 = QColor(self._wc_colors[2])

        base = QLinearGradient(rect.topLeft(), rect.bottomRight())
        base.setColorAt(0.0, QColor("#0B1120"))
        base.setColorAt(0.45, c0)
        base.setColorAt(1.0, c1)
        painter.fillRect(rect, base)

        bloom_r = QRadialGradient(QPointF(rect.left() + w * 0.88, rect.top() + h * 0.20), max(w, h) * 0.52)
        c2_soft = QColor(c2)
        c2_soft.setAlpha(155)
        bloom_r.setColorAt(0.0, c2_soft)
        bloom_r.setColorAt(1.0, QColor(c2.red(), c2.green(), c2.blue(), 0))
        painter.fillRect(rect, bloom_r)

        bloom_b = QRadialGradient(QPointF(rect.left() + w * 0.14, rect.top() + h * 0.85), max(w, h) * 0.42)
        c1_soft = QColor(c1)
        c1_soft.setAlpha(115)
        bloom_b.setColorAt(0.0, c1_soft)
        bloom_b.setColorAt(1.0, QColor(c1.red(), c1.green(), c1.blue(), 0))
        painter.fillRect(rect, bloom_b)

        # Velo oscuro izquierdo->derecho para contraste AAA garantizado en texto blanco
        scrim = QLinearGradient(rect.left(), 0.0, rect.right(), 0.0)
        scrim.setColorAt(0.0, QColor(11, 17, 32, 224))
        scrim.setColorAt(0.55, QColor(11, 17, 32, 150))
        scrim.setColorAt(1.0, QColor(11, 17, 32, 92))
        painter.fillRect(rect, scrim)

        painter.restore()
        painter.end()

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
        self._wc_colors = list(spec.get("wc_colors") or ["#1E3A8A", "#2563EB", "#38BDF8"])
        b_accent = spec.get("banner_accent", "#7DD3FC")

        self.lbl_icon.setPixmap(
            make_duotone_app_icon(
                spec.get("icon_key", "launcher"),
                "#FFFFFF",
                b_accent,
                24,
                accent_alpha=165,
            ).pixmap(24, 24)
        )

        self.lbl_category.setText(spec.get("category", "MÓDULO"))
        self.lbl_category.setStyleSheet(
            f"font-family: '{self._text_font}'; font-size: 10px; font-weight: 700; "
            f"letter-spacing: 1px; color: {b_accent}; background: transparent; border: none;"
        )

        self.lbl_title.setText(spec["name"])
        self.lbl_mode.setVisible(bool(installing))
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
                dot.setFixedSize(16, 6)
                dot.setStyleSheet(
                    f"background-color: {b_accent}; border: none; border-radius: 3px; padding: 0px;"
                )
            else:
                dot.setFixedSize(6, 6)
                dot.setStyleSheet(
                    "background-color: rgba(255, 255, 255, 0.36); border: none; border-radius: 3px; padding: 0px;"
                )

        self.update()

        if animate:
            self._fade_anim.stop()
            self._opacity_effect.setOpacity(0.68)
            self._fade_anim.setStartValue(0.68)
            self._fade_anim.setEndValue(1.0)
            self._fade_anim.start()
        else:
            self._fade_anim.stop()
            self._opacity_effect.setOpacity(1.0)


class AppCardWidget(QFrame):
    """Lámina arquitectónica sin borde duro con barra de acento acuarela y check a la derecha."""

    clicked = pyqtSignal(str)

    def __init__(self, spec: Dict, text_font: str = "Segoe UI", parent=None):
        super().__init__(parent)
        self.app_id: str = spec["id"]
        self.spec = spec
        self._text_font = text_font
        self._wc_colors: List[str] = list(spec.get("wc_colors") or ["#1E3A8A", "#2563EB", "#38BDF8"])
        self._selected = bool(spec.get("default_selected", True))
        self._spotlighted = False
        self._installed = False
        self._installed_version = ""
        self._hovered = False

        self.setObjectName("app_card")
        self.setStyleSheet("QFrame#app_card { background: transparent; border: none; }")
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        row = QHBoxLayout(self)
        row.setContentsMargins(12, 6, 10, 6)
        row.setSpacing(10)

        # Izquierda: ficha tintada suave + icono duotono (sin bloque negro)
        self.icon_box = QLabel(self)
        self.icon_box.setFixedSize(30, 30)
        self.icon_box.setAlignment(Qt.AlignmentFlag.AlignCenter)
        row.addWidget(self.icon_box, 0, Qt.AlignmentFlag.AlignTop)

        # Centro: título y descripción limpia
        text_col = QVBoxLayout()
        text_col.setContentsMargins(0, 0, 0, 0)
        text_col.setSpacing(1)

        title_line = QHBoxLayout()
        title_line.setContentsMargins(0, 0, 0, 0)
        title_line.setSpacing(6)

        self.lbl_name = QLabel(spec["name"], self)
        title_line.addWidget(self.lbl_name)

        self.status_badge = QLabel("", self)
        self.status_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_badge.setVisible(False)
        title_line.addWidget(self.status_badge)
        title_line.addStretch()
        text_col.addLayout(title_line)

        self.lbl_desc = QLabel(spec["description"], self)
        self.lbl_desc.setWordWrap(True)
        text_col.addWidget(self.lbl_desc)

        row.addLayout(text_col, 1)

        # Derecha: botón Abrir (solo si instalada) + Checkbox a la derecha
        right_col = QHBoxLayout()
        right_col.setContentsMargins(0, 0, 0, 0)
        right_col.setSpacing(6)

        self.btn_run = QPushButton("Abrir", self)
        self.btn_run.setObjectName("btn_card_run")
        self.btn_run.setIcon(make_ui_icon("external", "#0F172A", 11, stroke_width=1.9))
        self.btn_run.setIconSize(QSize(11, 11))
        self.btn_run.setVisible(False)
        self.btn_run.setEnabled(False)
        right_col.addWidget(self.btn_run)

        self.checkbox = VectorCheckBox("", self, font_family=self._text_font)
        self.checkbox.setChecked(self._selected)
        right_col.addWidget(self.checkbox)

        row.addLayout(right_col, 0)
        self._sync_theme()

    def enterEvent(self, event):
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hovered = False
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.app_id)
        super().mousePressEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(self.rect())

        clip = QPainterPath()
        clip.addRoundedRect(rect, 11.0, 11.0)
        painter.save()
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setClipPath(clip)

        if self._spotlighted:
            painter.fillRect(rect, QColor("#FFFFFF"))

            # Susurro de acuarela en el 35% derecho
            c_wash = QColor(self._wc_colors[1])
            c_wash.setAlpha(36)
            rg = QRadialGradient(
                QPointF(rect.right() - rect.width() * 0.12, rect.top() + rect.height() * 0.35),
                max(rect.width(), rect.height()) * 0.42,
            )
            rg.setColorAt(0.0, c_wash)
            rg.setColorAt(1.0, QColor(c_wash.red(), c_wash.green(), c_wash.blue(), 0))
            painter.fillRect(rect, rg)

            # Barra vertical de acento acuarela de 3.5px en el borde izquierdo
            bar_rect = QRectF(rect.left(), rect.top(), 3.5, rect.height())
            bar_grad = QLinearGradient(bar_rect.topLeft(), bar_rect.bottomLeft())
            bar_grad.setColorAt(0.0, QColor(self._wc_colors[0]))
            bar_grad.setColorAt(1.0, QColor(self._wc_colors[2]))
            painter.fillRect(bar_rect, bar_grad)
        elif self._hovered:
            painter.fillRect(rect, QColor(255, 255, 255, 245))
        elif self._selected:
            painter.fillRect(rect, QColor("#F6F8FC"))
        else:
            painter.fillRect(rect, QColor(248, 250, 253, 198))

        # Bisel superior luminoso sutil + línea perimetral imperceptible
        if self._spotlighted or self._selected or self._hovered:
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QColor(15, 23, 42, 16), 1.0))
            painter.drawRoundedRect(rect.adjusted(0.5, 0.5, -0.5, -0.5), 11.0, 11.0)

        painter.restore()
        painter.end()

    def set_install_status(self, installed: bool, version: str = ""):
        self._installed = bool(installed)
        self._installed_version = version or APP_VERSION
        self._sync_theme()

    def apply_visual_state(self, selected: bool, spotlighted: bool):
        self._selected = bool(selected)
        self._spotlighted = bool(spotlighted)
        self._sync_theme()
        self.update()

    def _sync_theme(self):
        icon_key = self.spec.get("icon_key", "launcher")
        accent_fg = QColor(self.spec.get("accent_fg", "#1D4ED8"))
        tile_bg = QColor(accent_fg)
        tile_bg.setAlpha(46 if self._spotlighted else (30 if self._selected else 22))
        tile_rgba = f"rgba({tile_bg.red()}, {tile_bg.green()}, {tile_bg.blue()}, {tile_bg.alpha()})"

        self.icon_box.setStyleSheet(
            f"background-color: {tile_rgba}; border: none; border-radius: 8px;"
        )
        stroke_col = accent_fg.name() if (self._selected or self._spotlighted) else "#64748B"
        self.icon_box.setPixmap(
            make_duotone_app_icon(icon_key, stroke_col, accent_fg.name(), 17, accent_alpha=75).pixmap(17, 17)
        )

        title_color = "#0F172A" if (self._selected or self._spotlighted) else "#475569"
        desc_color = "#475569" if (self._selected or self._spotlighted) else "#64748B"

        self.lbl_name.setStyleSheet(
            f"font-family: '{self._text_font}'; font-size: 13px; "
            f"font-weight: 600; color: {title_color}; background: transparent;"
        )
        self.lbl_desc.setStyleSheet(
            f"font-family: '{self._text_font}'; font-size: 11px; "
            f"color: {desc_color}; background: transparent;"
        )

        if self._installed:
            self.status_badge.setText(f"Instalado · {self._installed_version}")
            self.status_badge.setStyleSheet(
                f"font-family: '{self._text_font}'; font-size: 10px; font-weight: 700; "
                "background-color: rgba(220, 252, 231, 210); color: #047857; "
                "border: none; border-radius: 8px; padding: 1px 7px;"
            )
            self.status_badge.setVisible(True)
        else:
            self.status_badge.setText("")
            self.status_badge.setVisible(False)

        self.btn_run.setEnabled(self._installed)
        self.btn_run.setVisible(self._installed)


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
        self._display_font, self._text_font = _resolve_ui_fonts()
        self._busy = False
        self._checkboxes: Dict[str, QCheckBox] = {}
        self._cards: Dict[str, AppCardWidget] = {}
        self._status_badges: Dict[str, QLabel] = {}
        self._launch_buttons: Dict[str, QPushButton] = {}
        self._installed_map: Dict[str, bool] = {}
        self._spotlight_id: str = _CATALOG_ORDER[0]
        self._idle_trust_text = (
            f"Instalación privada en {self.engine.install_root} · Sin permisos de Admin · Verificado SHA-256"
        )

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
            self.resize(820, 620)
            self.setMinimumSize(620, 510)
            return

        target_w = min(840, max(620, avail.width() - 40))
        target_h = min(620, max(500, avail.height() - 68))
        self.setMinimumSize(min(620, target_w), min(490, target_h))
        self.resize(target_w, target_h)

        x = avail.x() + max(0, (avail.width() - target_w) // 2)
        y = avail.y() + max(4, (avail.height() - target_h - 32) // 2)
        self.move(x, y)

    def _init_ui(self, uninstall_mode: bool = False):
        self.setStyleSheet(f"""
            QMainWindow {{
                background-color: #EAEFF6;
            }}
            QWidget#body_host, QWidget#grid_host, QWidget#adv_host {{
                background: transparent;
                border: none;
            }}
            QWidget {{
                color: #0F172A;
                font-family: '{self._text_font}', 'Segoe UI', sans-serif;
            }}
            QScrollBar:vertical {{
                background: transparent;
                width: 6px;
                margin: 2px;
            }}
            QScrollBar::handle:vertical {{
                background: rgba(15, 23, 42, 0.22);
                border-radius: 3px;
                min-height: 24px;
            }}
            QScrollBar::handle:vertical:hover {{
                background: rgba(15, 23, 42, 0.42);
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
                height: 0px;
            }}
            QFrame#header_bar {{
                background: transparent;
                border: none;
            }}
            QFrame#footer_bar {{
                background-color: rgba(246, 248, 252, 0.92);
                border-top: 1px solid rgba(15, 23, 42, 0.08);
            }}
            QFrame#panel_card {{
                background-color: rgba(255, 255, 255, 0.80);
                border: 1px solid rgba(15, 23, 42, 0.06);
                border-radius: 10px;
            }}
            QFrame#trust_pill {{
                background-color: rgba(15, 23, 42, 0.55);
                border: 1px solid rgba(52, 211, 153, 0.35);
                border-radius: 12px;
            }}
            QFrame#segmented_group {{
                background-color: rgba(15, 23, 42, 0.08);
                border: none;
                border-radius: 8px;
            }}
            QPushButton {{
                background-color: #FFFFFF;
                color: #0F172A;
                border: 1px solid rgba(15, 23, 42, 0.08);
                border-radius: 7px;
                padding: 5px 11px;
                font-size: 12px;
                font-weight: 600;
            }}
            QPushButton:hover {{
                background-color: #F8FAFC;
                border-color: rgba(15, 23, 42, 0.16);
            }}
            QPushButton:disabled {{
                background-color: rgba(255, 255, 255, 0.52);
                color: #94A3B8;
                border-color: rgba(15, 23, 42, 0.05);
            }}
            QPushButton#btn_card_run {{
                padding: 2px 8px;
                font-size: 11px;
                border-radius: 6px;
            }}
            QPushButton#seg_btn {{
                background-color: transparent;
                color: #475569;
                border: none;
                border-radius: 6px;
                padding: 3px 11px;
                font-size: 11px;
                font-weight: 600;
            }}
            QPushButton#seg_btn:checked {{
                background-color: #FFFFFF;
                color: #0F172A;
                border: 1px solid rgba(15, 23, 42, 0.08);
            }}
            QPushButton#seg_btn:hover:!checked {{
                color: #0F172A;
            }}
            QPushButton#btn_primary {{
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #0F172A, stop:1 #1E293B
                );
                color: #FFFFFF;
                border: none;
                border-radius: 7px;
                padding: 7px 16px;
                font-size: 12px;
                font-weight: 600;
            }}
            QPushButton#btn_primary:hover {{
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #1E3A8A, stop:1 #2563EB
                );
            }}
            QPushButton#btn_primary:disabled {{
                background: #94A3B8;
                color: #F8FAFC;
            }}
            QPushButton#btn_danger_ghost {{
                background-color: #FFFFFF;
                color: #B91C1C;
                border: 1px solid rgba(185, 28, 28, 0.18);
                border-radius: 7px;
                padding: 5px 11px;
                font-size: 12px;
                font-weight: 600;
            }}
            QPushButton#btn_danger_ghost:hover {{
                background-color: #FEF2F2;
            }}
            QPushButton#btn_danger_ghost:disabled {{
                color: #94A3B8;
                border-color: rgba(15, 23, 42, 0.05);
                background-color: rgba(255, 255, 255, 0.52);
            }}
            QPushButton#btn_link {{
                background-color: transparent;
                color: #1E40AF;
                border: none;
                padding: 2px 4px;
                font-size: 11px;
                font-weight: 600;
            }}
            QPushButton#btn_link:hover {{
                color: #1D4ED8;
                text-decoration: underline;
            }}
            QProgressBar {{
                background-color: rgba(15, 23, 42, 0.10);
                border: none;
                border-radius: 3px;
                height: 6px;
                text-align: center;
                color: transparent;
            }}
            QProgressBar::chunk {{
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #0EA5E9, stop:1 #2563EB
                );
                border-radius: 3px;
            }}
            QPlainTextEdit {{
                background-color: rgba(255, 255, 255, 0.88);
                color: #0F172A;
                border: 1px solid rgba(15, 23, 42, 0.08);
                border-radius: 7px;
                font-family: Consolas, monospace;
                font-size: 11px;
                padding: 6px;
            }}
        """)

        central = WatercolorCanvas(self)
        central.setObjectName("central_host")
        self.setCentralWidget(central)
        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # ------------------------------------------------------------------
        # 1. HEADER OBSIDIANA CON EL NÚCLEO SOBERANO + INDICADOR DE PRIVACIDAD
        # ------------------------------------------------------------------
        header = WatercolorHeaderBar(central)
        header.setObjectName("header_bar")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(18, 8, 18, 8)
        header_layout.setSpacing(11)

        logo_lbl = QLabel(header)
        logo_lbl.setFixedSize(36, 36)
        logo_lbl.setPixmap(render_brand_logo_pixmap(36))
        logo_lbl.setStyleSheet("background: transparent;")
        header_layout.addWidget(logo_lbl)

        title_col = QVBoxLayout()
        title_col.setSpacing(0)
        lbl_brand = QLabel("Suite IA Local", header)
        lbl_brand.setStyleSheet(
            f"font-family: '{self._display_font}'; font-size: 17px; "
            "font-weight: 700; color: #F8FAFC; background: transparent;"
        )
        title_col.addWidget(lbl_brand)

        lbl_sub = QLabel(f"IA soberana en tu PC · Versión {APP_VERSION}", header)
        lbl_sub.setStyleSheet(
            f"font-family: '{self._text_font}'; font-size: 11px; color: #94A3B8; background: transparent;"
        )
        title_col.addWidget(lbl_sub)
        header_layout.addLayout(title_col)

        header_layout.addStretch()

        trust_pill = QFrame(header)
        trust_pill.setObjectName("trust_pill")
        trust_layout = QHBoxLayout(trust_pill)
        trust_layout.setContentsMargins(10, 4, 11, 4)
        trust_layout.setSpacing(6)

        trust_ico = QLabel(trust_pill)
        trust_ico.setPixmap(make_ui_icon("shield_check", "#34D399", 13, stroke_width=2.0).pixmap(13, 13))
        trust_ico.setStyleSheet("background: transparent;")
        trust_layout.addWidget(trust_ico)

        trust_txt = QLabel("100% Offline · Sin nube · SHA-256", trust_pill)
        trust_txt.setStyleSheet(
            f"font-family: '{self._text_font}'; color: #E2E8F0; "
            "font-size: 11px; font-weight: 600; background: transparent;"
        )
        trust_layout.addWidget(trust_txt)
        header_layout.addWidget(trust_pill)

        root_layout.addWidget(header)

        # ------------------------------------------------------------------
        # 2. CUERPO CENTRAL (#EAEFF6)
        # ------------------------------------------------------------------
        body = QWidget(central)
        body.setObjectName("body_host")
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(16, 7, 16, 5)
        body_layout.setSpacing(5)

        self.showcase_banner = ShowcaseBannerWidget(
            display_font=self._display_font,
            text_font=self._text_font,
            parent=body,
        )
        self.showcase_banner.app_navigated.connect(self._on_banner_navigated)
        body_layout.addWidget(self.showcase_banner)

        # Barra segmentada + resumen
        top_controls = QHBoxLayout()
        top_controls.setSpacing(8)

        seg_frame = QFrame(body)
        seg_frame.setObjectName("segmented_group")
        seg_layout = QHBoxLayout(seg_frame)
        seg_layout.setContentsMargins(2, 2, 2, 2)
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
        self.lbl_selection_count.setStyleSheet(
            f"font-family: '{self._text_font}'; color: #475569; font-size: 11px; "
            "font-weight: 600; background: transparent;"
        )
        top_controls.addWidget(self.lbl_selection_count)
        body_layout.addLayout(top_controls)

        # Rejilla Bento compacta (todas las 5 tarjetas visibles incluso en 740x520)
        self.scroll_area = QScrollArea(body)
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll_area.setStyleSheet("QScrollArea { background: transparent; border: none; }")

        grid_host = QWidget()
        grid_host.setObjectName("grid_host")
        bento_grid = QGridLayout(grid_host)
        bento_grid.setContentsMargins(0, 0, 2, 0)
        bento_grid.setHorizontalSpacing(8)
        bento_grid.setVerticalSpacing(5)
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
            card = AppCardWidget(spec, text_font=self._text_font, parent=grid_host)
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
        self.scroll_area.setWidget(grid_host)
        body_layout.addWidget(self.scroll_area, 1)

        # Tira unificada de opciones + cajón colapsable
        opts_card = QFrame(body)
        opts_card.setObjectName("panel_card")
        opts_layout = QVBoxLayout(opts_card)
        opts_layout.setContentsMargins(12, 6, 12, 6)
        opts_layout.setSpacing(5)

        chk_row = QHBoxLayout()
        chk_row.setSpacing(12)

        self.chk_prepare_models = VectorCheckBox(
            "Incluir motores de IA locales (listos para usar sin internet)",
            opts_card,
            font_family=self._text_font,
        )
        self.chk_prepare_models.setChecked(True)
        chk_row.addWidget(self.chk_prepare_models)

        chk_row.addStretch()

        self.chk_desktop = VectorCheckBox(
            "Acceso en Escritorio",
            opts_card,
            font_family=self._text_font,
        )
        self.chk_desktop.setChecked(False)
        chk_row.addWidget(self.chk_desktop)

        self.btn_advanced = QPushButton("Ruta y opciones", opts_card)
        self.btn_advanced.setObjectName("btn_link")
        self.btn_advanced.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_advanced.setIcon(make_ui_icon("chevron_right", "#1E40AF", 12))
        self.btn_advanced.setIconSize(QSize(12, 12))
        self.btn_advanced.clicked.connect(self._toggle_advanced_panel)
        chk_row.addWidget(self.btn_advanced)
        opts_layout.addLayout(chk_row)

        self.advanced_panel = QWidget(opts_card)
        self.advanced_panel.setObjectName("adv_host")
        adv_layout = QVBoxLayout(self.advanced_panel)
        adv_layout.setContentsMargins(0, 4, 0, 0)
        adv_layout.setSpacing(5)

        self.lbl_root = QLabel(
            f"Destino: {self.engine.install_root} (sin permisos de Administrador)",
            self.advanced_panel,
        )
        self.lbl_root.setStyleSheet("color: #475569; font-size: 11px; background: transparent;")
        adv_layout.addWidget(self.lbl_root)

        src_row = QHBoxLayout()
        self.lbl_source = QLabel(self._source_text(), self.advanced_panel)
        self.lbl_source.setStyleSheet("color: #0F172A; font-size: 11px; background: transparent;")
        src_row.addWidget(self.lbl_source, 1)

        self.btn_local_dir = QPushButton("Elegir carpeta local (.zip)...", self.advanced_panel)
        self.btn_local_dir.clicked.connect(self._pick_local_dist)
        src_row.addWidget(self.btn_local_dir)
        adv_layout.addLayout(src_row)

        self.log_box = QPlainTextEdit(self.advanced_panel)
        self.log_box.setReadOnly(True)
        self.log_box.setMaximumHeight(68)
        adv_layout.addWidget(self.log_box)

        self.advanced_panel.hide()
        opts_layout.addWidget(self.advanced_panel)

        body_layout.addWidget(opts_card)

        # Franja contextual: confianza en reposo -> progreso vivo durante instalación
        status_col = QVBoxLayout()
        status_col.setContentsMargins(2, 0, 2, 0)
        status_col.setSpacing(4)
        self.lbl_status = QLabel(self._idle_trust_text, body)
        self.lbl_status.setStyleSheet(
            f"font-family: '{self._text_font}'; color: #475569; font-size: 11px; "
            "font-weight: 500; background: transparent;"
        )
        status_col.addWidget(self.lbl_status)

        self.progress_bar = QProgressBar(body)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setFixedHeight(6)
        self.progress_bar.setVisible(False)
        status_col.addWidget(self.progress_bar)
        body_layout.addLayout(status_col)

        root_layout.addWidget(body, 1)

        # ------------------------------------------------------------------
        # 3. FOOTER CON BOTÓN MAESTRO COHERENTE
        # ------------------------------------------------------------------
        footer = QFrame(central)
        footer.setObjectName("footer_bar")
        footer_layout = QHBoxLayout(footer)
        footer_layout.setContentsMargins(16, 8, 16, 8)
        footer_layout.setSpacing(8)

        self.btn_open_dir = QPushButton("Carpeta", footer)
        self.btn_open_dir.setToolTip("Abrir carpeta de instalación")
        self.btn_open_dir.setIcon(make_ui_icon("folder", "#0F172A", 13, stroke_width=1.8))
        self.btn_open_dir.setIconSize(QSize(13, 13))
        self.btn_open_dir.clicked.connect(self._open_install_root)
        footer_layout.addWidget(self.btn_open_dir)

        self.btn_uninstall = QPushButton("Desinstalar", footer)
        self.btn_uninstall.setObjectName("btn_danger_ghost")
        self.btn_uninstall.setIcon(make_ui_icon("trash", "#B91C1C", 13, stroke_width=1.8))
        self.btn_uninstall.setIconSize(QSize(13, 13))
        self.btn_uninstall.clicked.connect(self.start_uninstall)
        footer_layout.addWidget(self.btn_uninstall)

        footer_layout.addStretch()

        self.btn_close = QPushButton("Cerrar", footer)
        self.btn_close.clicked.connect(self.close)
        footer_layout.addWidget(self.btn_close)

        self.btn_install = QPushButton("Instalar Suite (5)", footer)
        self.btn_install.setObjectName("btn_primary")
        self.btn_install.setIcon(make_ui_icon("download", "#38BDF8", 14, stroke_width=2.0))
        self.btn_install.setIconSize(QSize(14, 14))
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
        self.btn_advanced.setIcon(make_ui_icon(ico_name, "#1E40AF", 12))
        avail = self._active_screen_geometry()
        if avail is not None:
            max_h = max(480, avail.height() - 56)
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
        self.lbl_selection_count.setText(f"{count} de {total} · Listos offline")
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
            installed = bool(st["installed"])
            self._installed_map[aid] = installed
            self._cards[aid].set_install_status(installed, st.get("version") or APP_VERSION)
        self._update_selection_summary()

    def _set_busy(self, busy: bool):
        self._busy = busy
        self.btn_install.setEnabled(not busy)
        self.btn_uninstall.setEnabled(not busy)
        self.btn_local_dir.setEnabled(not busy)
        self.chk_prepare_models.setEnabled(not busy)
        self.chk_desktop.setEnabled(not busy)
        self.progress_bar.setVisible(bool(busy))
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
