"""Programmatic HiDPI app icon and unified 1.5px stroke UI line icon set."""

from __future__ import annotations

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import (
    QColor,
    QIcon,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)

# Steel blue accent shared across the brand mark and UI
ACCENT_STEEL_DARK = "#4A90D9"
ACCENT_STEEL_LIGHT = "#2563A8"


def create_app_icon(badge_count: int = 0) -> QIcon:
    """Render a crisp, multi-resolution vector tray/application icon."""
    icon = QIcon()
    for size in (16, 24, 32, 48, 64, 128):
        icon.addPixmap(_render_icon_pixmap(size, badge_count))
    return icon


def _render_icon_pixmap(size: int, badge_count: int = 0) -> QPixmap:
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

    margin = size * 0.08
    rect = QRectF(margin, margin, size - 2 * margin, size - 2 * margin)
    radius = size * 0.24

    # Flat graphite tile with a crisp subtle hairline border (no hue gradient)
    bg_path = QPainterPath()
    bg_path.addRoundedRect(rect, radius, radius)
    painter.fillPath(bg_path, QColor("#19191B"))

    border_w = max(1.0, size * 0.03)
    painter.setPen(QPen(QColor(237, 237, 237, 46), border_w))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawRoundedRect(rect.adjusted(border_w / 2, border_w / 2, -border_w / 2, -border_w / 2), radius, radius)

    # Viewfinder corner brackets (signature screenshot motif)
    pen_width = max(1.3, size * 0.08)
    pen = QPen(QColor("#EDEDED"), pen_width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)

    inset = size * 0.27
    arm = size * 0.16
    left = inset
    right = size - inset
    top = inset
    bottom = size - inset

    # Top-left bracket
    painter.drawLine(QPointF(left, top + arm), QPointF(left, top))
    painter.drawLine(QPointF(left, top), QPointF(left + arm, top))
    # Top-right bracket
    painter.drawLine(QPointF(right - arm, top), QPointF(right, top))
    painter.drawLine(QPointF(right, top), QPointF(right, top + arm))
    # Bottom-left bracket
    painter.drawLine(QPointF(left, bottom - arm), QPointF(left, bottom))
    painter.drawLine(QPointF(left, bottom), QPointF(left + arm, bottom))
    # Bottom-right bracket
    painter.drawLine(QPointF(right - arm, bottom), QPointF(right, bottom))
    painter.drawLine(QPointF(right, bottom), QPointF(right, bottom - arm))

    # Center shutter dot in steel blue accent
    center = QPointF(size / 2, size / 2)
    dot_r = size * 0.11
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(ACCENT_STEEL_DARK))
    painter.drawEllipse(center, dot_r, dot_r)

    # Subtle status indicator dot if files are queued
    if badge_count > 0:
        badge_r = size * 0.16
        badge_center = QPointF(size - badge_r - size * 0.04, badge_r + size * 0.04)
        painter.setBrush(QColor(ACCENT_STEEL_DARK))
        painter.setPen(QPen(QColor("#141415"), max(1.0, size * 0.06)))
        painter.drawEllipse(badge_center, badge_r, badge_r)

    painter.end()
    return pixmap


