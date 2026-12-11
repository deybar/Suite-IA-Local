"""
Activos gráficos vectoriales 2x HiDPI (QPainter) para SuiteIALocal-Installer.
Sin dependencias externas ni emojis: logotipo oficial, iconografía minimalista y exportador .ico multi-resolución.
"""

import os
import struct
from PyQt6.QtCore import QBuffer, QIODevice, QPointF, QRectF, Qt
from PyQt6.QtGui import (
    QColor,
    QIcon,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRadialGradient,
)


def render_brand_logo_pixmap(size: int = 44, dpr: int = 2) -> QPixmap:
    """Renderiza el logotipo vectorial oficial de Suite IA Local: núcleo local + chispa IA sobre acuarela."""
    px = max(16, int(size)) * max(1, int(dpr))
    pm = QPixmap(px, px)
    pm.fill(Qt.GlobalColor.transparent)
    pm.setDevicePixelRatio(dpr)

    painter = QPainter(pm)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    scale = size / 44.0
    painter.scale(scale, scale)

    # Squircle base con degradado acuarela profundo + blooms luminosos
    rect = QRectF(1.0, 1.0, 42.0, 42.0)
    clip = QPainterPath()
    clip.addRoundedRect(rect, 10.5, 10.5)
    painter.save()
    painter.setClipPath(clip)

    base = QLinearGradient(0.0, 0.0, 44.0, 44.0)
    base.setColorAt(0.0, QColor("#1E1B4B"))
    base.setColorAt(0.55, QColor("#2563EB"))
    base.setColorAt(1.0, QColor("#06B6D4"))
    painter.fillRect(rect, base)

    bloom1 = QRadialGradient(QPointF(37.0, 8.0), 26.0)
    c_violet = QColor("#C084FC")
    c_violet.setAlpha(185)
    bloom1.setColorAt(0.0, c_violet)
    bloom1.setColorAt(1.0, QColor(192, 132, 252, 0))
    painter.fillRect(rect, bloom1)

    bloom2 = QRadialGradient(QPointF(8.0, 38.0), 24.0)
    c_cyan = QColor("#22D3EE")
    c_cyan.setAlpha(165)
    bloom2.setColorAt(0.0, c_cyan)
    bloom2.setColorAt(1.0, QColor(34, 211, 238, 0))
    painter.fillRect(rect, bloom2)
    painter.restore()

    # Marco del procesador local (cómputo privado en tu propio PC)
    core_pen = QPen(
        QColor("#FFFFFF"),
        2.0,
        Qt.PenStyle.SolidLine,
        Qt.PenCapStyle.RoundCap,
        Qt.PenJoinStyle.RoundJoin,
    )
    painter.setPen(core_pen)
    painter.setBrush(QColor(15, 23, 42, 48))
    painter.drawRoundedRect(QRectF(11.5, 11.5, 21.0, 21.0), 5.0, 5.0)

    # Pines de hardware en los 4 lados (simbolizando ejecución local on-device)
    pin_pen = QPen(QColor("#FFFFFF"), 1.9, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
    painter.setPen(pin_pen)
    for pos in (17.5, 26.5):
        painter.drawLine(QPointF(pos, 7.6), QPointF(pos, 11.2))
        painter.drawLine(QPointF(pos, 32.8), QPointF(pos, 36.4))
        painter.drawLine(QPointF(7.6, pos), QPointF(11.2, pos))
        painter.drawLine(QPointF(32.8, pos), QPointF(36.4, pos))

    # Estrella neuronal de 4 puntas (Inteligencia Artificial) centrada en el núcleo
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#FFFFFF"))
    spark = QPainterPath()
    spark.moveTo(22.0, 15.2)
    spark.quadTo(22.2, 21.4, 28.8, 22.0)
    spark.quadTo(22.2, 22.6, 22.0, 28.8)
    spark.quadTo(21.8, 22.6, 15.2, 22.0)
    spark.quadTo(21.8, 21.4, 22.0, 15.2)
    spark.closeSubpath()
    painter.drawPath(spark)

    # Dos micro-nodos de sinapsis diagonal
    painter.setBrush(QColor("#E0F2FE"))
    painter.drawEllipse(QPointF(27.6, 16.4), 1.35, 1.35)
    painter.drawEllipse(QPointF(16.4, 27.6), 1.35, 1.35)

    painter.end()
    return pm


def make_brand_icon() -> QIcon:
    """Construye un QIcon multi-resolución del logotipo de Suite IA Local."""
    icon = QIcon()
    for sz in (16, 24, 32, 48, 64):
        icon.addPixmap(render_brand_logo_pixmap(sz, dpr=1))
    return icon


def make_ui_icon(
    name: str,
    color: str = "#334155",
    size: int = 16,
    stroke_width: float = 1.75,
) -> QIcon:
    """Genera iconos vectoriales minimalistas en trazos a 2x DPI (estilo Lucide)."""
    dpr = 2
    px = max(12, int(size)) * dpr
    pm = QPixmap(px, px)
    pm.fill(Qt.GlobalColor.transparent)
    pm.setDevicePixelRatio(dpr)

    painter = QPainter(pm)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

    pen = QPen(QColor(color))
    pen.setWidthF(stroke_width)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.scale(size / 24.0, size / 24.0)

    if name == "shield_check":
        sh = QPainterPath()
        sh.moveTo(12.0, 3.0)
        sh.lineTo(19.5, 6.0)
        sh.lineTo(19.5, 12.2)
        sh.quadTo(19.5, 18.0, 12.0, 21.2)
        sh.quadTo(4.5, 18.0, 4.5, 12.2)
        sh.lineTo(4.5, 6.0)
        sh.closeSubpath()
        painter.drawPath(sh)
        chk = QPainterPath()
        chk.moveTo(9.0, 12.4)
        chk.lineTo(11.2, 14.6)
        chk.lineTo(15.6, 10.0)
        painter.drawPath(chk)

    elif name == "launcher":
        painter.drawRoundedRect(QRectF(4.0, 4.0, 6.5, 6.5), 1.6, 1.6)
        painter.drawRoundedRect(QRectF(13.5, 4.0, 6.5, 6.5), 1.6, 1.6)
        painter.drawRoundedRect(QRectF(4.0, 13.5, 6.5, 6.5), 1.6, 1.6)
        painter.drawRoundedRect(QRectF(13.5, 13.5, 6.5, 6.5), 1.6, 1.6)

    elif name == "meeting":
        painter.drawRoundedRect(QRectF(9.0, 3.0, 6.0, 10.5), 3.0, 3.0)
        arc = QPainterPath()
        arc.moveTo(5.8, 10.8)
        arc.arcTo(QRectF(5.8, 5.0, 12.4, 12.0), 180, 180)
        painter.drawPath(arc)
        painter.drawLine(QPointF(12.0, 17.0), QPointF(12.0, 20.8))
        painter.drawLine(QPointF(8.5, 20.8), QPointF(15.5, 20.8))

    elif name == "audio_translate":
        painter.drawLine(QPointF(4.5, 10.0), QPointF(4.5, 14.0))
        painter.drawLine(QPointF(8.2, 7.0), QPointF(8.2, 17.0))
        painter.drawLine(QPointF(12.0, 4.5), QPointF(12.0, 19.5))
        painter.drawLine(QPointF(15.8, 7.8), QPointF(15.8, 16.2))
        painter.drawLine(QPointF(19.5, 10.2), QPointF(19.5, 13.8))

    elif name == "text_translate":
        painter.drawLine(QPointF(4.0, 7.0), QPointF(12.5, 7.0))
        painter.drawLine(QPointF(8.2, 4.5), QPointF(8.2, 7.0))
        p1 = QPainterPath()
        p1.moveTo(11.0, 7.0)
        p1.quadTo(10.0, 12.5, 4.8, 15.2)
        painter.drawPath(p1)
        p2 = QPainterPath()
        p2.moveTo(6.2, 9.5)
        p2.quadTo(8.5, 13.0, 11.8, 15.0)
        painter.drawPath(p2)
        painter.drawLine(QPointF(13.8, 19.2), QPointF(16.8, 10.8))
        painter.drawLine(QPointF(16.8, 10.8), QPointF(19.8, 19.2))
        painter.drawLine(QPointF(14.8, 16.4), QPointF(18.8, 16.4))

    elif name == "viewer":
        p = QPainterPath()
        p.moveTo(6.0, 3.2)
        p.lineTo(14.0, 3.2)
        p.lineTo(18.8, 8.0)
        p.lineTo(18.8, 20.8)
        p.lineTo(6.0, 20.8)
        p.closeSubpath()
        painter.drawPath(p)
        painter.drawLine(QPointF(14.0, 3.2), QPointF(14.0, 8.0))
        painter.drawLine(QPointF(14.0, 8.0), QPointF(18.8, 8.0))
        tri = QPainterPath()
        tri.moveTo(10.2, 11.2)
        tri.lineTo(15.2, 14.2)
        tri.lineTo(10.2, 17.2)
        tri.closeSubpath()
        painter.drawPath(tri)

    elif name == "download":
        painter.drawLine(QPointF(12.0, 4.2), QPointF(12.0, 15.5))
        painter.drawLine(QPointF(7.8, 11.5), QPointF(12.0, 15.8))
        painter.drawLine(QPointF(16.2, 11.5), QPointF(12.0, 15.8))
        p = QPainterPath()
        p.moveTo(4.5, 16.0)
        p.lineTo(4.5, 19.5)
        p.lineTo(19.5, 19.5)
        p.lineTo(19.5, 16.0)
        painter.drawPath(p)

    elif name == "trash":
        painter.drawLine(QPointF(4.5, 6.5), QPointF(19.5, 6.5))
        painter.drawLine(QPointF(9.5, 4.0), QPointF(14.5, 4.0))
        p = QPainterPath()
        p.moveTo(6.5, 6.5)
        p.lineTo(7.4, 20.0)
        p.lineTo(16.6, 20.0)
        p.lineTo(17.5, 6.5)
        painter.drawPath(p)
        painter.drawLine(QPointF(10.2, 10.5), QPointF(10.2, 16.5))
        painter.drawLine(QPointF(13.8, 10.5), QPointF(13.8, 16.5))

    elif name == "folder":
        p = QPainterPath()
        p.moveTo(3.5, 6.5)
        p.lineTo(9.5, 6.5)
        p.lineTo(11.5, 9.0)
        p.lineTo(20.5, 9.0)
        p.lineTo(20.5, 19.0)
        p.lineTo(3.5, 19.0)
        p.closeSubpath()
        painter.drawPath(p)

    elif name == "external":
        p = QPainterPath()
        p.moveTo(14.0, 5.0)
        p.lineTo(19.0, 5.0)
        p.lineTo(19.0, 10.0)
        painter.drawPath(p)
        painter.drawLine(QPointF(10.5, 13.5), QPointF(19.0, 5.0))
        box = QPainterPath()
        box.moveTo(17.5, 13.5)
        box.lineTo(17.5, 19.0)
        box.lineTo(5.0, 19.0)
        box.lineTo(5.0, 6.5)
        box.lineTo(10.5, 6.5)
        painter.drawPath(box)

    elif name == "chevron_left":
        p = QPainterPath()
        p.moveTo(15.0, 6.0)
        p.lineTo(9.0, 12.0)
        p.lineTo(15.0, 18.0)
        painter.drawPath(p)

    elif name == "chevron_right":
        p = QPainterPath()
        p.moveTo(9.0, 6.0)
        p.lineTo(15.0, 12.0)
        p.lineTo(9.0, 18.0)
        painter.drawPath(p)

    elif name == "chevron_down":
        p = QPainterPath()
        p.moveTo(6.0, 9.0)
        p.lineTo(12.0, 15.0)
        p.lineTo(18.0, 9.0)
        painter.drawPath(p)

    elif name == "check":
        p = QPainterPath()
        p.moveTo(5.0, 12.5)
        p.lineTo(10.0, 17.5)
        p.lineTo(19.5, 6.8)
        painter.drawPath(p)

    elif name == "cpu":
        painter.drawRoundedRect(QRectF(6.5, 6.5, 11.0, 11.0), 2.0, 2.0)
        painter.drawRoundedRect(QRectF(9.8, 9.8, 4.4, 4.4), 1.0, 1.0)
        for pos in (9.5, 14.5):
            painter.drawLine(QPointF(pos, 3.8), QPointF(pos, 6.5))
            painter.drawLine(QPointF(pos, 17.5), QPointF(pos, 20.2))
            painter.drawLine(QPointF(3.8, pos), QPointF(6.5, pos))
            painter.drawLine(QPointF(17.5, pos), QPointF(20.2, pos))

    painter.end()
    return QIcon(pm)


def export_brand_ico(ico_path: str):
    """Exporta un archivo Windows .ico multi-resolución (PNG-in-ICO) del logotipo."""
    sizes = [16, 24, 32, 48, 64, 128, 256]
    png_blobs = []
    for sz in sizes:
        pm = render_brand_logo_pixmap(sz, dpr=1)
        buf = QBuffer()
        buf.open(QIODevice.OpenModeFlag.WriteOnly)
        pm.save(buf, "PNG")
        png_blobs.append((sz, bytes(buf.data())))
        buf.close()

    os.makedirs(os.path.dirname(os.path.abspath(ico_path)), exist_ok=True)
    header = struct.pack("<HHH", 0, 1, len(png_blobs))
    offset = 6 + 16 * len(png_blobs)
    entries = []
    for sz, data in png_blobs:
        dim = 0 if sz >= 256 else sz
        entries.append(struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(data), offset))
        offset += len(data)

    with open(ico_path, "wb") as fh:
        fh.write(header)
        for e in entries:
            fh.write(e)
        for _sz, data in png_blobs:
            fh.write(data)


if __name__ == "__main__":
    from PyQt6.QtWidgets import QApplication

    _app = QApplication.instance() or QApplication([])
    target = os.path.join(os.path.dirname(os.path.abspath(__file__)), "suite_ia_installer.ico")
    export_brand_ico(target)
    print(f"[OK] Generado {target} ({os.path.getsize(target)} bytes)")
