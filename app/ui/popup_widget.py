"""Frameless, rounded, non-focus-stealing floating popup for new screenshots.

Features:
- Appears on the monitor where the mouse cursor is currently located
- Hover pause for countdown
- Inline quick rename when choosing "Forever"
- Offline OCR "Text" button with clipboard copy
- Pin-to-screen button (always-on-top floating reference window)
- Batch toggle ("Apply to all (+N)") when multiple screenshots are queued
- Configurable TTL presets, screen corner, language (RU/EN), and dark/light/system themes
- Keyboard shortcuts (1, 2, 3, Del, C, P, Esc)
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
    QSize,
    Qt,
    QThread,
    QTimer,
    QUrl,
    pyqtSignal,
)
from PyQt6.QtGui import (
    QColor,
    QCursor,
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

from app.config import AppConfig, format_ttl_label
from app.i18n import tr
from app.ocr import OcrResult, extract_text_from_image
from app.ui.icons import create_ui_icon
from app.ui.styles import get_popup_stylesheet, get_theme_tokens, resolve_theme

logger = logging.getLogger(__name__)

_INVALID_FILENAME_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def sanitize_filename_stem(raw_name: str) -> str:
    """Clean a user-provided filename stem from OS-forbidden characters."""
    cleaned = _INVALID_FILENAME_CHARS.sub("_", raw_name).strip().strip(".")
    return cleaned


class _OcrWorker(QThread):
    """Runs offline OCR in a background thread so the popup UI stays responsive."""

    finished_result = pyqtSignal(str, object)  # (path_str, OcrResult)

    def __init__(self, image_path: Path, language: str = "system", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._path = image_path
        self._language = language

    def run(self) -> None:
        result = extract_text_from_image(self._path, language=self._language)
        self.finished_result.emit(str(self._path), result)


class RoundedPreviewLabel(QLabel):
    """Displays a scaled screenshot thumbnail framed in a quiet darkroom mat."""

    clicked = pyqtSignal()

    def __init__(self, radius: int = 8, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._radius = radius
        self._source_pixmap: QPixmap | None = None
        self._is_light = False
        self._empty_text = tr("popup_preview_unavailable", "ru")
        self.setFixedSize(320, 168)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(tr("popup_preview_tooltip", "ru"))

    def set_theme(self, resolved_theme: str) -> None:
        self._is_light = resolved_theme == "light"
        self.update()

    def set_language(self, language: str) -> None:
        self._empty_text = tr("popup_preview_unavailable", language)
        self.setToolTip(tr("popup_preview_tooltip", language))
        self.update()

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

        mat_color = QColor("#F4F4F5") if self._is_light else QColor("#0F0F10")
        painter.fillRect(rect, mat_color)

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
            painter.setPen(QColor("#737373" if self._is_light else "#85858B"))
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, self._empty_text)

        painter.setClipping(False)
        hairline = QColor(23, 23, 23, 22) if self._is_light else QColor(237, 237, 237, 20)
        painter.setPen(hairline)
        painter.drawRoundedRect(rect.adjusted(0.5, 0.5, -0.5, -0.5), self._radius, self._radius)
        painter.end()


class ScreenshotPopupWidget(QWidget):
    """
    Floating corner widget showing a screenshot preview, OCR & Pin buttons,
    hover-pausable countdown, batch queue toggle, configurable TTL presets,
    and inline quick rename.

    Signals:
        decision_made(str, str): (file_path, action) where action is one of:
            "preset_0", "preset_1", "auto_default", "forever", "delete_now".
        batch_decision_made(str, str): (current_file_path, action) applied to
            the current screenshot AND all pending queued screenshots.
        rename_and_keep_requested(str, str): (file_path, new_stem).
        pin_requested(str): (file_path) to open an always-on-top pinned window.
        popup_closed(): emitted after hide animation completes.
    """

    decision_made = pyqtSignal(str, str)
    batch_decision_made = pyqtSignal(str, str)
    rename_and_keep_requested = pyqtSignal(str, str)
    pin_requested = pyqtSignal(str)
    popup_closed = pyqtSignal()

    _SHADOW_MARGIN = 16
    _SCREEN_MARGIN = 16
    _SLIDE_OFFSET = 8
    _TICK_MS = 50
    _ICON_SIZE = QSize(16, 16)

    def __init__(self, config: AppConfig, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._config = config
        self._resolved_theme = resolve_theme(config.theme)
        self._auto_dismiss_ms = max(3, config.auto_dismiss_seconds) * 1000
        self._remaining_ms = self._auto_dismiss_ms
        self._current_path: Path | None = None
        self._active_screen = None
        self._pending_after_current = 0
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

        self._shadow = QGraphicsDropShadowEffect(self._card)
        self._shadow.setBlurRadius(24)
        self._shadow.setOffset(0, 6)
        self._shadow.setColor(QColor(0, 0, 0, 95))
        self._card.setGraphicsEffect(self._shadow)

        # 20px outer radius - 12px padding = 8px exact nested radius
        card_layout = QVBoxLayout(self._card)
        card_layout.setContentsMargins(12, 12, 12, 12)
        card_layout.setSpacing(12)

        # Header row: filename + countdown meta | OCR button + Pin button + Batch toggle
        header_row = QHBoxLayout()
        header_row.setSpacing(6)

        title_col = QVBoxLayout()
        title_col.setSpacing(2)

        self._title_label = QLabel("")
        self._title_label.setObjectName("TitleLabel")

        self._subtitle_label = QLabel("")
        self._subtitle_label.setObjectName("SubtitleLabel")

        title_col.addWidget(self._title_label)
        title_col.addWidget(self._subtitle_label)
        header_row.addLayout(title_col, stretch=1)

        self._btn_ocr = QPushButton("", self._card)
        self._btn_ocr.setObjectName("BtnOcr")
        self._btn_ocr.setIconSize(self._ICON_SIZE)
        self._btn_ocr.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._btn_ocr.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_ocr.clicked.connect(self.trigger_ocr)
        header_row.addWidget(self._btn_ocr, alignment=Qt.AlignmentFlag.AlignVCenter)

        self._btn_pin = QPushButton("", self._card)
        self._btn_pin.setObjectName("BtnPin")
        self._btn_pin.setIconSize(self._ICON_SIZE)
        self._btn_pin.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._btn_pin.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_pin.clicked.connect(self.trigger_pin)
        header_row.addWidget(self._btn_pin, alignment=Qt.AlignmentFlag.AlignVCenter)

        self._btn_batch = QPushButton("", self._card)
        self._btn_batch.setObjectName("BatchBtn")
        self._btn_batch.setCheckable(True)
        self._btn_batch.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._btn_batch.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_batch.toggled.connect(self._on_batch_toggled)
        self._btn_batch.hide()
        header_row.addWidget(self._btn_batch, alignment=Qt.AlignmentFlag.AlignVCenter)

        card_layout.addLayout(header_row)

        # Preview image + razor-thin 2px exposure countdown bar grouped tightly
        media_col = QVBoxLayout()
        media_col.setSpacing(8)

        self._preview = RoundedPreviewLabel(radius=8, parent=self._card)
        self._preview.clicked.connect(self._open_current_preview)
        media_col.addWidget(self._preview, alignment=Qt.AlignmentFlag.AlignCenter)

        self._progress = QProgressBar(self._card)
        self._progress.setObjectName("CountdownBar")
        self._progress.setTextVisible(False)
        self._progress.setRange(0, self._auto_dismiss_ms)
        self._progress.setValue(self._auto_dismiss_ms)
        media_col.addWidget(self._progress)

        card_layout.addLayout(media_col)

        # Inline Quick Rename panel (shown when user clicks "Forever")
        self._rename_panel = QFrame(self._card)
        self._rename_panel.setObjectName("RenamePanel")
        rename_layout = QVBoxLayout(self._rename_panel)
        rename_layout.setContentsMargins(12, 10, 12, 12)
        rename_layout.setSpacing(8)

        self._rename_hint = QLabel("")
        self._rename_hint.setObjectName("RenameHint")
        rename_layout.addWidget(self._rename_hint)

        input_row = QHBoxLayout()
        input_row.setSpacing(6)
        self._rename_input = QLineEdit(self._rename_panel)
        self._rename_input.setObjectName("RenameInput")
        self._rename_input.returnPressed.connect(self._confirm_rename)

        self._rename_ext_label = QLabel(".png", self._rename_panel)
        self._rename_ext_label.setObjectName("RenameExtLabel")

        input_row.addWidget(self._rename_input, stretch=1)
        input_row.addWidget(self._rename_ext_label)
        rename_layout.addLayout(input_row)

        rename_btns = QHBoxLayout()
        rename_btns.setSpacing(8)
        self._btn_rename_save = QPushButton("", self._rename_panel)
        self._btn_rename_save.setObjectName("BtnRenameSave")
        self._btn_rename_save.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_rename_save.clicked.connect(self._confirm_rename)

        self._btn_rename_skip = QPushButton("", self._rename_panel)
        self._btn_rename_skip.setObjectName("BtnRenameSkip")
        self._btn_rename_skip.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_rename_skip.clicked.connect(self._skip_rename_keep_forever)

        rename_btns.addWidget(self._btn_rename_save, stretch=1)
        rename_btns.addWidget(self._btn_rename_skip)
        rename_layout.addLayout(rename_btns)

        self._rename_panel.hide()
        card_layout.addWidget(self._rename_panel)

        # 2x2 action buttons grid (consistent 36px height, 8px spacing, 16px vector icons)
        self._actions_container = QWidget(self._card)
        btn_grid = QGridLayout(self._actions_container)
        btn_grid.setContentsMargins(0, 0, 0, 0)
        btn_grid.setSpacing(8)

        self._btn_preset_0 = self._make_button("", "BtnPreset0", lambda: self.trigger_preset(0))
        self._btn_preset_1 = self._make_button("", "BtnPreset1", lambda: self.trigger_preset(1))
        self._btn_forever = self._make_button("", "BtnForever", self.trigger_forever)
        self._btn_delete = self._make_button("", "BtnDelete", self.trigger_delete)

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
        btn.setIconSize(self._ICON_SIZE)
        btn.setFixedHeight(36)
        btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.clicked.connect(slot)
        return btn

    def _sync_size(self) -> None:
        self._card.adjustSize()
        self.setFixedSize(self.sizeHint())

    def _lang(self) -> str:
        return self._config.language

    def _preset_label(self, index: int) -> str:
        preset = self._config.ttl_presets[index]
        return format_ttl_label(preset.seconds, self._lang())

    def _refresh_icons(self) -> None:
        tokens = get_theme_tokens(self._config.theme)
        muted = tokens["text_muted"]
        accent = tokens["accent"]
        p0_color = accent if self._config.default_preset_index == 0 else muted
        p1_color = accent if self._config.default_preset_index == 1 else muted

        self._btn_preset_0.setIcon(create_ui_icon("timer", p0_color, 16))
        self._btn_preset_1.setIcon(create_ui_icon("clock", p1_color, 16))
        self._btn_forever.setIcon(create_ui_icon("infinity", muted, 16))
        self._btn_delete.setIcon(create_ui_icon("trash", muted, 16))
        self._btn_pin.setIcon(create_ui_icon("pin", muted, 16))
        if not self._ocr_busy:
            self._btn_ocr.setIcon(create_ui_icon("scan_text", muted, 16))

    def _update_batch_button_text(self) -> None:
        lang = self._lang()
        total = self._pending_after_current + 1
        if self._pending_after_current <= 0:
            self._btn_batch.setChecked(False)
            self._btn_batch.hide()
            return

        if self._btn_batch.isChecked():
            self._btn_batch.setText(tr("popup_batch_on", lang, total=total))
        else:
            self._btn_batch.setText(tr("popup_batch_off", lang, count=self._pending_after_current))
        self._btn_batch.setToolTip(tr("popup_batch_tip", lang, total=total))
        self._btn_batch.show()

    def apply_config(self, config: AppConfig) -> None:
        """Apply updated theme, language, TTL presets, corner, hover pause, and dismiss duration."""
        self._config = config
        self._resolved_theme = resolve_theme(config.theme)
        self._auto_dismiss_ms = max(3, config.auto_dismiss_seconds) * 1000
        lang = self._lang()

        p0_label = self._preset_label(0)
        p1_label = self._preset_label(1)
        self._btn_preset_0.setText(p0_label)
        self._btn_preset_1.setText(p1_label)
        self._btn_forever.setText(tr("popup_forever", lang))
        self._btn_delete.setText(tr("popup_delete", lang))

        self._btn_preset_0.setProperty("defaultPreset", config.default_preset_index == 0)
        self._btn_preset_1.setProperty("defaultPreset", config.default_preset_index == 1)

        hk_hint = config.hotkeys_enabled
        self._btn_preset_0.setToolTip(
            tr("popup_tip_preset", lang, label=p0_label) + (" (Alt+1 / 1)" if hk_hint else "")
        )
        self._btn_preset_1.setToolTip(
            tr("popup_tip_preset", lang, label=p1_label) + (" (Alt+2 / 2)" if hk_hint else "")
        )
        self._btn_forever.setToolTip(
            tr("popup_tip_forever", lang) + (" (Alt+3 / 3)" if hk_hint else "")
        )
        self._btn_delete.setToolTip(
            tr("popup_tip_delete", lang) + (" (Alt+Del / Del)" if hk_hint else "")
        )
        self._btn_pin.setToolTip(tr("popup_pin_tooltip", lang))

        self._rename_hint.setText(tr("popup_rename_hint", lang))
        self._rename_input.setPlaceholderText(tr("popup_rename_placeholder", lang))
        self._btn_rename_save.setText(tr("save", lang))
        self._btn_rename_save.setToolTip(tr("popup_rename_save_tip", lang))
        self._btn_rename_skip.setText(tr("popup_rename_skip", lang))
        self._btn_rename_skip.setToolTip(tr("popup_rename_skip_tip", lang))

        if not self._ocr_busy:
            self._btn_ocr.setText(tr("popup_ocr_btn", lang))
            self._btn_ocr.setToolTip(tr("popup_ocr_tooltip", lang))
        if self._current_path is None:
            self._title_label.setText(tr("popup_new_screenshot", lang))

        self._preview.set_theme(self._resolved_theme)
        self._preview.set_language(lang)
        shadow_alpha = 36 if self._resolved_theme == "light" else 95
        self._shadow.setColor(QColor(0, 0, 0, shadow_alpha))

        self.setStyleSheet(get_popup_stylesheet(config.theme))
        self._refresh_icons()
        self._update_batch_button_text()
        self._update_countdown_label()
        for widget in (self._btn_preset_0, self._btn_preset_1, self._progress, self._subtitle_label):
            widget.style().unpolish(widget)
            widget.style().polish(widget)

    def set_queued_count(self, pending_after_current: int) -> None:
        self._pending_after_current = max(0, int(pending_after_current))
        self._update_batch_button_text()
        if self._current_path is not None:
            self._update_elided_title()
            self._update_countdown_label()

    def _update_elided_title(self) -> None:
        if self._current_path is None:
            return
        if self._is_batch_active():
            max_w = 96
        elif self._btn_batch.isVisible():
            max_w = 132
        else:
            max_w = 168
        metrics = QFontMetrics(self._title_label.font())
        elided = metrics.elidedText(self._current_path.name, Qt.TextElideMode.ElideMiddle, max_w)
        self._title_label.setText(elided)

    def show_screenshot(self, path: Path, pending_after_current: int = 0) -> None:
        """Populate the widget with a screenshot and smoothly slide/fade it in on the cursor's monitor."""
        self._stop_animation()
        self._countdown_timer.stop()
        self._ocr_reset_timer.stop()

        self._current_path = path
        self._active_screen = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
        self._decision_locked = False
        self._hovered = False
        self._rename_mode = False
        self._ocr_busy = False
        self._remaining_ms = self._auto_dismiss_ms

        self._btn_batch.blockSignals(True)
        self._btn_batch.setChecked(False)
        self._btn_batch.blockSignals(False)

        self._rename_panel.hide()
        self._actions_container.show()
        self._reset_ocr_button()
        self._setup_window_flags(accept_focus=False)

        self.set_queued_count(pending_after_current)
        self._title_label.setToolTip(str(path))
        self._update_elided_title()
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
            duration_ms=200,
            easing=QEasingCurve.Type.OutCubic,
        )
        self._countdown_timer.start()

    # --- Public action triggers (also invoked by global/local hotkeys) ---

    def trigger_preset(self, index: int) -> None:
        if self._rename_mode:
            return
        self._choose_action(f"preset_{index}")

    def trigger_forever(self) -> None:
        """Enter inline Quick Rename mode, or apply forever to all queued items in batch mode."""
        if self._decision_locked or self._current_path is None:
            return
        if self._is_batch_active():
            self._choose_action("forever")
            return
        if self._rename_mode:
            self._confirm_rename()
            return

        self._rename_mode = True
        self._set_paused_visual(True)
        self._subtitle_label.setText(tr("popup_status_rename", self._lang()))

        self._rename_input.setText(self._current_path.stem)
        self._rename_ext_label.setText(self._current_path.suffix)
        self._actions_container.hide()
        self._rename_panel.show()
        self._sync_size()

        # Re-anchor smoothly to the configured screen corner on the active monitor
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

    def trigger_pin(self) -> None:
        """Pin the current screenshot as an always-on-top floating window."""
        if self._current_path is None or not self._current_path.exists():
            return
        self.pin_requested.emit(str(self._current_path))

    def trigger_ocr(self) -> None:
        """Start offline OCR extraction in a background thread and copy text to clipboard."""
        if self._decision_locked or self._ocr_busy or self._current_path is None:
            return

        self._ocr_busy = True
        self._ocr_reset_timer.stop()
        tokens = get_theme_tokens(self._config.theme)
        self._btn_ocr.setEnabled(False)
        self._btn_ocr.setIcon(create_ui_icon("loader", tokens["text_muted"], 16))
        self._btn_ocr.setText(tr("popup_ocr_busy", self._lang()))
        self._set_ocr_state("")
        self._set_paused_visual(True)
        self._subtitle_label.setText(tr("popup_status_ocr", self._lang()))

        worker = _OcrWorker(self._current_path, self._lang(), self)
        worker.finished_result.connect(self._on_ocr_finished)
        worker.finished.connect(worker.deleteLater)
        self._ocr_worker = worker
        worker.start()

    # --- Hover pause & keyboard events ---

    def _on_batch_toggled(self, _checked: bool) -> None:
        self._update_batch_button_text()
        self._update_elided_title()
        self._set_paused_visual(self._is_paused())
        self._update_countdown_label()

    def _is_batch_active(self) -> bool:
        return self._pending_after_current > 0 and self._btn_batch.isChecked()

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
        elif key == Qt.Key.Key_P:
            self.trigger_pin()
        elif key == Qt.Key.Key_Escape:
            self._choose_action("auto_default")
        else:
            super().keyPressEvent(event)

    # --- Internal handlers ---

    def _is_paused(self) -> bool:
        return (
            self._rename_mode
            or self._ocr_busy
            or self._is_batch_active()
            or (self._config.pause_on_hover and self._hovered)
        )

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
        lang = self._lang()
        if self._rename_mode:
            self._subtitle_label.setText(tr("popup_status_rename", lang))
            return
        if self._ocr_busy:
            self._subtitle_label.setText(tr("popup_status_ocr", lang))
            return
        if self._is_batch_active():
            self._subtitle_label.setText(
                tr("popup_status_batch", lang, total=self._pending_after_current + 1)
            )
            return

        sec_left = max(1, math.ceil(self._remaining_ms / 1000.0))
        default_label = format_ttl_label(self._config.default_preset.seconds, lang)
        if self._is_paused():
            self._subtitle_label.setText(tr("popup_status_paused", lang, sec=sec_left))
        else:
            self._subtitle_label.setText(tr("popup_status_auto", lang, label=default_label, sec=sec_left))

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

        lang = self._lang()
        tokens = get_theme_tokens(self._config.theme)
        self._btn_ocr.setEnabled(True)
        if result.ok and result.text:
            clipboard = QApplication.clipboard()
            if clipboard is not None:
                clipboard.setText(result.text)
            self._btn_ocr.setIcon(create_ui_icon("check", tokens["positive"], 16))
            self._btn_ocr.setText(tr("popup_ocr_copied", lang))
            self._set_ocr_state("success")
            self._btn_ocr.setToolTip(tr("popup_ocr_copied_tip", lang, count=len(result.text)))
        elif result.ok:
            self._btn_ocr.setIcon(create_ui_icon("scan_text", tokens["warning"], 16))
            self._btn_ocr.setText(tr("popup_ocr_empty", lang))
            self._set_ocr_state("warn")
            self._btn_ocr.setToolTip(tr("popup_ocr_empty_tip", lang))
        else:
            self._btn_ocr.setIcon(create_ui_icon("scan_text", tokens["warning"], 16))
            self._btn_ocr.setText(tr("popup_ocr_error", lang))
            self._set_ocr_state("warn")
            self._btn_ocr.setToolTip(result.error or tr("popup_ocr_error_tip", lang))
            logger.warning("OCR failed: %s", result.error)

        self._set_paused_visual(self._is_paused())
        self._update_countdown_label()
        self._ocr_reset_timer.start(2500)

    def _reset_ocr_button(self) -> None:
        lang = self._lang()
        tokens = get_theme_tokens(self._config.theme)
        self._btn_ocr.setEnabled(True)
        self._btn_ocr.setIcon(create_ui_icon("scan_text", tokens["text_muted"], 16))
        self._btn_ocr.setText(tr("popup_ocr_btn", lang))
        self._set_ocr_state("")
        self._btn_ocr.setToolTip(tr("popup_ocr_tooltip", lang))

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
        if action != "auto_default" and self._is_batch_active():
            self.batch_decision_made.emit(chosen_path, action)
        else:
            self.decision_made.emit(chosen_path, action)
        self._animate_hide()

    def _open_current_preview(self) -> None:
        if self._current_path is not None and self._current_path.exists():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self._current_path)))

    def _compute_target_position(self) -> QPoint:
        screen = self._active_screen or QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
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
            duration_ms=160,
            easing=QEasingCurve.Type.InCubic,
            on_finished=self._finish_hide,
        )

    def _finish_hide(self) -> None:
        self.hide()
        self._current_path = None
        self._active_screen = None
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
