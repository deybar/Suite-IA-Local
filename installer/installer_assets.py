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
    QPolygonF,
    QRadialGradient,
)


def render_brand_logo_pixmap(size: int = 44, dpr: int = 2) -> QPixmap:
    """Renderiza el logotipo oficial de Suite IA Local: 'El Núcleo Soberano'."""
    px = max(16, int(size)) * max(1, int(dpr))
    pm = QPixmap(px, px)
    pm.fill(Qt.GlobalColor.transparent)
    pm.setDevicePixelRatio(dpr)

    painter = QPainter(pm)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    scale = size / 48.0
    painter.scale(scale, scale)

    # Squircle contenedor en acuarela nocturna calibrada (#0B1120 -> #172554 -> #0E7490)
    rect = QRectF(2.0, 2.0, 44.0, 44.0)
    clip = QPainterPath()
    clip.addRoundedRect(rect, 11.5, 11.5)
    painter.save()
    painter.setClipPath(clip)

    base = QLinearGradient(2.0, 2.0, 46.0, 46.0)
    base.setColorAt(0.0, QColor("#0B1120"))
    base.setColorAt(0.52, QColor("#172554"))
    base.setColorAt(1.0, QColor("#0E7490"))
    painter.fillRect(rect, base)

    bloom1 = QRadialGradient(QPointF(38.0, 10.0), 26.0)
    c_sapphire = QColor("#60A5FA")
    c_sapphire.setAlpha(125)
    bloom1.setColorAt(0.0, c_sapphire)
    bloom1.setColorAt(1.0, QColor(96, 165, 250, 0))
    painter.fillRect(rect, bloom1)

    bloom2 = QRadialGradient(QPointF(10.0, 38.0), 25.0)
    c_cyan = QColor("#22D3EE")
    c_cyan.setAlpha(115)
    bloom2.setColorAt(0.0, c_cyan)
    bloom2.setColorAt(1.0, QColor(34, 211, 238, 0))
    painter.fillRect(rect, bloom2)
    painter.restore()

    # Borde interior sutil para definir silueta sobre cualquier barra de tareas
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.setPen(QPen(QColor(255, 255, 255, 42), 1.0))
    painter.drawRoundedRect(rect, 11.5, 11.5)

    # Anillo de Soberanía: 2 arcos simétricos protectores en blanco puro
    arc_rect = QRectF(10.5, 10.5, 27.0, 27.0)
    ring_pen = QPen(QColor("#FFFFFF"), 2.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
    painter.setPen(ring_pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)

    arc1 = QPainterPath()
    arc1.arcMoveTo(arc_rect, 35.0)
    arc1.arcTo(arc_rect, 35.0, 125.0)
    painter.drawPath(arc1)

    arc2 = QPainterPath()
    arc2.arcMoveTo(arc_rect, 215.0)
    arc2.arcTo(arc_rect, 215.0, 125.0)
    painter.drawPath(arc2)

    # Núcleo Prismático Central (dos facetas nítidas: #FFFFFF + #A5F3FC)
    painter.setPen(Qt.PenStyle.NoPen)
    left_facet = QPolygonF([
        QPointF(24.0, 16.8),
        QPointF(17.8, 24.0),
        QPointF(24.0, 31.2),
    ])
    painter.setBrush(QColor("#FFFFFF"))
    painter.drawPolygon(left_facet)

    right_facet = QPolygonF([
        QPointF(24.0, 16.8),
        QPointF(30.2, 24.0),
        QPointF(24.0, 31.2),
    ])
    painter.setBrush(QColor("#A5F3FC"))
    painter.drawPolygon(right_facet)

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


def make_duotone_app_icon(
    name: str,
    stroke_color: str = "#FFFFFF",
    accent_color: str = "#7DD3FC",
    size: int = 24,
    accent_alpha: int = 125,
) -> QIcon:
    """Genera iconos vectoriales duotono 2x DPI propios de cada módulo de Suite IA Local."""
    dpr = 2
    px = max(14, int(size)) * dpr
    pm = QPixmap(px, px)
    pm.fill(Qt.GlobalColor.transparent)
    pm.setDevicePixelRatio(dpr)

    painter = QPainter(pm)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.scale(size / 24.0, size / 24.0)

    fill_col = QColor(accent_color)
    fill_col.setAlpha(max(20, min(255, int(accent_alpha))))

    pen = QPen(QColor(stroke_color), 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)

    if name == "launcher":
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(fill_col)
        painter.drawRoundedRect(QRectF(4.0, 4.0, 6.8, 6.8), 1.8, 1.8)
        painter.drawRoundedRect(QRectF(13.2, 13.2, 6.8, 6.8), 1.8, 1.8)

        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(QRectF(4.0, 4.0, 6.8, 6.8), 1.8, 1.8)
        painter.drawRoundedRect(QRectF(13.2, 4.0, 6.8, 6.8), 1.8, 1.8)
        painter.drawRoundedRect(QRectF(4.0, 13.2, 6.8, 6.8), 1.8, 1.8)
        painter.drawRoundedRect(QRectF(13.2, 13.2, 6.8, 6.8), 1.8, 1.8)

    elif name == "meeting":
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(fill_col)
        painter.drawRoundedRect(QRectF(9.0, 3.2, 6.0, 10.4), 3.0, 3.0)

        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(QRectF(9.0, 3.2, 6.0, 10.4), 3.0, 3.0)
        arc = QPainterPath()
        arc.moveTo(5.8, 10.8)
        arc.arcTo(QRectF(5.8, 5.2, 12.4, 11.6), 180, 180)
        painter.drawPath(arc)
        painter.drawLine(QPointF(12.0, 16.8), QPointF(12.0, 20.6))
        painter.drawLine(QPointF(8.6, 20.6), QPointF(15.4, 20.6))

        wave_pen = QPen(fill_col, 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
        painter.setPen(wave_pen)
        w1 = QPainterPath()
        w1.arcMoveTo(QRectF(2.8, 4.5, 18.4, 11.0), 150)
        w1.arcTo(QRectF(2.8, 4.5, 18.4, 11.0), 150, 60)
        painter.drawPath(w1)

    elif name == "audio_translate":
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(fill_col)
        painter.drawRoundedRect(QRectF(9.2, 4.0, 5.6, 16.0), 2.8, 2.8)

        painter.setPen(pen)
        painter.drawLine(QPointF(4.4, 10.0), QPointF(4.4, 14.0))
        painter.drawLine(QPointF(8.2, 7.0), QPointF(8.2, 17.0))
        painter.drawLine(QPointF(12.0, 4.2), QPointF(12.0, 19.8))
        painter.drawLine(QPointF(15.8, 7.6), QPointF(15.8, 16.4))
        painter.drawLine(QPointF(19.6, 10.0), QPointF(19.6, 14.0))

    elif name == "text_translate":
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(fill_col)
        painter.drawRoundedRect(QRectF(3.2, 5.2, 10.4, 10.8), 2.5, 2.5)

        painter.setPen(pen)
        painter.drawLine(QPointF(4.6, 7.4), QPointF(12.2, 7.4))
        painter.drawLine(QPointF(8.4, 5.0), QPointF(8.4, 7.4))
        p1 = QPainterPath()
        p1.moveTo(10.8, 7.4)
        p1.quadTo(9.8, 12.6, 5.0, 14.8)
        painter.drawPath(p1)
        p2 = QPainterPath()
        p2.moveTo(6.4, 9.6)
        p2.quadTo(8.5, 12.8, 11.4, 14.6)
        painter.drawPath(p2)
        painter.drawLine(QPointF(13.8, 19.2), QPointF(16.8, 11.0))
        painter.drawLine(QPointF(16.8, 11.0), QPointF(19.8, 19.2))
        painter.drawLine(QPointF(14.8, 16.4), QPointF(18.8, 16.4))

    elif name == "viewer":
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(fill_col)
        tri = QPainterPath()
        tri.moveTo(10.2, 10.8)
        tri.lineTo(15.6, 14.0)
        tri.lineTo(10.2, 17.2)
        tri.closeSubpath()
        painter.drawPath(tri)

        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        doc = QPainterPath()
        doc.moveTo(5.8, 3.4)
        doc.lineTo(14.0, 3.4)
        doc.lineTo(18.6, 8.0)
        doc.lineTo(18.6, 20.6)
        doc.lineTo(5.8, 20.6)
        doc.closeSubpath()
        painter.drawPath(doc)
        painter.drawLine(QPointF(14.0, 3.4), QPointF(14.0, 8.0))
        painter.drawLine(QPointF(14.0, 8.0), QPointF(18.6, 8.0))
        painter.drawPath(tri)

    else:
        return make_ui_icon(name, stroke_color, size)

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
