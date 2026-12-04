"""Frameless, rounded, non-focus-stealing floating popup for new screenshots.

Features:
- Hover pause for countdown
- Inline quick rename when choosing "Навсегда"
- Offline OCR "Текст" button with clipboard copy
- Configurable TTL presets, screen corner, and dark/light/system themes
- Keyboard shortcuts (1, 2, 3, Del, C, Esc)
"""

from __future__ import annotations

import logging
import math
import re
from pathlib import Path

from PyQt6.QtCore import (
    QEasingCurve,
    QParallelAnimationGroup,
    QPoint,
    QPropertyAnimation,
    QRectF,
    Qt,
    QThread,
    QTimer,
    QUrl,
    pyqtSignal,
)
from PyQt6.QtGui import (
    QColor,
    QDesktopServices,
    QFontMetrics,
    QGuiApplication,
    QImageReader,
    QKeyEvent,
    QPainter,
    QPainterPath,
    QPixmap,
)
from PyQt6.QtWidgets import (
    QApplication,
    QFrame,
    QGraphicsDropShadowEffect,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.config import AppConfig
from app.ocr import OcrResult, extract_text_from_image
from app.ui.styles import get_popup_stylesheet

logger = logging.getLogger(__name__)

_INVALID_FILENAME_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def sanitize_filename_stem(raw_name: str) -> str:
    """Clean a user-provided filename stem from OS-forbidden characters."""
    cleaned = _INVALID_FILENAME_CHARS.sub("_", raw_name).strip().strip(".")
    return cleaned


class _OcrWorker(QThread):
    """Runs offline OCR in a background thread so the popup UI stays responsive."""

    finished_result = pyqtSignal(str, object)  # (path_str, OcrResult)

    def __init__(self, image_path: Path, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._path = image_path

    def run(self) -> None:
        result = extract_text_from_image(self._path)
        self.finished_result.emit(str(self._path), result)


class RoundedPreviewLabel(QLabel):
    """Displays a scaled screenshot thumbnail clipped smoothly to rounded corners."""

    clicked = pyqtSignal()

    def __init__(self, radius: int = 10, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._radius = radius
        self._source_pixmap: QPixmap | None = None
        self.setFixedSize(324, 168)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("Нажмите, чтобы открыть скриншот")

    def set_screenshot(self, path: Path) -> None:
        reader = QImageReader(str(path))
        reader.setAutoTransform(True)
        image = reader.read()
        if not image.isNull():
            self._source_pixmap = QPixmap.fromImage(image)
        else:
            self._source_pixmap = None
        self.update()

    def clear_screenshot(self) -> None:
        """Release decoded screenshot pixmap from memory when popup hides."""
        self._source_pixmap = None
        self.update()

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        rect = QRectF(self.rect())
        clip = QPainterPath()
        clip.addRoundedRect(rect, self._radius, self._radius)
        painter.setClipPath(clip)

        painter.fillRect(rect, QColor(12, 14, 20, 230))

        if self._source_pixmap is not None and not self._source_pixmap.isNull():
            dpr = self.devicePixelRatioF()
            target_w = int(self.width() * dpr)
            target_h = int(self.height() * dpr)
            scaled = self._source_pixmap.scaled(
                target_w,
                target_h,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            scaled.setDevicePixelRatio(dpr)
            draw_w = scaled.width() / dpr
            draw_h = scaled.height() / dpr
            x = (self.width() - draw_w) / 2.0
            y = (self.height() - draw_h) / 2.0
            painter.drawPixmap(QPoint(int(x), int(y)), scaled)
        else:
            painter.setPen(QColor("#94A3B8"))
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, "Предпросмотр недоступен")

        painter.setClipping(False)
        painter.setPen(QColor(255, 255, 255, 26))
        painter.drawRoundedRect(rect.adjusted(0.5, 0.5, -0.5, -0.5), self._radius, self._radius)
        painter.end()


class ScreenshotPopupWidget(QWidget):
    """
    Floating corner widget showing a screenshot preview, OCR button,
    hover-pausable countdown, configurable TTL presets, and inline quick rename.

    Signals:
        decision_made(str, str): (file_path, action) where action is one of:
            "preset_0", "preset_1", "auto_default", "forever", "delete_now".
        rename_and_keep_requested(str, str): (file_path, new_stem).
        popup_closed(): emitted after hide animation completes.
    """

    decision_made = pyqtSignal(str, str)
    rename_and_keep_requested = pyqtSignal(str, str)
    popup_closed = pyqtSignal()

    _SHADOW_MARGIN = 16
    _SCREEN_MARGIN = 18
    _SLIDE_OFFSET = 22
    _TICK_MS = 50

    def __init__(self, config: AppConfig, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._config = config
        self._auto_dismiss_ms = max(3, config.auto_dismiss_seconds) * 1000
        self._remaining_ms = self._auto_dismiss_ms
        self._current_path: Path | None = None
        self._decision_locked = False
        self._hovered = False
        self._rename_mode = False
        self._ocr_busy = False
        self._ocr_worker: _OcrWorker | None = None
        self._anim_group: QParallelAnimationGroup | None = None

        self._setup_window_flags(accept_focus=False)
        self._build_ui()
        self.apply_config(config)

        self._countdown_timer = QTimer(self)
        self._countdown_timer.setInterval(self._TICK_MS)
        self._countdown_timer.timeout.connect(self._on_countdown_tick)

        self._ocr_reset_timer = QTimer(self)
        self._ocr_reset_timer.setSingleShot(True)
        self._ocr_reset_timer.timeout.connect(self._reset_ocr_button)

    def _setup_window_flags(self, accept_focus: bool) -> None:
        flags = (
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        if not accept_focus:
            flags |= Qt.WindowType.WindowDoesNotAcceptFocus
        self.setWindowFlags(flags)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, not accept_focus)

    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(
            self._SHADOW_MARGIN,
            self._SHADOW_MARGIN,
            self._SHADOW_MARGIN,
            self._SHADOW_MARGIN,
        )

        self._card = QFrame(self)
        self._card.setObjectName("PopupCard")

        shadow = QGraphicsDropShadowEffect(self._card)
        shadow.setBlurRadius(28)
        shadow.setOffset(0, 8)
        shadow.setColor(QColor(0, 0, 0, 145))
        self._card.setGraphicsEffect(shadow)

        card_layout = QVBoxLayout(self._card)
        card_layout.setContentsMargins(14, 12, 14, 14)
        card_layout.setSpacing(10)

        # Header row: filename + OCR button + optional queue badge
        header_row = QHBoxLayout()
        header_row.setSpacing(6)

        title_col = QVBoxLayout()
        title_col.setSpacing(2)

        self._title_label = QLabel("Новый скриншот")
        self._title_label.setObjectName("TitleLabel")

        self._subtitle_label = QLabel("")
        self._subtitle_label.setObjectName("SubtitleLabel")

        title_col.addWidget(self._title_label)
        title_col.addWidget(self._subtitle_label)
        header_row.addLayout(title_col, stretch=1)

        self._btn_ocr = QPushButton("📝 Текст", self._card)
        self._btn_ocr.setObjectName("BtnOcr")
        self._btn_ocr.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._btn_ocr.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_ocr.setToolTip("Распознать текст со скриншота и скопировать в буфер (Alt+C / C)")
        self._btn_ocr.clicked.connect(self.trigger_ocr)
        header_row.addWidget(self._btn_ocr, alignment=Qt.AlignmentFlag.AlignTop)

        self._queue_badge = QLabel("")
        self._queue_badge.setObjectName("QueueBadge")
        self._queue_badge.hide()
        header_row.addWidget(self._queue_badge, alignment=Qt.AlignmentFlag.AlignTop)

        card_layout.addLayout(header_row)

        # Preview image
        self._preview = RoundedPreviewLabel(radius=10, parent=self._card)
        self._preview.clicked.connect(self._open_current_preview)
        card_layout.addWidget(self._preview, alignment=Qt.AlignmentFlag.AlignCenter)

        # Slim countdown progress bar
        self._progress = QProgressBar(self._card)
        self._progress.setObjectName("CountdownBar")
        self._progress.setTextVisible(False)
        self._progress.setRange(0, self._auto_dismiss_ms)
        self._progress.setValue(self._auto_dismiss_ms)
        card_layout.addWidget(self._progress)

        # Inline Quick Rename panel (shown when user clicks "Навсегда")
        self._rename_panel = QFrame(self._card)
        self._rename_panel.setObjectName("RenamePanel")
        rename_layout = QVBoxLayout(self._rename_panel)
        rename_layout.setContentsMargins(10, 8, 10, 8)
        rename_layout.setSpacing(6)

        rename_hint = QLabel("Сохранить навсегда — быстрое переименование / тег:")
        rename_hint.setObjectName("RenameHint")
        rename_layout.addWidget(rename_hint)

        input_row = QHBoxLayout()
        input_row.setSpacing(4)
        self._rename_input = QLineEdit(self._rename_panel)
        self._rename_input.setObjectName("RenameInput")
        self._rename_input.setPlaceholderText("например, чек_доставка")
        self._rename_input.returnPressed.connect(self._confirm_rename)

        self._rename_ext_label = QLabel(".png", self._rename_panel)
        self._rename_ext_label.setObjectName("RenameExtLabel")

        input_row.addWidget(self._rename_input, stretch=1)
        input_row.addWidget(self._rename_ext_label)
        rename_layout.addLayout(input_row)

        rename_btns = QHBoxLayout()
        rename_btns.setSpacing(6)
        btn_save = QPushButton("✓ Сохранить (Enter)", self._rename_panel)
        btn_save.setObjectName("BtnRenameSave")
        btn_save.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_save.clicked.connect(self._confirm_rename)

        btn_skip = QPushButton("Оставить имя (Esc)", self._rename_panel)
        btn_skip.setObjectName("BtnRenameSkip")
        btn_skip.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_skip.clicked.connect(self._skip_rename_keep_forever)

        rename_btns.addWidget(btn_save, stretch=1)
        rename_btns.addWidget(btn_skip)
        rename_layout.addLayout(rename_btns)

        self._rename_panel.hide()
        card_layout.addWidget(self._rename_panel)

        # 2x2 action buttons grid
        self._actions_container = QWidget(self._card)
        btn_grid = QGridLayout(self._actions_container)
        btn_grid.setContentsMargins(0, 0, 0, 0)
        btn_grid.setSpacing(8)

        self._btn_preset_0 = self._make_button("⏱  15 мин", "BtnPreset0", lambda: self.trigger_preset(0))
        self._btn_preset_1 = self._make_button("🕐  24 часа", "BtnPreset1", lambda: self.trigger_preset(1))
        self._btn_forever = self._make_button("∞  Навсегда", "BtnForever", self.trigger_forever)
        self._btn_delete = self._make_button("🗑  Удалить сейчас", "BtnDelete", self.trigger_delete)

        btn_grid.addWidget(self._btn_preset_0, 0, 0)
        btn_grid.addWidget(self._btn_preset_1, 0, 1)
        btn_grid.addWidget(self._btn_forever, 1, 0)
        btn_grid.addWidget(self._btn_delete, 1, 1)
        card_layout.addWidget(self._actions_container)

        outer.addWidget(self._card)
        self._sync_size()

    def _make_button(self, text: str, obj_name: str, slot) -> QPushButton:
        btn = QPushButton(text, self._card)
        btn.setObjectName(obj_name)
        btn.setProperty("class", "ActionBtn")
        btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.clicked.connect(slot)
        return btn

    def _sync_size(self) -> None:
        self._card.adjustSize()
        self.setFixedSize(self.sizeHint())

    def apply_config(self, config: AppConfig) -> None:
        """Apply updated theme, TTL presets, corner, hover pause, and dismiss duration."""
        self._config = config
        self._auto_dismiss_ms = max(3, config.auto_dismiss_seconds) * 1000

        p0 = config.ttl_presets[0]
        p1 = config.ttl_presets[1]
        self._btn_preset_0.setText(f"⏱  {p0.label}")
        self._btn_preset_1.setText(f"🕐  {p1.label}")

        self._btn_preset_0.setProperty("defaultPreset", config.default_preset_index == 0)
        self._btn_preset_1.setProperty("defaultPreset", config.default_preset_index == 1)

        hk_hint = config.hotkeys_enabled
        self._btn_preset_0.setToolTip(f"Удалить через {p0.label}" + (" (Alt+1 / 1)" if hk_hint else ""))
        self._btn_preset_1.setToolTip(f"Удалить через {p1.label}" + (" (Alt+2 / 2)" if hk_hint else ""))
        self._btn_forever.setToolTip(
            "Оставить навсегда с быстрым переименованием" + (" (Alt+3 / 3)" if hk_hint else "")
        )
        self._btn_delete.setToolTip(
            "Удалить файл в корзину сейчас" + (" (Alt+Del / Del)" if hk_hint else "")
        )

        self.setStyleSheet(get_popup_stylesheet(config.theme))
        for widget in (self._btn_preset_0, self._btn_preset_1, self._progress, self._subtitle_label):
            widget.style().unpolish(widget)
            widget.style().polish(widget)

    def set_queued_count(self, pending_after_current: int) -> None:
        if pending_after_current > 0:
            self._queue_badge.setText(f"+{pending_after_current}")
            self._queue_badge.show()
        else:
            self._queue_badge.hide()

    def show_screenshot(self, path: Path, pending_after_current: int = 0) -> None:
        """Populate the widget with a screenshot and smoothly slide/fade it in."""
        self._stop_animation()
        self._countdown_timer.stop()
        self._ocr_reset_timer.stop()

        self._current_path = path
        self._decision_locked = False
        self._hovered = False
        self._rename_mode = False
        self._ocr_busy = False
        self._remaining_ms = self._auto_dismiss_ms

        self._rename_panel.hide()
        self._actions_container.show()
        self._reset_ocr_button()
        self._setup_window_flags(accept_focus=False)

        metrics = QFontMetrics(self._title_label.font())
        elided = metrics.elidedText(path.name, Qt.TextElideMode.ElideMiddle, 200)
        self._title_label.setText(elided)
        self._title_label.setToolTip(str(path))

        self.set_queued_count(pending_after_current)
        self._preview.set_screenshot(path)

        self._progress.setRange(0, self._auto_dismiss_ms)
        self._progress.setValue(self._auto_dismiss_ms)
        self._set_paused_visual(False)
        self._update_countdown_label()
        self._sync_size()

        target_pos = self._compute_target_position()
        start_pos = self._compute_slide_start(target_pos)

        self.move(start_pos)
        self.setWindowOpacity(0.0)
        self.show()

        self._animate_transition(
            start_pos=start_pos,
            end_pos=target_pos,
            start_opacity=0.0,
            end_opacity=1.0,
            duration_ms=260,
            easing=QEasingCurve.Type.OutCubic,
        )
        self._countdown_timer.start()

    # --- Public action triggers (also invoked by global/local hotkeys) ---

    def trigger_preset(self, index: int) -> None:
        if self._rename_mode:
            return
        self._choose_action(f"preset_{index}")

    def trigger_forever(self) -> None:
        """Enter inline Quick Rename mode (paused countdown) before keeping forever."""
        if self._decision_locked or self._current_path is None:
            return
        if self._rename_mode:
            self._confirm_rename()
            return

        self._rename_mode = True
        self._set_paused_visual(True)
        self._subtitle_label.setText("Переименование • таймер на паузе")

        self._rename_input.setText(self._current_path.stem)
        self._rename_ext_label.setText(self._current_path.suffix)
        self._actions_container.hide()
        self._rename_panel.show()
        self._sync_size()

        # Re-anchor smoothly to the configured screen corner and allow typing focus
        target_pos = self._compute_target_position()
        self._setup_window_flags(accept_focus=True)
        self.move(target_pos)
        self.setWindowOpacity(1.0)
        self.show()
        self.raise_()
        self.activateWindow()
        self._rename_input.setFocus(Qt.FocusReason.PopupFocusReason)
        self._rename_input.selectAll()

    def trigger_delete(self) -> None:
        if self._rename_mode:
            return
        self._choose_action("delete_now")

    def trigger_ocr(self) -> None:
        """Start offline OCR extraction in a background thread and copy text to clipboard."""
        if self._decision_locked or self._ocr_busy or self._current_path is None:
            return

        self._ocr_busy = True
        self._ocr_reset_timer.stop()
        self._btn_ocr.setEnabled(False)
        self._btn_ocr.setText("⏳ OCR...")
        self._set_ocr_state("")
        self._set_paused_visual(True)
        self._subtitle_label.setText("Распознаю текст... • пауза")

        worker = _OcrWorker(self._current_path, self)
        worker.finished_result.connect(self._on_ocr_finished)
        worker.finished.connect(worker.deleteLater)
        self._ocr_worker = worker
        worker.start()

    # --- Hover pause & keyboard events ---

    def enterEvent(self, event) -> None:  # noqa: N802
        self._hovered = True
        if self._is_paused():
            self._set_paused_visual(True)
            self._update_countdown_label()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802
        self._hovered = False
        if not self._is_paused():
            self._set_paused_visual(False)
            self._update_countdown_label()
        super().leaveEvent(event)

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        key = event.key()
        if self._rename_mode:
            if key == Qt.Key.Key_Escape:
                self._skip_rename_keep_forever()
                event.accept()
                return
            super().keyPressEvent(event)
            return

        if not self._config.hotkeys_enabled:
            super().keyPressEvent(event)
            return

        if key == Qt.Key.Key_1:
            self.trigger_preset(0)
        elif key == Qt.Key.Key_2:
            self.trigger_preset(1)
        elif key == Qt.Key.Key_3:
            self.trigger_forever()
        elif key in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace):
            self.trigger_delete()
        elif key == Qt.Key.Key_C:
            self.trigger_ocr()
        elif key == Qt.Key.Key_Escape:
            self._choose_action("auto_default")
        else:
            super().keyPressEvent(event)

    # --- Internal handlers ---

    def _is_paused(self) -> bool:
        return self._rename_mode or self._ocr_busy or (self._config.pause_on_hover and self._hovered)

    def _set_paused_visual(self, paused: bool) -> None:
        self._progress.setProperty("paused", paused)
        self._subtitle_label.setProperty("paused", paused)
        for widget in (self._progress, self._subtitle_label):
            widget.style().unpolish(widget)
            widget.style().polish(widget)

    def _on_countdown_tick(self) -> None:
        if self._is_paused():
            return

        self._remaining_ms = max(0, self._remaining_ms - self._TICK_MS)
        self._progress.setValue(self._remaining_ms)
        self._update_countdown_label()

        if self._remaining_ms <= 0:
            self._choose_action("auto_default")

    def _update_countdown_label(self) -> None:
        if self._rename_mode:
            self._subtitle_label.setText("Переименование • таймер на паузе")
            return
        if self._ocr_busy:
            self._subtitle_label.setText("Распознаю текст... • пауза")
            return

        sec_left = max(1, math.ceil(self._remaining_ms / 1000.0))
        default_label = self._config.default_preset.label
        if self._is_paused():
            self._subtitle_label.setText(f"Пауза (наведение) • {sec_left} с")
        else:
            self._subtitle_label.setText(f"Авто: {default_label} через {sec_left} с")

    def _confirm_rename(self) -> None:
        if self._decision_locked or self._current_path is None:
            return
        cleaned = sanitize_filename_stem(self._rename_input.text())
        if not cleaned or cleaned == self._current_path.stem:
            self._skip_rename_keep_forever()
            return

        self._decision_locked = True
        self._countdown_timer.stop()
        chosen_path = str(self._current_path)
        self.rename_and_keep_requested.emit(chosen_path, cleaned)
        self._animate_hide()

    def _skip_rename_keep_forever(self) -> None:
        self._choose_action("forever")

    def _on_ocr_finished(self, path_str: str, result: OcrResult) -> None:
        self._ocr_busy = False
        self._ocr_worker = None
        if self._current_path is None or str(self._current_path) != path_str:
            return

        self._btn_ocr.setEnabled(True)
        if result.ok and result.text:
            clipboard = QApplication.clipboard()
            if clipboard is not None:
                clipboard.setText(result.text)
            self._btn_ocr.setText("✓ Скопировано")
            self._set_ocr_state("success")
            self._btn_ocr.setToolTip(f"Скопировано символов: {len(result.text)}")
        elif result.ok:
            self._btn_ocr.setText("Нет текста")
            self._set_ocr_state("warn")
            self._btn_ocr.setToolTip("На изображении не найден распознаваемый текст")
        else:
            self._btn_ocr.setText("Ошибка OCR")
            self._set_ocr_state("warn")
            self._btn_ocr.setToolTip(result.error or "Не удалось выполнить OCR")
            logger.warning("OCR failed: %s", result.error)

        self._set_paused_visual(self._is_paused())
        self._update_countdown_label()
        self._ocr_reset_timer.start(2500)

    def _reset_ocr_button(self) -> None:
        self._btn_ocr.setEnabled(True)
        self._btn_ocr.setText("📝 Текст")
        self._set_ocr_state("")
        self._btn_ocr.setToolTip("Распознать текст со скриншота и скопировать в буфер (Alt+C / C)")

    def _set_ocr_state(self, state: str) -> None:
        self._btn_ocr.setProperty("state", state)
        self._btn_ocr.style().unpolish(self._btn_ocr)
        self._btn_ocr.style().polish(self._btn_ocr)

    def _choose_action(self, action: str) -> None:
        if self._decision_locked or self._current_path is None:
            return
        self._decision_locked = True
        self._countdown_timer.stop()

        chosen_path = str(self._current_path)
        self.decision_made.emit(chosen_path, action)
        self._animate_hide()

    def _open_current_preview(self) -> None:
        if self._current_path is not None and self._current_path.exists():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self._current_path)))

    def _compute_target_position(self) -> QPoint:
        screen = QGuiApplication.primaryScreen()
        if screen is None:
            return QPoint(100, 100)
        geom = screen.availableGeometry()
        corner = self._config.popup_corner

        if corner.endswith("left"):
            x = geom.left() - self._SHADOW_MARGIN + self._SCREEN_MARGIN
        else:
            x = geom.right() - self.width() + self._SHADOW_MARGIN - self._SCREEN_MARGIN

        if corner.startswith("top"):
            y = geom.top() - self._SHADOW_MARGIN + self._SCREEN_MARGIN
        else:
            y = geom.bottom() - self.height() + self._SHADOW_MARGIN - self._SCREEN_MARGIN

        return QPoint(x, y)

    def _compute_slide_start(self, target_pos: QPoint) -> QPoint:
        offset = -self._SLIDE_OFFSET if self._config.popup_corner.startswith("top") else self._SLIDE_OFFSET
        return QPoint(target_pos.x(), target_pos.y() + offset)

    def _animate_hide(self) -> None:
        self._stop_animation()
        start_pos = self.pos()
        end_pos = self._compute_slide_start(start_pos)
        self._animate_transition(
            start_pos=start_pos,
            end_pos=end_pos,
            start_opacity=self.windowOpacity(),
            end_opacity=0.0,
            duration_ms=200,
            easing=QEasingCurve.Type.InCubic,
            on_finished=self._finish_hide,
        )

    def _finish_hide(self) -> None:
        self.hide()
        self._current_path = None
        self._rename_mode = False
        self._hovered = False
        self._preview.clear_screenshot()  # Release decoded pixmap from RAM immediately
        self._setup_window_flags(accept_focus=False)
        self.popup_closed.emit()

    def _animate_transition(
        self,
        start_pos: QPoint,
        end_pos: QPoint,
        start_opacity: float,
        end_opacity: float,
        duration_ms: int,
        easing: QEasingCurve.Type,
        on_finished=None,
    ) -> None:
        pos_anim = QPropertyAnimation(self, b"pos", self)
        pos_anim.setDuration(duration_ms)
        pos_anim.setStartValue(start_pos)
        pos_anim.setEndValue(end_pos)
        pos_anim.setEasingCurve(easing)

        opacity_anim = QPropertyAnimation(self, b"windowOpacity", self)
        opacity_anim.setDuration(duration_ms)
        opacity_anim.setStartValue(start_opacity)
        opacity_anim.setEndValue(end_opacity)
        opacity_anim.setEasingCurve(easing)

        group = QParallelAnimationGroup(self)
        group.addAnimation(pos_anim)
        group.addAnimation(opacity_anim)
        if on_finished is not None:
            group.finished.connect(on_finished)
        self._anim_group = group
        group.start()

    def _stop_animation(self) -> None:
        if self._anim_group is not None:
            self._anim_group.stop()
            self._anim_group.deleteLater()
            self._anim_group = None