def create_ui_icon(name: str, color: str, size: int = 16) -> QIcon:
    """Render a crisp Lucide-style 1.5px stroke monochrome vector icon (2x HiDPI)."""
    dpr = 2
    px = size * dpr
    pixmap = QPixmap(px, px)
    pixmap.fill(Qt.GlobalColor.transparent)
    pixmap.setDevicePixelRatio(float(dpr))

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    # Draw in a normalized 16x16 coordinate space scaled to `size`
    scale = size / 16.0
    painter.scale(scale, scale)

    pen = QPen(
        QColor(color),
        1.5,
        Qt.PenStyle.SolidLine,
        Qt.PenCapStyle.RoundCap,
        Qt.PenJoinStyle.RoundJoin,
    )
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)

    if name == "sliders":
        # Three horizontal slider tracks with knobs
        painter.drawLine(QPointF(2.5, 4.0), QPointF(5.5, 4.0))
        painter.drawLine(QPointF(8.5, 4.0), QPointF(13.5, 4.0))
        painter.drawEllipse(QPointF(7.0, 4.0), 1.5, 1.5)

        painter.drawLine(QPointF(2.5, 8.0), QPointF(9.5, 8.0))
        painter.drawLine(QPointF(12.5, 8.0), QPointF(13.5, 8.0))
        painter.drawEllipse(QPointF(11.0, 8.0), 1.5, 1.5)

        painter.drawLine(QPointF(2.5, 12.0), QPointF(4.0, 12.0))
        painter.drawLine(QPointF(7.0, 12.0), QPointF(13.5, 12.0))
        painter.drawEllipse(QPointF(5.5, 12.0), 1.5, 1.5)

    elif name == "monitor":
        # Clean display frame + stand
        painter.drawRoundedRect(QRectF(2.0, 2.5, 12.0, 8.5), 1.5, 1.5)
        painter.drawLine(QPointF(6.0, 13.5), QPointF(10.0, 13.5))
        painter.drawLine(QPointF(8.0, 11.0), QPointF(8.0, 13.5))

    elif name == "clock":
        # Standard clock circle + hands
        painter.drawEllipse(QPointF(8.0, 8.0), 5.75, 5.75)
        painter.drawLine(QPointF(8.0, 4.75), QPointF(8.0, 8.0))
        painter.drawLine(QPointF(8.0, 8.0), QPointF(10.5, 9.5))

    elif name == "timer":
        # Stopwatch: top stem + circle + hand
        painter.drawLine(QPointF(6.5, 2.0), QPointF(9.5, 2.0))
        painter.drawLine(QPointF(8.0, 2.0), QPointF(8.0, 3.75))
        painter.drawEllipse(QPointF(8.0, 9.0), 5.0, 5.0)
        painter.drawLine(QPointF(8.0, 9.0), QPointF(10.2, 6.8))

    elif name == "keyboard":
        # Rounded keyframe + key dots + spacebar
        painter.drawRoundedRect(QRectF(1.75, 3.75, 12.5, 8.5), 1.8, 1.8)
        for x in (4.25, 6.75, 9.25, 11.75):
            painter.drawLine(QPointF(x, 6.5), QPointF(x + 0.01, 6.5))
        painter.drawLine(QPointF(5.0, 9.75), QPointF(11.0, 9.75))

    elif name == "scan_text":
        # Viewfinder brackets + text lines inside (fits Screenly signature!)
        painter.drawLine(QPointF(2.25, 5.0), QPointF(2.25, 2.75))
        painter.drawLine(QPointF(2.25, 2.75), QPointF(4.5, 2.75))
        painter.drawLine(QPointF(11.5, 2.75), QPointF(13.75, 2.75))
        painter.drawLine(QPointF(13.75, 2.75), QPointF(13.75, 5.0))
        painter.drawLine(QPointF(2.25, 11.0), QPointF(2.25, 13.25))
        painter.drawLine(QPointF(2.25, 13.25), QPointF(4.5, 13.25))
        painter.drawLine(QPointF(11.5, 13.25), QPointF(13.75, 13.25))
        painter.drawLine(QPointF(13.75, 13.25), QPointF(13.75, 11.0))
        painter.drawLine(QPointF(5.25, 6.5), QPointF(10.75, 6.5))
        painter.drawLine(QPointF(5.25, 9.5), QPointF(9.0, 9.5))

    elif name == "infinity":
        # Clean bookmark / keep-forever ribbon
        path = QPainterPath()
        path.moveTo(4.0, 2.5)
        path.lineTo(12.0, 2.5)
        path.lineTo(12.0, 13.5)
        path.lineTo(8.0, 10.75)
        path.lineTo(4.0, 13.5)
        path.closeSubpath()
        painter.drawPath(path)

    elif name == "trash":
        # Minimal trash bin
        painter.drawLine(QPointF(2.75, 4.5), QPointF(13.25, 4.5))
        painter.drawLine(QPointF(6.0, 2.5), QPointF(10.0, 2.5))
        painter.drawLine(QPointF(6.0, 2.5), QPointF(6.0, 4.5))
        painter.drawLine(QPointF(10.0, 2.5), QPointF(10.0, 4.5))
        painter.drawRoundedRect(QRectF(4.0, 4.5, 8.0, 9.25), 1.2, 1.2)
        painter.drawLine(QPointF(6.75, 7.25), QPointF(6.75, 11.0))
        painter.drawLine(QPointF(9.25, 7.25), QPointF(9.25, 11.0))

    elif name == "folder":
        # Clean folder outline
        path = QPainterPath()
        path.moveTo(2.0, 4.25)
        path.lineTo(2.0, 12.25)
        path.quadTo(2.0, 13.25, 3.0, 13.25)
        path.lineTo(13.0, 13.25)
        path.quadTo(14.0, 13.25, 14.0, 12.25)
        path.lineTo(14.0, 6.25)
        path.quadTo(14.0, 5.25, 13.0, 5.25)
        path.lineTo(8.0, 5.25)
        path.lineTo(6.6, 3.5)
        path.lineTo(3.0, 3.5)
        path.quadTo(2.0, 3.5, 2.0, 4.25)
        painter.drawPath(path)

    elif name == "refresh":
        # Circular arrow
        painter.drawArc(QRectF(2.75, 2.75, 10.5, 10.5), 40 * 16, 285 * 16)
        painter.drawLine(QPointF(12.25, 3.0), QPointF(12.5, 5.75))
        painter.drawLine(QPointF(12.5, 5.75), QPointF(9.75, 5.5))

    elif name == "check":
        painter.drawLine(QPointF(3.25, 8.5), QPointF(6.5, 11.75))
        painter.drawLine(QPointF(6.5, 11.75), QPointF(12.75, 4.5))

    elif name == "loader":
        # Subtle three-quarter arc
        painter.drawArc(QRectF(2.75, 2.75, 10.5, 10.5), 0, 260 * 16)

    elif name == "pin":
        # Minimalist pushpin angled cleanly
        painter.drawLine(QPointF(9.5, 2.25), QPointF(13.75, 6.5))
        painter.drawLine(QPointF(10.0, 2.75), QPointF(6.5, 6.25))
        painter.drawLine(QPointF(13.25, 6.0), QPointF(9.75, 9.5))
        painter.drawLine(QPointF(4.75, 6.0), QPointF(10.0, 11.25))
        painter.drawLine(QPointF(7.25, 8.75), QPointF(2.5, 13.5))

    elif name == "search":
        # Clean magnifying glass
        painter.drawEllipse(QPointF(7.25, 7.25), 4.5, 4.5)
        painter.drawLine(QPointF(10.6, 10.6), QPointF(13.5, 13.5))

    elif name == "close":
        painter.drawLine(QPointF(4.0, 4.0), QPointF(12.0, 12.0))
        painter.drawLine(QPointF(12.0, 4.0), QPointF(4.0, 12.0))

    elif name == "copy":
        painter.drawRoundedRect(QRectF(5.5, 5.5, 8.0, 8.0), 1.4, 1.4)
        path = QPainterPath()
        path.moveTo(4.0, 10.5)
        path.lineTo(3.5, 10.5)
        path.quadTo(2.5, 10.5, 2.5, 9.5)
        path.lineTo(2.5, 3.5)
        path.quadTo(2.5, 2.5, 3.5, 2.5)
        path.lineTo(9.5, 2.5)
        path.quadTo(10.5, 2.5, 10.5, 3.5)
        path.lineTo(10.5, 4.0)
        painter.drawPath(path)

    elif name == "layers":
        # Stacked frames icon for batch queue toggle
        p1 = QPainterPath()
        p1.moveTo(8.0, 2.5)
        p1.lineTo(13.5, 5.5)
        p1.lineTo(8.0, 8.5)
        p1.lineTo(2.5, 5.5)
        p1.closeSubpath()
        painter.drawPath(p1)
        painter.drawLine(QPointF(2.5, 8.75), QPointF(8.0, 11.75))
        painter.drawLine(QPointF(8.0, 11.75), QPointF(13.5, 8.75))
        painter.drawLine(QPointF(2.5, 11.5), QPointF(8.0, 14.0))
        painter.drawLine(QPointF(8.0, 14.0), QPointF(13.5, 11.5))

    painter.end()
    return QIcon(pixmap)
