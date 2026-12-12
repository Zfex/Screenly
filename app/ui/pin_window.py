"""Always-on-top floating pinned screenshot window (Pin to screen)."""

from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import QPoint, QRectF, QSize, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import (
    QAction,
    QColor,
    QCursor,
    QGuiApplication,
    QImageReader,
    QKeyEvent,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QWheelEvent,
)
from PyQt6.QtWidgets import (
    QApplication,
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QMenu,
    QPushButton,
    QWidget,
)

from app.i18n import tr
from app.ui.icons import create_ui_icon


class PinnedScreenshotWindow(QWidget):
    """
    Frameless always-on-top floating screenshot reference window.

    Controls:
    - Drag anywhere to move
    - Mouse wheel: zoom (25% .. 300%)
    - Ctrl + Mouse wheel: adjust opacity (30% .. 100%)
    - Double-click or Esc: close
    - Hover top-right toolbar: zoom reset, copy image, close
    """

    closed = pyqtSignal(object)

    _MARGIN = 12
    _RADIUS = 8
    _MIN_ZOOM = 0.25
    _MAX_ZOOM = 3.0

    def __init__(self, image_path: Path, language: str = "system", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._language = language
        self._source_path = Path(image_path)
        self._pixmap = self._load_pixmap(self._source_path)
        self._zoom = 1.0
        self._opacity = 1.0
        self._hovered = False
        self._drag_offset: QPoint | None = None

        self.setWindowTitle(tr("pin_title", self._language))
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        self.setMouseTracking(True)
        self.setToolTip(tr("pin_hint", self._language))

        self._build_toolbar()

        self._copy_reset_timer = QTimer(self)
        self._copy_reset_timer.setSingleShot(True)
        self._copy_reset_timer.timeout.connect(self._reset_copy_icon)

        # Pick initial zoom so large screenshots fit comfortably (<= 55% of cursor screen)
        screen = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
        if screen is not None and not self._pixmap.isNull():
            avail = screen.availableGeometry()
            max_w = max(240, int(avail.width() * 0.55))
            max_h = max(180, int(avail.height() * 0.55))
            scale_w = max_w / max(1, self._pixmap.width())
            scale_h = max_h / max(1, self._pixmap.height())
            self._zoom = min(1.0, max(self._MIN_ZOOM, min(scale_w, scale_h)))

        self._apply_geometry(keep_center=False)
        self._position_near_cursor(screen)

    @property
    def is_valid(self) -> bool:
        return not self._pixmap.isNull()

    def set_language(self, language: str) -> None:
        self._language = language
        self.setWindowTitle(tr("pin_title", self._language))
        self.setToolTip(tr("pin_hint", self._language))
        self._btn_zoom.setToolTip(tr("pin_reset_zoom", self._language))
        self._btn_copy.setToolTip(tr("pin_copy", self._language))
        self._btn_close.setToolTip(tr("pin_close", self._language))

    @staticmethod
    def _load_pixmap(path: Path) -> QPixmap:
        reader = QImageReader(str(path))
        reader.setAutoTransform(True)
        image = reader.read()
        return QPixmap.fromImage(image) if not image.isNull() else QPixmap()

    def _build_toolbar(self) -> None:
        self._toolbar = QFrame(self)
        self._toolbar.setObjectName("PinToolbar")
        self._toolbar.setStyleSheet(
            """
            QFrame#PinToolbar {
                background-color: rgba(20, 20, 22, 224);
                border: 1px solid rgba(237, 237, 237, 28);
                border-radius: 6px;
            }
            QPushButton {
                background-color: transparent;
                color: #EDEDED;
                border: none;
                border-radius: 4px;
                padding: 4px 6px;
                font-family: "Cascadia Mono", "Consolas", monospace;
                font-size: 11px;
                font-weight: 500;
            }
            QPushButton:hover {
                background-color: rgba(237, 237, 237, 24);
            }
            """
        )

        shadow = QGraphicsDropShadowEffect(self._toolbar)
        shadow.setBlurRadius(12)
        shadow.setOffset(0, 2)
        shadow.setColor(QColor(0, 0, 0, 90))
        self._toolbar.setGraphicsEffect(shadow)

        bar = QHBoxLayout(self._toolbar)
        bar.setContentsMargins(4, 4, 4, 4)
        bar.setSpacing(2)

        self._btn_zoom = QPushButton("100%", self._toolbar)
        self._btn_zoom.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_zoom.setToolTip(tr("pin_reset_zoom", self._language))
        self._btn_zoom.clicked.connect(self._reset_zoom)

        self._btn_copy = QPushButton(self._toolbar)
        self._btn_copy.setIcon(create_ui_icon("copy", "#EDEDED", 14))
        self._btn_copy.setIconSize(QSize(14, 14))
        self._btn_copy.setFixedSize(24, 24)
        self._btn_copy.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_copy.setToolTip(tr("pin_copy", self._language))
        self._btn_copy.clicked.connect(self._copy_image)

        self._btn_close = QPushButton(self._toolbar)
        self._btn_close.setIcon(create_ui_icon("close", "#EDEDED", 14))
        self._btn_close.setIconSize(QSize(14, 14))
        self._btn_close.setFixedSize(24, 24)
        self._btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_close.setToolTip(tr("pin_close", self._language))
        self._btn_close.clicked.connect(self.close)

        bar.addWidget(self._btn_zoom)
        bar.addWidget(self._btn_copy)
        bar.addWidget(self._btn_close)
        self._toolbar.adjustSize()
        self._toolbar.hide()

    def _position_near_cursor(self, screen) -> None:
        if screen is None:
            return
        avail = screen.availableGeometry()
        x = avail.left() + (avail.width() - self.width()) // 2
        y = avail.top() + (avail.height() - self.height()) // 2
        self.move(max(avail.left(), x), max(avail.top(), y))

    def _apply_geometry(self, keep_center: bool = True) -> None:
        if self._pixmap.isNull():
            img_w, img_h = 320, 200
        else:
            img_w = max(120, int(round(self._pixmap.width() * self._zoom)))
            img_h = max(80, int(round(self._pixmap.height() * self._zoom)))

        new_w = img_w + 2 * self._MARGIN
        new_h = img_h + 2 * self._MARGIN
        old_center = self.frameGeometry().center() if keep_center else None

        self.setFixedSize(new_w, new_h)
        if old_center is not None:
            self.move(old_center.x() - new_w // 2, old_center.y() - new_h // 2)

        self._btn_zoom.setText(f"{int(round(self._zoom * 100))}%")
        self._toolbar.adjustSize()
        self._position_toolbar()
        self.update()

    def _position_toolbar(self) -> None:
        x = self.width() - self._MARGIN - self._toolbar.width() - 8
        y = self._MARGIN + 8
        self._toolbar.move(max(self._MARGIN + 4, x), y)

    def _reset_zoom(self) -> None:
        self._zoom = 1.0
        self._apply_geometry(keep_center=True)

    def _set_opacity(self, value: float) -> None:
        self._opacity = max(0.30, min(1.0, value))
        self.setWindowOpacity(self._opacity)

    def _copy_image(self) -> None:
        clipboard = QApplication.clipboard()
        if clipboard is not None and not self._pixmap.isNull():
            clipboard.setPixmap(self._pixmap)
            self._btn_copy.setIcon(create_ui_icon("check", "#4CC38A", 14))
            self._copy_reset_timer.start(1400)

    def _reset_copy_icon(self) -> None:
        self._btn_copy.setIcon(create_ui_icon("copy", "#EDEDED", 14))

    # --- Painting & input events ---

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        content = QRectF(
            self._MARGIN,
            self._MARGIN,
            self.width() - 2 * self._MARGIN,
            self.height() - 2 * self._MARGIN,
        )

        # Soft neutral drop shadow behind frame
        for spread, alpha in ((6, 16), (3, 28), (1, 44)):
            shadow_rect = content.adjusted(-spread, -spread + 2, spread, spread + 2)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(0, 0, 0, alpha))
            painter.drawRoundedRect(shadow_rect, self._RADIUS + spread * 0.5, self._RADIUS + spread * 0.5)

        clip = QPainterPath()
        clip.addRoundedRect(content, self._RADIUS, self._RADIUS)
        painter.save()
        painter.setClipPath(clip)
        painter.fillRect(content, QColor("#0F0F10"))

        if not self._pixmap.isNull():
            dpr = self.devicePixelRatioF()
            target_w = max(1, int(content.width() * dpr))
            target_h = max(1, int(content.height() * dpr))
            scaled = self._pixmap.scaled(
                target_w,
                target_h,
                Qt.AspectRatioMode.IgnoreAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            scaled.setDevicePixelRatio(dpr)
            painter.drawPixmap(QPoint(int(content.left()), int(content.top())), scaled)
        painter.restore()

        # Crisp 1px hairline border (steel blue on hover, quiet neutral at rest)
        border_color = QColor("#4A90D9") if self._hovered else QColor(237, 237, 237, 48)
        painter.setPen(QPen(border_color, 1.0))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(content.adjusted(0.5, 0.5, -0.5, -0.5), self._RADIUS, self._RADIUS)
        painter.end()

    def enterEvent(self, event) -> None:  # noqa: N802
        self._hovered = True
        self._position_toolbar()
        self._toolbar.show()
        self._toolbar.raise_()
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802
        self._hovered = False
        self._toolbar.hide()
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if self._drag_offset is not None and (event.buttons() & Qt.MouseButton.LeftButton):
            self.move(event.globalPosition().toPoint() - self._drag_offset)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_offset = None
            self.setCursor(Qt.CursorShape.ArrowCursor)
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self.close()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)

    def wheelEvent(self, event: QWheelEvent) -> None:  # noqa: N802
        delta = event.angleDelta().y()
        if delta == 0:
            return
        step = 1 if delta > 0 else -1
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            self._set_opacity(self._opacity + step * 0.10)
        else:
            factor = 1.10 if step > 0 else (1.0 / 1.10)
            self._zoom = max(self._MIN_ZOOM, min(self._MAX_ZOOM, self._zoom * factor))
            self._apply_geometry(keep_center=True)
        event.accept()

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        if event.key() == Qt.Key.Key_Escape:
            self.close()
            event.accept()
            return
        if event.key() == Qt.Key.Key_C and (event.modifiers() & Qt.KeyboardModifier.ControlModifier):
            self._copy_image()
            event.accept()
            return
        super().keyPressEvent(event)

    def contextMenuEvent(self, event) -> None:  # noqa: N802
        menu = QMenu(self)

        act_copy = QAction(tr("pin_copy", self._language), menu)
        act_copy.triggered.connect(self._copy_image)
        menu.addAction(act_copy)

        act_reset = QAction(tr("pin_reset_zoom", self._language), menu)
        act_reset.triggered.connect(self._reset_zoom)
        menu.addAction(act_reset)

        op_menu = menu.addMenu(tr("pin_opacity", self._language))
        for pct in (100, 80, 60, 40):
            act_op = QAction(f"{pct}%", op_menu)
            act_op.setCheckable(True)
            act_op.setChecked(abs(self._opacity * 100 - pct) < 6)
            act_op.triggered.connect(lambda _=False, v=pct / 100.0: self._set_opacity(v))
            op_menu.addAction(act_op)

        menu.addSeparator()
        act_close = QAction(tr("pin_close", self._language), menu)
        act_close.triggered.connect(self.close)
        menu.addAction(act_close)

        menu.exec(event.globalPos())

    def closeEvent(self, event) -> None:  # noqa: N802
        self._copy_reset_timer.stop()
        self.closed.emit(self)
        super().closeEvent(event)
