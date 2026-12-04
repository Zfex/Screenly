"""Programmatic HiDPI icon generation (no external image assets required)."""

from __future__ import annotations

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import (
    QColor,
    QIcon,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)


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

    # Background rounded tile with indigo-to-cyan gradient
    grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
    grad.setColorAt(0.0, QColor("#6366F1"))
    grad.setColorAt(1.0, QColor("#06B6D4"))

    bg_path = QPainterPath()
    bg_path.addRoundedRect(rect, radius, radius)
    painter.fillPath(bg_path, grad)

    # Viewfinder corner brackets (screenshot motif)
    pen_width = max(1.4, size * 0.085)
    pen = QPen(QColor("#FFFFFF"), pen_width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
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

    # Center timer/shutter dot
    center = QPointF(size / 2, size / 2)
    dot_r = size * 0.11
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#FFFFFF"))
    painter.drawEllipse(center, dot_r, dot_r)

    # Optional subtle notification dot if files are queued
    if badge_count > 0:
        badge_r = size * 0.17
        badge_center = QPointF(size - badge_r - size * 0.05, badge_r + size * 0.05)
        painter.setBrush(QColor("#F59E0B"))
        painter.setPen(QPen(QColor("#0F172A"), max(1.0, size * 0.05)))
        painter.drawEllipse(badge_center, badge_r, badge_r)

    painter.end()
    return pixmap
