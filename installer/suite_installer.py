"""
Instalador y Gestor Modular GUI para Suite IA Local (Windows — Acuarela Viva sin Bordes).
Permite instalar la Suite completa o componentes individuales sin permisos de Administrador,
presentando dinámicamente los beneficios de cada aplicación mediante un banner acuarela animado
y tarjetas interactivas sin bordes de alto contraste blanco/negro adaptadas al escritorio activo.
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

from installer_assets import make_brand_icon, make_ui_icon, render_brand_logo_pixmap
from installer_core import (
    APP_VERSION,
    SUITE_CATALOG,
    SuiteInstallerEngine,
    _CATALOG_BY_ID,
)

_CATALOG_ORDER: List[str] = [item["id"] for item in SUITE_CATALOG]


def _paint_watercolor_rect(
    painter: QPainter,
    rect: QRectF,
    radius: float,
    colors: List[str],
    vivid: bool = True,
    alpha_scale: float = 1.0,
    scrim_alpha: int = 72,
):
    """Pinta una superficie sin bordes con degradado base y manchas radiales tipo acuarela."""
    c0 = QColor(colors[0] if len(colors) > 0 else "#1D4ED8")
    c1 = QColor(colors[1] if len(colors) > 1 else "#0284C7")
    c2 = QColor(colors[2] if len(colors) > 2 else "#6366F1")

    clip = QPainterPath()
    clip.addRoundedRect(rect, radius, radius)

    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setClipPath(clip)

    w = max(1.0, rect.width())
    h = max(1.0, rect.height())

    if vivid:
        grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
        grad.setColorAt(0.0, c0)
        grad.setColorAt(0.55, c1)
        grad.setColorAt(1.0, c2)
        painter.fillRect(rect, grad)

        bloom1_c = c2.lighter(132)
        bloom1_c.setAlpha(min(255, int(175 * alpha_scale)))
        b1 = QRadialGradient(QPointF(rect.left() + w * 0.85, rect.top() + h * 0.16), max(w, h) * 0.62)
        b1.setColorAt(0.0, bloom1_c)
        b1.setColorAt(1.0, QColor(bloom1_c.red(), bloom1_c.green(), bloom1_c.blue(), 0))
        painter.fillRect(rect, b1)

        bloom2_c = c0.lighter(138)
        bloom2_c.setAlpha(min(255, int(145 * alpha_scale)))
        b2 = QRadialGradient(QPointF(rect.left() + w * 0.14, rect.top() + h * 0.90), max(w, h) * 0.56)
        b2.setColorAt(0.0, bloom2_c)
        b2.setColorAt(1.0, QColor(bloom2_c.red(), bloom2_c.green(), bloom2_c.blue(), 0))
        painter.fillRect(rect, b2)

        bloom3_c = QColor("#FFFFFF")
        bloom3_c.setAlpha(38)
        b3 = QRadialGradient(QPointF(rect.left() + w * 0.35, rect.top() + h * 0.10), max(w, h) * 0.45)
        b3.setColorAt(0.0, bloom3_c)
        b3.setColorAt(1.0, QColor(255, 255, 255, 0))
        painter.fillRect(rect, b3)

        if scrim_alpha > 0:
            painter.fillRect(rect, QColor(10, 15, 30, scrim_alpha))
    else:
        painter.fillRect(rect, QColor("#F6F9FE" if alpha_scale >= 1.15 else "#F1F5FB"))

        wash0 = QColor(c0)
        wash0.setAlpha(min(255, int(68 * alpha_scale)))
        g0 = QRadialGradient(QPointF(rect.left() + w * 0.12, rect.top() + h * 0.15), max(w, h) * 0.58)
        g0.setColorAt(0.0, wash0)
        g0.setColorAt(1.0, QColor(c0.red(), c0.green(), c0.blue(), 0))
        painter.fillRect(rect, g0)

        wash1 = QColor(c1)
        wash1.setAlpha(min(255, int(52 * alpha_scale)))
        g1 = QRadialGradient(QPointF(rect.left() + w * 0.56, rect.top() + h * 0.30), max(w, h) * 0.48)
        g1.setColorAt(0.0, wash1)
        g1.setColorAt(1.0, QColor(c1.red(), c1.green(), c1.blue(), 0))
        painter.fillRect(rect, g1)

        wash2 = QColor(c2)
        wash2.setAlpha(min(255, int(86 * alpha_scale)))
        g2 = QRadialGradient(QPointF(rect.left() + w * 0.88, rect.top() + h * 0.86), max(w, h) * 0.65)
        g2.setColorAt(0.0, wash2)
        g2.setColorAt(1.0, QColor(c2.red(), c2.green(), c2.blue(), 0))
        painter.fillRect(rect, g2)

    painter.restore()


class WatercolorCanvas(QWidget):
    """Lienzo base suave con aguadas radiales tipo acuarela para reducir fatiga visual."""

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(self.rect())
        w = max(1.0, rect.width())
        h = max(1.0, rect.height())

        painter.fillRect(rect, QColor("#E5ECF6"))

        washes = [
            (QPointF(w * 0.86, h * 0.24), max(w, h) * 0.55, QColor(56, 189, 248, 52)),
            (QPointF(w * 0.12, h * 0.72), max(w, h) * 0.60, QColor(129, 140, 248, 48)),
            (QPointF(w * 0.72, h * 0.88), max(w, h) * 0.50, QColor(45, 212, 191, 42)),
        ]
        for center, rad, color in washes:
            rg = QRadialGradient(center, rad)
            rg.setColorAt(0.0, color)
            rg.setColorAt(1.0, QColor(color.red(), color.green(), color.blue(), 0))
            painter.fillRect(rect, rg)

        painter.end()


class WatercolorHeaderBar(QFrame):
    """Encabezado oscuro obsidiana sin bordes con nebulosa sutil de acuarela."""

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(self.rect())
        w = max(1.0, rect.width())
        h = max(1.0, rect.height())

        painter.fillRect(rect, QColor("#0C1222"))

        nebulae = [
            (QPointF(w * 0.12, h * 0.45), w * 0.34, QColor(37, 99, 235, 118)),
            (QPointF(w * 0.58, h * 0.15), w * 0.30, QColor(6, 182, 212, 72)),
            (QPointF(w * 0.92, h * 0.70), w * 0.30, QColor(147, 51, 234, 82)),
        ]
        for center, rad, color in nebulae:
            rg = QRadialGradient(center, rad)
            rg.setColorAt(0.0, color)
            rg.setColorAt(1.0, QColor(color.red(), color.green(), color.blue(), 0))
            painter.fillRect(rect, rg)

        painter.end()


class VectorCheckBox(QCheckBox):
    """Checkbox vectorial de alto contraste B/N adaptable a tarjetas claras o vivas."""

    def __init__(self, text: str = "", parent=None):
        super().__init__(text, parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._hovered = False
        self._inverted = False
        self.setFont(QFont("Segoe UI", 9))

    def set_inverted(self, inverted: bool):
        if self._inverted != bool(inverted):
            self._inverted = bool(inverted)
            self.update()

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

        if self._inverted:
            if checked:
                fill = QColor("#FFFFFF" if enabled else "#CBD5E1")
                border = QColor("#FFFFFF" if enabled else "#CBD5E1")
                chk_color = QColor("#0F172A")
            else:
                fill = QColor(15, 23, 42, 100)
                border = QColor("#FFFFFF" if (self._hovered and enabled) else "#E2E8F0")
                chk_color = QColor("#0F172A")
            text_color = QColor("#FFFFFF")
        else:
            if checked:
                fill = QColor("#0F172A" if enabled else "#64748B")
                border = QColor("#0F172A" if enabled else "#64748B")
                chk_color = QColor("#FFFFFF")
            else:
                fill = QColor("#FFFFFF" if enabled else "#E2E8F0")
                border = QColor("#0F172A" if (self._hovered and enabled) else "#475569")
                chk_color = QColor("#FFFFFF")
            text_color = QColor("#0F172A" if enabled else "#64748B")

        painter.setBrush(fill)
        painter.setPen(QPen(border, 1.5))
        painter.drawRoundedRect(box_rect, 4.5, 4.5)

        if checked:
            chk_pen = QPen(
                chk_color,
                2.1,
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
            painter.setPen(text_color)
            painter.setFont(self.font())
            text_rect = QRectF(25.0, 0.0, max(0.0, self.width() - 27.0), float(self.height()))
            painter.drawText(
                text_rect,
                Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                txt,
            )

        painter.end()


class ShowcaseBannerWidget(QFrame):
    """Banner acuarela animado sin bordes que destaca las bondades de cada app."""

    app_navigated = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("showcase_banner")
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
                background-color: rgba(255, 255, 255, 0.18);
                border: none;
                border-radius: 6px;
                padding: 0px;
            }
            QPushButton#banner_nav_btn:hover {
                background-color: rgba(255, 255, 255, 0.34);
            }
        """)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(16, 11, 16, 11)
        outer.setSpacing(0)

        self._content_host = QWidget(self)
        self._content_host.setObjectName("banner_content_host")
        self._content_host.setStyleSheet("QWidget#banner_content_host { background: transparent; }")
        self._opacity_effect = QGraphicsOpacityEffect(self._content_host)
        self._opacity_effect.setOpacity(1.0)
        self._content_host.setGraphicsEffect(self._opacity_effect)

        self._fade_anim = QPropertyAnimation(self._opacity_effect, b"opacity", self)
        self._fade_anim.setDuration(220)
        self._fade_anim.setEasingCurve(QEasingCurve.Type.OutCubic)

        content_layout = QHBoxLayout(self._content_host)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(14)

        # Medallón lateral blanco sólido con icono negro de máximo contraste
        self.lbl_icon = QLabel(self._content_host)
        self.lbl_icon.setFixedSize(52, 52)
        self.lbl_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_icon.setStyleSheet(
            "background-color: #FFFFFF; border: none; border-radius: 14px;"
        )
        content_layout.addWidget(self.lbl_icon, 0, Qt.AlignmentFlag.AlignTop)

        right_col = QVBoxLayout()
        right_col.setContentsMargins(0, 0, 0, 0)
        right_col.setSpacing(5)

        top_row = QHBoxLayout()
        top_row.setSpacing(8)

        self.lbl_category = QLabel("", self._content_host)
        self.lbl_category.setStyleSheet(
            "color: #FFFFFF; background-color: rgba(15, 23, 42, 0.48); "
            "border: none; border-radius: 9px; "
            "padding: 2px 9px; font-size: 10px; font-weight: 700;"
        )
        top_row.addWidget(self.lbl_category)

        self.lbl_title = QLabel("", self._content_host)
        self.lbl_title.setStyleSheet(
            "font-size: 15.5px; font-weight: 700; color: #FFFFFF; background: transparent;"
        )
        top_row.addWidget(self.lbl_title)

        self.lbl_mode = QLabel("Destacado", self._content_host)
        top_row.addWidget(self.lbl_mode)

        top_row.addStretch()

        nav_row = QHBoxLayout()
        nav_row.setSpacing(4)

        self.btn_prev = QPushButton("", self._content_host)
        self.btn_prev.setObjectName("banner_nav_btn")
        self.btn_prev.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_prev.setFixedSize(24, 24)
        self.btn_prev.setIcon(make_ui_icon("chevron_left", "#FFFFFF", 13, stroke_width=2.1))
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
        self.btn_next.setIcon(make_ui_icon("chevron_right", "#FFFFFF", 13, stroke_width=2.1))
        self.btn_next.setIconSize(QSize(13, 13))
        self.btn_next.setToolTip("Siguiente aplicación")
        self.btn_next.clicked.connect(lambda: self._step(1))
        nav_row.addWidget(self.btn_next)

        top_row.addLayout(nav_row)
        right_col.addLayout(top_row)

        self.lbl_tagline = QLabel("", self._content_host)
        self.lbl_tagline.setStyleSheet(
            "font-size: 12px; color: #F1F5F9; background: transparent;"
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
                "font-size: 11px; font-weight: 600; color: #FFFFFF; background: transparent;"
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
        _paint_watercolor_rect(
            painter,
            QRectF(self.rect()),
            radius=15.0,
            colors=self._wc_colors,
            vivid=True,
            alpha_scale=1.05,
            scrim_alpha=68,
        )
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
        self._wc_colors = list(spec.get("wc_colors") or ["#1D4ED8", "#0284C7", "#6366F1"])

        self.lbl_icon.setPixmap(
            make_ui_icon(spec.get("icon_key", "launcher"), "#0F172A", 26, stroke_width=2.1).pixmap(26, 26)
        )

        self.lbl_category.setText(spec.get("category", "MÓDULO"))
        self.lbl_title.setText(spec["name"])

        if installing:
            self.lbl_mode.setText("Instalando ahora...")
            self.lbl_mode.setStyleSheet(
                "color: #0F172A; background-color: #FFFFFF; "
                "border: none; border-radius: 9px; "
                "padding: 2px 9px; font-size: 10px; font-weight: 700;"
            )
        else:
            self.lbl_mode.setText("Destacado")
            self.lbl_mode.setStyleSheet(
                "color: #FFFFFF; background-color: rgba(255, 255, 255, 0.22); "
                "border: none; border-radius: 9px; "
                "padding: 2px 9px; font-size: 10px; font-weight: 600;"
            )

        self.lbl_tagline.setText(spec.get("tagline", spec["description"]))

        highlights = list(spec.get("highlights") or [])
        check_pm = make_ui_icon("check", "#FFFFFF", 13, stroke_width=2.2).pixmap(13, 13)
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
                    "background-color: #FFFFFF; border: none; border-radius: 3px; padding: 0px;"
                )
            else:
                dot.setFixedSize(7, 7)
                dot.setStyleSheet(
                    "background-color: rgba(255, 255, 255, 0.40); border: none; border-radius: 3px; padding: 0px;"
                )

        self.update()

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
    """Tarjeta interactiva acuarela sin bordes con contraste estricto blanco/negro."""

    clicked = pyqtSignal(str)

    def __init__(self, spec: Dict, parent=None):
        super().__init__(parent)
        self.app_id: str = spec["id"]
        self.spec = spec
        self._wc_colors: List[str] = list(spec.get("wc_colors") or ["#1D4ED8", "#0284C7", "#6366F1"])
        self._selected = bool(spec.get("default_selected", True))
        self._spotlighted = False
        self._installed = False
        self._installed_version = ""
        self._hovered = False

        self.setObjectName("app_card")
        self.setStyleSheet("QFrame#app_card { background: transparent; border: none; }")
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(5)

        top_row = QHBoxLayout()
        top_row.setSpacing(8)

        self.checkbox = VectorCheckBox("", self)
        self.checkbox.setChecked(self._selected)
        top_row.addWidget(self.checkbox)

        self.icon_box = QLabel(self)
        self.icon_box.setFixedSize(32, 32)
        self.icon_box.setAlignment(Qt.AlignmentFlag.AlignCenter)
        top_row.addWidget(self.icon_box)

        self.lbl_name = QLabel(spec["name"], self)
        self.lbl_name.setWordWrap(True)
        top_row.addWidget(self.lbl_name, 1)

        self.lbl_view_pill = QLabel("En vista", self)
        self.lbl_view_pill.setStyleSheet(
            "background-color: #FFFFFF; color: #0F172A; "
            "border: none; border-radius: 9px; "
            "padding: 2px 8px; font-size: 10px; font-weight: 700;"
        )
        self.lbl_view_pill.setVisible(False)
        top_row.addWidget(self.lbl_view_pill)

        self.status_badge = QLabel("Disponible", self)
        self.status_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        top_row.addWidget(self.status_badge)

        self.btn_run = QPushButton("Abrir", self)
        self.btn_run.setObjectName("btn_card_run")
        self.btn_run.setIconSize(QSize(12, 12))
        top_row.addWidget(self.btn_run)

        layout.addLayout(top_row)

        self.lbl_desc = QLabel(spec["description"], self)
        self.lbl_desc.setWordWrap(True)
        layout.addWidget(self.lbl_desc)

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
        rect = QRectF(self.rect())
        if self._spotlighted:
            _paint_watercolor_rect(
                painter,
                rect,
                radius=14.0,
                colors=self._wc_colors,
                vivid=True,
                alpha_scale=1.08 if self._hovered else 1.0,
                scrim_alpha=64,
            )
        else:
            alpha_scale = 1.25 if self._hovered else (1.0 if self._selected else 0.72)
            _paint_watercolor_rect(
                painter,
                rect,
                radius=14.0,
                colors=self._wc_colors,
                vivid=False,
                alpha_scale=alpha_scale,
                scrim_alpha=0,
            )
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
        self.checkbox.set_inverted(self._spotlighted)
        self.lbl_view_pill.setVisible(self._spotlighted)

        if self._spotlighted:
            self.icon_box.setStyleSheet(
                "background-color: #FFFFFF; border: none; border-radius: 9px;"
            )
            self.icon_box.setPixmap(
                make_ui_icon(icon_key, "#0F172A", 17, stroke_width=2.0).pixmap(17, 17)
            )
            self.lbl_name.setStyleSheet(
                "font-size: 12.5px; font-weight: 700; color: #FFFFFF; background: transparent;"
            )
            self.lbl_desc.setStyleSheet(
                "font-size: 11px; color: #F1F5F9; background: transparent;"
            )
            if self._installed:
                self.status_badge.setText(f"Instalado · {self._installed_version}")
                self.status_badge.setStyleSheet(
                    "background-color: rgba(15, 23, 42, 0.50); color: #FFFFFF; "
                    "border: none; border-radius: 9px; "
                    "padding: 2px 8px; font-size: 10.5px; font-weight: 700;"
                )
            else:
                self.status_badge.setText("Disponible")
                self.status_badge.setStyleSheet(
                    "background-color: rgba(15, 23, 42, 0.40); color: #FFFFFF; "
                    "border: none; border-radius: 9px; "
                    "padding: 2px 8px; font-size: 10.5px; font-weight: 600;"
                )
            self.btn_run.setStyleSheet(
                "background-color: #FFFFFF; color: #0F172A; border: none; "
                "border-radius: 6px; padding: 3px 9px; font-size: 11px; font-weight: 700;"
            )
            self.btn_run.setIcon(make_ui_icon("external", "#0F172A", 12, stroke_width=2.0))
        else:
            self.icon_box.setStyleSheet(
                "background-color: #0F172A; border: none; border-radius: 9px;"
            )
            self.icon_box.setPixmap(
                make_ui_icon(icon_key, "#FFFFFF", 17, stroke_width=2.0).pixmap(17, 17)
            )
            self.lbl_name.setStyleSheet(
                "font-size: 12.5px; font-weight: 700; color: #0F172A; background: transparent;"
            )
            self.lbl_desc.setStyleSheet(
                "font-size: 11px; color: #1E293B; background: transparent;"
            )
            if self._installed:
                self.status_badge.setText(f"Instalado · {self._installed_version}")
                self.status_badge.setStyleSheet(
                    "background-color: #0F172A; color: #FFFFFF; "
                    "border: none; border-radius: 9px; "
                    "padding: 2px 8px; font-size: 10.5px; font-weight: 700;"
                )
            else:
                self.status_badge.setText("Disponible")
                self.status_badge.setStyleSheet(
                    "background-color: rgba(15, 23, 42, 0.08); color: #0F172A; "
                    "border: none; border-radius: 9px; "
                    "padding: 2px 8px; font-size: 10.5px; font-weight: 600;"
                )
            self.btn_run.setStyleSheet(
                "background-color: #0F172A; color: #FFFFFF; border: none; "
                "border-radius: 6px; padding: 3px 9px; font-size: 11px; font-weight: 600;"
            )
            self.btn_run.setIcon(make_ui_icon("external", "#FFFFFF", 12, stroke_width=2.0))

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
            self.resize(840, 650)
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
            QMainWindow {
                background-color: #E5ECF6;
            }
            QWidget#body_host, QWidget#grid_host, QWidget#adv_host {
                background: transparent;
                border: none;
            }
            QWidget {
                color: #0F172A;
                font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
            }
            QScrollBar:vertical {
                background: transparent;
                width: 6px;
                margin: 2px;
            }
            QScrollBar::handle:vertical {
                background: rgba(15, 23, 42, 0.25);
                border-radius: 3px;
                min-height: 24px;
            }
            QScrollBar::handle:vertical:hover {
                background: rgba(15, 23, 42, 0.45);
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
            QFrame#header_bar {
                background: transparent;
                border: none;
            }
            QFrame#footer_bar {
                background-color: rgba(226, 234, 244, 0.90);
                border: none;
            }
            QFrame#panel_card {
                background-color: rgba(255, 255, 255, 0.78);
                border: none;
                border-radius: 12px;
            }
            QFrame#trust_pill {
                background-color: rgba(255, 255, 255, 0.14);
                border: none;
                border-radius: 13px;
            }
            QFrame#segmented_group {
                background-color: rgba(15, 23, 42, 0.09);
                border: none;
                border-radius: 9px;
            }
            QPushButton {
                background-color: #FFFFFF;
                color: #0F172A;
                border: none;
                border-radius: 8px;
                padding: 6px 12px;
                font-size: 12px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #F1F5F9;
            }
            QPushButton:disabled {
                background-color: rgba(255, 255, 255, 0.48);
                color: #94A3B8;
            }
            QPushButton#seg_btn {
                background-color: transparent;
                color: #334155;
                border: none;
                border-radius: 7px;
                padding: 4px 12px;
                font-size: 11.5px;
                font-weight: 600;
            }
            QPushButton#seg_btn:checked {
                background-color: #0F172A;
                color: #FFFFFF;
            }
            QPushButton#seg_btn:hover:!checked {
                color: #0F172A;
            }
            QPushButton#btn_primary {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #1D4ED8, stop:0.55 #2563EB, stop:1 #7C3AED
                );
                color: #FFFFFF;
                border: none;
                border-radius: 8px;
                padding: 7px 17px;
                font-size: 12px;
                font-weight: 700;
            }
            QPushButton#btn_primary:hover {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #1E40AF, stop:0.55 #1D4ED8, stop:1 #6D28D9
                );
            }
            QPushButton#btn_primary:disabled {
                background: #94A3B8;
                color: #F8FAFC;
            }
            QPushButton#btn_danger_ghost {
                background-color: #FFFFFF;
                color: #B91C1C;
                border: none;
                border-radius: 8px;
                padding: 6px 12px;
                font-size: 12px;
                font-weight: 600;
            }
            QPushButton#btn_danger_ghost:hover {
                background-color: #FEE2E2;
            }
            QPushButton#btn_danger_ghost:disabled {
                color: #94A3B8;
                background-color: rgba(255, 255, 255, 0.48);
            }
            QPushButton#btn_link {
                background-color: transparent;
                color: #0F172A;
                border: none;
                padding: 2px 4px;
                font-size: 11px;
                font-weight: 700;
            }
            QPushButton#btn_link:hover {
                color: #2563EB;
                text-decoration: underline;
            }
            QProgressBar {
                background-color: rgba(15, 23, 42, 0.12);
                border: none;
                border-radius: 4px;
                height: 8px;
                text-align: center;
                color: transparent;
            }
            QProgressBar::chunk {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #06B6D4, stop:0.5 #2563EB, stop:1 #7C3AED
                );
                border-radius: 4px;
            }
            QPlainTextEdit {
                background-color: rgba(255, 255, 255, 0.85);
                color: #0F172A;
                border: none;
                border-radius: 8px;
                font-family: Consolas, monospace;
                font-size: 11px;
                padding: 6px;
            }
        """)

        central = WatercolorCanvas(self)
        central.setObjectName("central_host")
        self.setCentralWidget(central)
        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # ------------------------------------------------------------------
        # 1. HEADER ACUARELA OSCURO CON NUEVO LOGO DE IA LOCAL
        # ------------------------------------------------------------------
        header = WatercolorHeaderBar(central)
        header.setObjectName("header_bar")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(18, 10, 18, 10)
        header_layout.setSpacing(12)

        logo_lbl = QLabel(header)
        logo_lbl.setFixedSize(42, 42)
        logo_lbl.setPixmap(render_brand_logo_pixmap(42))
        logo_lbl.setStyleSheet("background: transparent;")
        header_layout.addWidget(logo_lbl)

        title_col = QVBoxLayout()
        title_col.setSpacing(1)
        lbl_brand = QLabel("Suite IA Local", header)
        lbl_brand.setStyleSheet(
            "font-size: 17px; font-weight: 700; color: #FFFFFF; background: transparent;"
        )
        title_col.addWidget(lbl_brand)

        lbl_sub = QLabel(f"Ecosistema de IA 100% en tu PC · Versión {APP_VERSION}", header)
        lbl_sub.setStyleSheet("font-size: 11.5px; color: #CBD5E1; background: transparent;")
        title_col.addWidget(lbl_sub)
        header_layout.addLayout(title_col)

        header_layout.addStretch()

        trust_pill = QFrame(header)
        trust_pill.setObjectName("trust_pill")
        trust_layout = QHBoxLayout(trust_pill)
        trust_layout.setContentsMargins(10, 4, 12, 4)
        trust_layout.setSpacing(6)

        trust_ico = QLabel(trust_pill)
        trust_ico.setPixmap(make_ui_icon("shield_check", "#FFFFFF", 14, stroke_width=2.0).pixmap(14, 14))
        trust_ico.setStyleSheet("background: transparent;")
        trust_layout.addWidget(trust_ico)

        trust_txt = QLabel("100% Local · Verificado SHA-256", trust_pill)
        trust_txt.setStyleSheet(
            "color: #FFFFFF; font-size: 11px; font-weight: 700; background: transparent;"
        )
        trust_layout.addWidget(trust_txt)
        header_layout.addWidget(trust_pill)

        root_layout.addWidget(header)

        # ------------------------------------------------------------------
        # 2. CUERPO PRINCIPAL CON BANNER ACUARELA + TARJETAS BENTO SIN BORDES
        # ------------------------------------------------------------------
        body = QWidget(central)
        body.setObjectName("body_host")
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(18, 11, 18, 8)
        body_layout.setSpacing(9)

        self.showcase_banner = ShowcaseBannerWidget(body)
        self.showcase_banner.app_navigated.connect(self._on_banner_navigated)
        body_layout.addWidget(self.showcase_banner)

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
        self.lbl_selection_count.setStyleSheet(
            "color: #0F172A; font-size: 11.5px; font-weight: 700; background: transparent;"
        )
        top_controls.addWidget(self.lbl_selection_count)
        body_layout.addLayout(top_controls)

        scroll = QScrollArea(body)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")

        grid_host = QWidget()
        grid_host.setObjectName("grid_host")
        bento_grid = QGridLayout(grid_host)
        bento_grid.setContentsMargins(0, 0, 4, 0)
        bento_grid.setHorizontalSpacing(9)
        bento_grid.setVerticalSpacing(7)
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

        # Panel de opciones sin bordes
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
        self.lbl_root.setStyleSheet("color: #334155; font-size: 11px; background: transparent;")
        meta_row.addWidget(self.lbl_root, 1)

        self.btn_advanced = QPushButton("Opciones avanzadas", opts_card)
        self.btn_advanced.setObjectName("btn_link")
        self.btn_advanced.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_advanced.setIcon(make_ui_icon("chevron_right", "#0F172A", 13))
        self.btn_advanced.setIconSize(QSize(13, 13))
        self.btn_advanced.clicked.connect(self._toggle_advanced_panel)
        meta_row.addWidget(self.btn_advanced)
        opts_layout.addLayout(meta_row)

        self.advanced_panel = QWidget(opts_card)
        self.advanced_panel.setObjectName("adv_host")
        adv_layout = QVBoxLayout(self.advanced_panel)
        adv_layout.setContentsMargins(0, 4, 0, 0)
        adv_layout.setSpacing(6)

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
        self.log_box.setMaximumHeight(76)
        adv_layout.addWidget(self.log_box)

        self.advanced_panel.hide()
        opts_layout.addWidget(self.advanced_panel)

        body_layout.addWidget(opts_card)

        status_col = QVBoxLayout()
        status_col.setSpacing(5)
        self.lbl_status = QLabel("Haz clic en cualquier tarjeta para explorar sus funciones.", body)
        self.lbl_status.setStyleSheet(
            "color: #0F172A; font-size: 11.5px; font-weight: 600; background: transparent;"
        )
        status_col.addWidget(self.lbl_status)

        self.progress_bar = QProgressBar(body)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setFixedHeight(8)
        status_col.addWidget(self.progress_bar)
        body_layout.addLayout(status_col)

        root_layout.addWidget(body, 1)

        # ------------------------------------------------------------------
        # 3. FOOTER SIN BORDES CON ACCIONES DE ALTO CONTRASTE
        # ------------------------------------------------------------------
        footer = QFrame(central)
        footer.setObjectName("footer_bar")
        footer_layout = QHBoxLayout(footer)
        footer_layout.setContentsMargins(18, 10, 18, 10)
        footer_layout.setSpacing(10)

        self.btn_open_dir = QPushButton("Carpeta de instalación", footer)
        self.btn_open_dir.setIcon(make_ui_icon("folder", "#0F172A", 14, stroke_width=1.9))
        self.btn_open_dir.setIconSize(QSize(14, 14))
        self.btn_open_dir.clicked.connect(self._open_install_root)
        footer_layout.addWidget(self.btn_open_dir)

        self.btn_uninstall = QPushButton("Desinstalar", footer)
        self.btn_uninstall.setObjectName("btn_danger_ghost")
        self.btn_uninstall.setIcon(make_ui_icon("trash", "#B91C1C", 14, stroke_width=1.9))
        self.btn_uninstall.setIconSize(QSize(14, 14))
        self.btn_uninstall.clicked.connect(self.start_uninstall)
        footer_layout.addWidget(self.btn_uninstall)

        footer_layout.addStretch()

        self.btn_close = QPushButton("Cerrar", footer)
        self.btn_close.clicked.connect(self.close)
        footer_layout.addWidget(self.btn_close)

        self.btn_install = QPushButton("Instalar Suite (5)", footer)
        self.btn_install.setObjectName("btn_primary")
        self.btn_install.setIcon(make_ui_icon("download", "#FFFFFF", 15, stroke_width=2.0))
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
        self.btn_advanced.setIcon(make_ui_icon(ico_name, "#0F172A", 13))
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
