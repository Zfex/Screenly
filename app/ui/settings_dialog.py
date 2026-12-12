"""Sidebar-based Settings dialog for Screenly with live Theme & Language (RU/EN) switching."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from PyQt6.QtCore import QPointF, QRectF, QSize, Qt, QUrl, pyqtSignal
from PyQt6.QtGui import (
    QColor,
    QDesktopServices,
    QIcon,
    QPainter,
    QPainterPath,
    QPen,
)
from PyQt6.QtWidgets import (
    QAbstractButton,
    QAbstractSpinBox,
    QButtonGroup,
    QCheckBox,
    QDialog,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSlider,
    QSpinBox,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from app import __version__
from app.autostart import is_autostart_enabled, set_autostart
from app.config import AppConfig, TtlPreset, format_ttl_label
from app.hotkeys import parse_hotkey_string
from app.i18n import tr
from app.ui.icons import _render_icon_pixmap, create_ui_icon
from app.ui.styles import get_dialog_stylesheet, get_theme_tokens, resolve_theme

_UNIT_MULTIPLIERS = (60, 3600, 86400)
_UNIT_KEYS = ("unit_min", "unit_hour", "unit_day")

_CORNER_KEYS = {
    "top_left": "corner_top_left",
    "top_right": "corner_top_right",
    "bottom_left": "corner_bottom_left",
    "bottom_right": "corner_bottom_right",
}


def _split_duration(seconds: int) -> tuple[int, int]:
    sec = max(60, int(seconds))
    if sec % 86400 == 0:
        return max(1, sec // 86400), 2
    if sec % 3600 == 0:
        return max(1, sec // 3600), 1
    return max(1, round(sec / 60)), 0


class ToggleSwitch(QCheckBox):
    """Crisp flat pill toggle switch using the Graphite + Steel Blue token ramp."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._is_light_host = False
        self.setFixedSize(40, 22)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def set_host_theme(self, resolved_theme: str) -> None:
        self._is_light_host = resolved_theme == "light"
        self.update()

    def hitButton(self, pos) -> bool:  # noqa: N802
        return self.rect().contains(pos)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        rect = QRectF(0.5, 0.5, self.width() - 1.0, self.height() - 1.0)
        radius = rect.height() / 2.0

        if self.isChecked():
            fill = QColor("#2563A8" if self._is_light_host else "#4A90D9")
            painter.setBrush(fill)
            painter.setPen(Qt.PenStyle.NoPen)
        else:
            track = QColor("#E4E4E7") if self._is_light_host else QColor("#27272A")
            border = QColor(23, 23, 23, 28) if self._is_light_host else QColor(237, 237, 237, 24)
            painter.setBrush(track)
            painter.setPen(QPen(border, 1.0))

        painter.drawRoundedRect(rect, radius, radius)

        margin = 3.0
        thumb_d = self.height() - 2 * margin
        thumb_x = (self.width() - thumb_d - margin) if self.isChecked() else margin
        thumb_rect = QRectF(thumb_x, margin, thumb_d, thumb_d)

        painter.setPen(Qt.PenStyle.NoPen)
        if self._is_light_host:
            painter.setBrush(QColor(0, 0, 0, 24))
            painter.drawEllipse(thumb_rect.translated(0, 0.75))
        painter.setBrush(QColor("#FFFFFF" if self.isChecked() or self._is_light_host else "#D4D4D8"))
        painter.drawEllipse(thumb_rect)
        painter.end()


class ThemePreviewCard(QAbstractButton):
    """Clickable theme preview card (System / Dark / Light) with realistic mini popup."""

    def __init__(self, mode: str, label: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.mode = mode
        self._label = label
        self._is_light_host = False
        self.setCheckable(True)
        self.setFixedSize(148, 88)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(148, 88)

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        return QSize(148, 88)

    def set_label(self, label: str) -> None:
        self._label = label
        self.update()

    def set_host_theme(self, resolved_theme: str) -> None:
        self._is_light_host = resolved_theme == "light"
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        outer = QRectF(1.0, 1.0, self.width() - 2.0, self.height() - 2.0)
        bg = QColor("#FAFAFA") if self._is_light_host else QColor("#141415")
        accent = QColor("#2563A8" if self._is_light_host else "#4A90D9")

        if self.isChecked():
            border = accent
            border_w = 1.5
        elif self.underMouse():
            border = QColor(23, 23, 23, 48) if self._is_light_host else QColor(237, 237, 237, 46)
            border_w = 1.0
        else:
            border = QColor(23, 23, 23, 22) if self._is_light_host else QColor(237, 237, 237, 20)
            border_w = 1.0

        painter.setBrush(bg)
        painter.setPen(QPen(border, border_w))
        painter.drawRoundedRect(outer, 12, 12)

        # Nested radius: 12px outer - 8px padding = 4px inner radius
        preview = QRectF(8, 8, self.width() - 16, 52)
        clip = QPainterPath()
        clip.addRoundedRect(preview, 4, 4)
        painter.save()
        painter.setClipPath(clip)

        if self.mode == "dark":
            self._draw_mini_scene(painter, preview, dark=True)
        elif self.mode == "light":
            self._draw_mini_scene(painter, preview, dark=False)
        else:
            left_half = QRectF(preview.left(), preview.top(), preview.width() / 2.0, preview.height())
            right_half = QRectF(preview.center().x(), preview.top(), preview.width() / 2.0, preview.height())
            painter.save()
            painter.setClipRect(left_half, Qt.ClipOperation.IntersectClip)
            self._draw_mini_scene(painter, preview, dark=True)
            painter.restore()
            painter.save()
            painter.setClipRect(right_half, Qt.ClipOperation.IntersectClip)
            self._draw_mini_scene(painter, preview, dark=False)
            painter.restore()
            painter.setPen(QPen(QColor(133, 133, 139, 130), 1.0))
            painter.drawLine(QPointF(preview.center().x(), preview.top()), QPointF(preview.center().x(), preview.bottom()))

        painter.restore()

        painter.setBrush(Qt.BrushStyle.NoBrush)
        outline = QColor(23, 23, 23, 20) if self._is_light_host else QColor(237, 237, 237, 20)
        painter.setPen(QPen(outline, 1.0))
        painter.drawRoundedRect(preview, 4, 4)

        if self.isChecked():
            text_color = QColor("#171717" if self._is_light_host else "#EDEDED")
        else:
            text_color = QColor("#525252" if self._is_light_host else "#A1A1A6")

        painter.setPen(text_color)
        font = painter.font()
        font.setPixelSize(12)
        font.setWeight(500 if self.isChecked() else 400)
        painter.setFont(font)
        painter.drawText(QRectF(0, 62, self.width(), 22), Qt.AlignmentFlag.AlignCenter, self._label)
        painter.end()

    @staticmethod
    def _draw_mini_scene(painter: QPainter, r: QRectF, dark: bool) -> None:
        desktop = QColor("#0F0F10") if dark else QColor("#ECECEF")
        card = QColor("#19191B") if dark else QColor("#FFFFFF")
        card_border = QColor(237, 237, 237, 28) if dark else QColor(23, 23, 23, 24)
        mat = QColor("#232325") if dark else QColor("#F4F4F5")
        accent = QColor("#4A90D9") if dark else QColor("#2563A8")
        btn = QColor("#2B2B2E") if dark else QColor("#E4E4E7")

        painter.fillRect(r, desktop)
        pop = QRectF(r.right() - 52, r.bottom() - 36, 46, 30)
        painter.setPen(QPen(card_border, 1.0))
        painter.setBrush(card)
        painter.drawRoundedRect(pop, 4, 4)

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(mat)
        painter.drawRoundedRect(QRectF(pop.left() + 4, pop.top() + 4, 38, 13), 2, 2)
        painter.setBrush(accent)
        painter.drawRect(QRectF(pop.left() + 4, pop.top() + 19, 28, 1.5))
        painter.setBrush(btn)
        painter.drawRoundedRect(QRectF(pop.left() + 4, pop.top() + 23, 18, 4), 1.5, 1.5)
        painter.drawRoundedRect(QRectF(pop.left() + 24, pop.top() + 23, 18, 4), 1.5, 1.5)


class CornerPickerWidget(QWidget):
    """Interactive miniature display schematic showing 4 clickable screen corners."""

    corner_changed = pyqtSignal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._selected = "bottom_right"
        self._hovered: str | None = None
        self._is_light_host = False
        self.setFixedSize(208, 108)
        self.setMinimumSize(208, 108)
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def set_host_theme(self, resolved_theme: str) -> None:
        self._is_light_host = resolved_theme == "light"
        self.update()

    def set_corner(self, corner: str) -> None:
        self._selected = corner
        self.update()

    def corner(self) -> str:
        return self._selected

    def _corner_rects(self) -> dict[str, QRectF]:
        m = 10.0
        w, h = 64.0, 32.0
        screen_bottom = self.height() - 16.0
        return {
            "top_left": QRectF(m, m, w, h),
            "top_right": QRectF(self.width() - m - w, m, w, h),
            "bottom_left": QRectF(m, screen_bottom - h - 4.0, w, h),
            "bottom_right": QRectF(self.width() - m - w, screen_bottom - h - 4.0, w, h),
        }

    def _hit_corner(self, pos: QPointF) -> str | None:
        for name, rect in self._corner_rects().items():
            if rect.contains(pos):
                return name
        return None

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        hit = self._hit_corner(event.position())
        if hit != self._hovered:
            self._hovered = hit
            self.update()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802
        self._hovered = None
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            hit = self._hit_corner(event.position())
            if hit is not None:
                self._selected = hit
                self.corner_changed.emit(hit)
                self.update()
        super().mousePressEvent(event)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        monitor = QRectF(1.0, 1.0, self.width() - 2.0, self.height() - 2.0)
        screen_bg = QColor("#F4F4F5") if self._is_light_host else QColor("#0F0F10")
        frame_border = QColor(23, 23, 23, 30) if self._is_light_host else QColor(237, 237, 237, 26)
        painter.setBrush(screen_bg)
        painter.setPen(QPen(frame_border, 1.0))
        painter.drawRoundedRect(monitor, 12, 12)

        taskbar = QRectF(8, self.height() - 12, self.width() - 16, 4)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(23, 23, 23, 24) if self._is_light_host else QColor(237, 237, 237, 20))
        painter.drawRoundedRect(taskbar, 2, 2)

        accent = QColor("#2563A8" if self._is_light_host else "#4A90D9")

        for name, rect in self._corner_rects().items():
            is_sel = name == self._selected
            is_hov = name == self._hovered
            if is_sel:
                painter.setBrush(accent)
                painter.setPen(Qt.PenStyle.NoPen)
            elif is_hov:
                painter.setBrush(QColor(37, 99, 168, 32) if self._is_light_host else QColor(74, 144, 217, 42))
                painter.setPen(QPen(accent, 1.0))
            else:
                painter.setBrush(QColor("#FFFFFF") if self._is_light_host else QColor("#19191B"))
                dash_c = QColor(23, 23, 23, 36) if self._is_light_host else QColor(237, 237, 237, 30)
                painter.setPen(QPen(dash_c, 1.0, Qt.PenStyle.DashLine))

            painter.drawRoundedRect(rect, 4, 4)

            if is_sel:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor(255, 255, 255, 215))
                painter.drawRoundedRect(QRectF(rect.left() + 6, rect.top() + 6, rect.width() - 12, 11), 2, 2)
                painter.setBrush(QColor(255, 255, 255, 130))
                painter.drawRoundedRect(QRectF(rect.left() + 6, rect.top() + 21, 24, 5), 1.5, 1.5)
                painter.drawRoundedRect(QRectF(rect.right() - 30, rect.top() + 21, 24, 5), 1.5, 1.5)

        painter.end()


class DurationPicker(QWidget):
    """Duration picker: [ − | 15 | + ] stepper + [ min | h | d ] segmented unit toggle."""

    duration_changed = pyqtSignal(int)  # total seconds

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._unit_index = 0

        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)

        stepper = QFrame(self)
        stepper.setObjectName("StepperBox")
        stepper.setFixedHeight(32)
        st_layout = QHBoxLayout(stepper)
        st_layout.setContentsMargins(2, 2, 2, 2)
        st_layout.setSpacing(2)

        btn_minus = QPushButton("−", stepper)
        btn_minus.setProperty("class", "StepperBtn")
        btn_minus.setFixedSize(28, 28)
        btn_minus.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_minus.setAutoRepeat(True)
        btn_minus.clicked.connect(lambda: self._spin.stepDown())

        self._spin = QSpinBox(stepper)
        self._spin.setObjectName("StepperSpin")
        self._spin.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
        self._spin.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._spin.setRange(1, 365)
        self._spin.setFixedWidth(44)
        self._spin.valueChanged.connect(self._emit_change)

        btn_plus = QPushButton("+", stepper)
        btn_plus.setProperty("class", "StepperBtn")
        btn_plus.setFixedSize(28, 28)
        btn_plus.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_plus.setAutoRepeat(True)
        btn_plus.clicked.connect(lambda: self._spin.stepUp())

        st_layout.addWidget(btn_minus)
        st_layout.addWidget(self._spin)
        st_layout.addWidget(btn_plus)
        row.addWidget(stepper)

        unit_pill = QFrame(self)
        unit_pill.setObjectName("UnitPill")
        unit_pill.setFixedHeight(32)
        u_layout = QHBoxLayout(unit_pill)
        u_layout.setContentsMargins(2, 2, 2, 2)
        u_layout.setSpacing(2)

        self._unit_group = QButtonGroup(self)
        self._unit_group.setExclusive(True)
        for idx, key in enumerate(_UNIT_KEYS):
            u_btn = QPushButton(tr(key, "ru"), unit_pill)
            u_btn.setProperty("class", "UnitBtn")
            u_btn.setCheckable(True)
            u_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            u_btn.setFixedHeight(28)
            self._unit_group.addButton(u_btn, idx)
            u_layout.addWidget(u_btn)

        self._unit_group.button(0).setChecked(True)
        self._unit_group.idClicked.connect(self._on_unit_clicked)
        row.addWidget(unit_pill)

    def apply_language(self, language: str) -> None:
        for idx, key in enumerate(_UNIT_KEYS):
            btn = self._unit_group.button(idx)
            if btn is not None:
                btn.setText(tr(key, language))

    def _on_unit_clicked(self, idx: int) -> None:
        self._unit_index = idx
        self._emit_change()

    def _emit_change(self) -> None:
        self.duration_changed.emit(self.total_seconds())

    def set_value_and_unit(self, value: int, unit_index: int) -> None:
        self._spin.blockSignals(True)
        self._spin.setValue(max(1, min(365, value)))
        self._spin.blockSignals(False)

        self._unit_index = max(0, min(len(_UNIT_MULTIPLIERS) - 1, unit_index))
        btn = self._unit_group.button(self._unit_index)
        if btn is not None:
            btn.setChecked(True)
        self._emit_change()

    def set_total_seconds(self, seconds: int) -> None:
        val, unit_idx = _split_duration(seconds)
        self.set_value_and_unit(val, unit_idx)

    def total_seconds(self) -> int:
        return int(self._spin.value()) * _UNIT_MULTIPLIERS[self._unit_index]


def _make_card() -> tuple[QFrame, QVBoxLayout]:
    card = QFrame()
    card.setObjectName("SettingCard")
    layout = QVBoxLayout(card)
    layout.setContentsMargins(16, 16, 16, 16)
    layout.setSpacing(12)
    return card, layout


def _make_divider() -> QFrame:
    div = QFrame()
    div.setObjectName("SettingDivider")
    return div


def _make_setting_row(
    title: str,
    desc: str,
    control: QWidget,
) -> tuple[QHBoxLayout, QLabel, QLabel]:
    row = QHBoxLayout()
    row.setSpacing(16)

    text_col = QVBoxLayout()
    text_col.setSpacing(2)
    lbl_title = QLabel(title)
    lbl_title.setObjectName("SettingRowTitle")
    lbl_desc = QLabel(desc)
    lbl_desc.setObjectName("SettingRowDesc")
    lbl_desc.setWordWrap(True)
    text_col.addWidget(lbl_title)
    text_col.addWidget(lbl_desc)

    row.addLayout(text_col, stretch=1)
    row.addWidget(control, alignment=Qt.AlignmentFlag.AlignVCenter)
    return row, lbl_title, lbl_desc


class SettingsDialog(QDialog):
    """Two-pane Settings window for Screenly with live theme & language preview."""

    settings_saved = pyqtSignal(object)  # emits updated AppConfig

    _NAV_ITEMS = (
        ("sliders", "nav_general", 0),
        ("monitor", "nav_appearance", 1),
        ("clock", "nav_timers", 2),
        ("keyboard", "nav_hotkeys", 3),
    )

    def __init__(self, config: AppConfig, app_icon: QIcon, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._config = config
        self._selected_theme = config.theme
        self._selected_language = config.language
        self._switches: list[ToggleSwitch] = []
        self._nav_buttons: list[tuple[QPushButton, str, str]] = []
        self._chip_entries: list[tuple[QPushButton, int]] = []
        self._hk_desc_labels: list[tuple[QLabel, str]] = []
        self._hk_col_labels: list[tuple[QLabel, str]] = []

        self.setWindowIcon(app_icon)
        self.resize(800, 640)
        self.setMinimumSize(740, 600)

        self._build_ui()
        self.load_from_config(config)

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        self.setFocus()

    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)

        # --- Left Navigation Sidebar (216px) ---
        sidebar = QFrame()
        sidebar.setObjectName("SettingsSidebar")
        sidebar.setFixedWidth(216)
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(16, 20, 16, 16)
        side_layout.setSpacing(4)

        brand_row = QHBoxLayout()
        brand_row.setSpacing(8)
        icon_lbl = QLabel()
        icon_lbl.setPixmap(_render_icon_pixmap(24))
        brand_title = QLabel("Screenly")
        brand_title.setObjectName("BrandTitle")
        ver_badge = QLabel(f"v{__version__[:3]}")
        ver_badge.setObjectName("VersionBadge")

        brand_row.addWidget(icon_lbl)
        brand_row.addWidget(brand_title)
        brand_row.addWidget(ver_badge)
        brand_row.addStretch(1)
        side_layout.addLayout(brand_row)
        side_layout.addSpacing(20)

        self._nav_group = QButtonGroup(self)
        self._nav_group.setExclusive(True)
        for icon_name, tr_key, idx in self._NAV_ITEMS:
            btn = QPushButton("")
            btn.setProperty("class", "NavBtn")
            btn.setIconSize(QSize(16, 16))
            btn.setFixedHeight(36)
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            self._nav_group.addButton(btn, idx)
            self._nav_buttons.append((btn, icon_name, tr_key))
            side_layout.addWidget(btn)
            if idx == 0:
                btn.setChecked(True)

        side_layout.addStretch(1)
        self._side_hint = QLabel("")
        self._side_hint.setObjectName("HintLabel")
        side_layout.addWidget(self._side_hint)

        body.addWidget(sidebar)

        # --- Right Pages ---
        self._stack = QStackedWidget()
        self._stack.addWidget(self._build_general_page())
        self._stack.addWidget(self._build_appearance_page())
        self._stack.addWidget(self._build_timers_page())
        self._stack.addWidget(self._build_hotkeys_page())
        self._nav_group.idClicked.connect(self._on_nav_changed)

        body.addWidget(self._stack, stretch=1)
        outer.addLayout(body, stretch=1)

        # --- Footer Action Bar (56px) ---
        footer = QFrame()
        footer.setObjectName("SettingsFooter")
        footer.setFixedHeight(56)
        foot_layout = QHBoxLayout(footer)
        foot_layout.setContentsMargins(24, 12, 24, 12)
        foot_layout.setSpacing(8)

        self._foot_note = QLabel("")
        self._foot_note.setObjectName("HintLabel")
        foot_layout.addWidget(self._foot_note)
        foot_layout.addStretch(1)

        self._btn_cancel = QPushButton("")
        self._btn_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_cancel.clicked.connect(self._cancel_clicked)

        self._btn_save = QPushButton("")
        self._btn_save.setObjectName("PrimaryBtn")
        self._btn_save.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_save.clicked.connect(self._save_clicked)

        foot_layout.addWidget(self._btn_cancel)
        foot_layout.addWidget(self._btn_save)
        outer.addWidget(footer)

    def _make_switch(self) -> ToggleSwitch:
        sw = ToggleSwitch()
        self._switches.append(sw)
        return sw

    def _on_nav_changed(self, idx: int) -> None:
        self._stack.setCurrentIndex(idx)
        self._refresh_nav_icons()

    def _refresh_nav_icons(self) -> None:
        tokens = get_theme_tokens(self._selected_theme)
        for btn, icon_name, _tr_key in self._nav_buttons:
            color = tokens["text_primary"] if btn.isChecked() else tokens["text_muted"]
            btn.setIcon(create_ui_icon(icon_name, color, 16))

    # --- Page 1: General ---

    def _build_general_page(self) -> QWidget:
        page, layout, self._gen_title, self._gen_sub = self._create_page_shell()

        # Folder card
        card_dir, dir_box = _make_card()
        self._hdr_folder = QLabel("")
        self._hdr_folder.setObjectName("CardHeader")
        dir_box.addWidget(self._hdr_folder)

        dir_row = QHBoxLayout()
        dir_row.setSpacing(8)
        self._watch_dir_edit = QLineEdit()
        self._watch_dir_edit.setReadOnly(True)

        self._btn_browse = QPushButton("")
        self._btn_browse.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_browse.clicked.connect(self._browse_folder)

        self._btn_open_dir = QPushButton("")
        self._btn_open_dir.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_open_dir.clicked.connect(self._open_watch_dir)

        dir_row.addWidget(self._watch_dir_edit, stretch=1)
        dir_row.addWidget(self._btn_browse)
        dir_row.addWidget(self._btn_open_dir)
        dir_box.addLayout(dir_row)

        self._dir_desc = QLabel("")
        self._dir_desc.setObjectName("SettingRowDesc")
        self._dir_desc.setWordWrap(True)
        dir_box.addWidget(self._dir_desc)
        layout.addWidget(card_dir)

        # Language + Startup + DND card
        card_sys, sys_box = _make_card()

        # Language selector pill [ System | Русский | English ]
        lang_pill = QFrame()
        lang_pill.setObjectName("UnitPill")
        lang_pill.setFixedHeight(32)
        lang_layout = QHBoxLayout(lang_pill)
        lang_layout.setContentsMargins(2, 2, 2, 2)
        lang_layout.setSpacing(2)

        self._lang_group = QButtonGroup(self)
        self._lang_group.setExclusive(True)
        self._lang_buttons: dict[str, QPushButton] = {}
        for mode in ("system", "ru", "en"):
            btn = QPushButton("", lang_pill)
            btn.setProperty("class", "UnitBtn")
            btn.setCheckable(True)
            btn.setFixedHeight(28)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _=False, m=mode: self._preview_language(m))
            self._lang_group.addButton(btn)
            self._lang_buttons[mode] = btn
            lang_layout.addWidget(btn)

        lang_row, self._lbl_lang_title, self._lbl_lang_desc = _make_setting_row("", "", lang_pill)
        sys_box.addLayout(lang_row)
        sys_box.addWidget(_make_divider())

        self._sw_autostart = self._make_switch()
        auto_row, self._lbl_auto_title, self._lbl_auto_desc = _make_setting_row("", "", self._sw_autostart)
        sys_box.addLayout(auto_row)
        sys_box.addWidget(_make_divider())

        self._sw_dnd_auto = self._make_switch()
        dnd_row, self._lbl_dnd_title, self._lbl_dnd_desc = _make_setting_row("", "", self._sw_dnd_auto)
        sys_box.addLayout(dnd_row)
        layout.addWidget(card_sys)

        layout.addStretch(1)
        return page

    # --- Page 2: Appearance ---

    def _build_appearance_page(self) -> QWidget:
        page, layout, self._app_title, self._app_sub = self._create_page_shell()

        # Theme cards
        card_theme, theme_box = _make_card()
        self._hdr_theme = QLabel("")
        self._hdr_theme.setObjectName("CardHeader")
        theme_box.addWidget(self._hdr_theme)

        cards_row = QHBoxLayout()
        cards_row.setSpacing(12)
        self._theme_group = QButtonGroup(self)
        self._theme_group.setExclusive(True)
        self._theme_cards: dict[str, ThemePreviewCard] = {}

        for mode in ("system", "dark", "light"):
            card_btn = ThemePreviewCard(mode, mode)
            card_btn.clicked.connect(lambda _=False, m=mode: self._preview_theme(m))
            self._theme_group.addButton(card_btn)
            self._theme_cards[mode] = card_btn
            cards_row.addWidget(card_btn)

        cards_row.addStretch(1)
        theme_box.addLayout(cards_row)
        layout.addWidget(card_theme)

        # Corner picker + Dismiss slider + Hover pause
        card_pos, pos_box = _make_card()
        pos_row = QHBoxLayout()
        pos_row.setSpacing(16)

        pos_info = QVBoxLayout()
        pos_info.setSpacing(4)
        self._hdr_pos = QLabel("")
        self._hdr_pos.setObjectName("CardHeader")
        self._corner_value_label = QLabel("")
        self._corner_value_label.setObjectName("SettingRowTitle")
        self._pos_desc = QLabel("")
        self._pos_desc.setObjectName("SettingRowDesc")
        self._pos_desc.setWordWrap(True)

        pos_info.addWidget(self._hdr_pos)
        pos_info.addWidget(self._corner_value_label)
        pos_info.addWidget(self._pos_desc)
        pos_info.addStretch(1)

        self._corner_picker = CornerPickerWidget()
        self._corner_picker.corner_changed.connect(self._on_corner_changed)

        pos_row.addLayout(pos_info, stretch=1)
        pos_row.addWidget(self._corner_picker, alignment=Qt.AlignmentFlag.AlignVCenter)
        pos_box.addLayout(pos_row)

        pos_box.addWidget(_make_divider())

        slider_block = QVBoxLayout()
        slider_block.setSpacing(8)
        slider_top = QHBoxLayout()
        self._lbl_dismiss = QLabel("")
        self._lbl_dismiss.setObjectName("SettingRowTitle")
        self._dismiss_pill = QLabel("10 с")
        self._dismiss_pill.setObjectName("ValuePill")
        slider_top.addWidget(self._lbl_dismiss)
        slider_top.addStretch(1)
        slider_top.addWidget(self._dismiss_pill)
        slider_block.addLayout(slider_top)

        self._slider_dismiss = QSlider(Qt.Orientation.Horizontal)
        self._slider_dismiss.setRange(3, 60)
        self._slider_dismiss.valueChanged.connect(self._update_dismiss_pill)
        slider_block.addWidget(self._slider_dismiss)
        pos_box.addLayout(slider_block)

        pos_box.addWidget(_make_divider())

        self._sw_hover_pause = self._make_switch()
        hover_row, self._lbl_hover_title, self._lbl_hover_desc = _make_setting_row("", "", self._sw_hover_pause)
        pos_box.addLayout(hover_row)
        layout.addWidget(card_pos)

        layout.addStretch(1)
        return page

    # --- Page 3: Timers (TTL presets) ---

    def _build_timers_page(self) -> QWidget:
        page, layout, self._tim_title, self._tim_sub = self._create_page_shell()

        self._picker_p0, card_p0, self._hdr_p0, self._desc_p0 = self._build_preset_card(
            chips=[(5, 0), (15, 0), (30, 0), (1, 1)],
        )
        self._picker_p1, card_p1, self._hdr_p1, self._desc_p1 = self._build_preset_card(
            chips=[(1, 1), (6, 1), (24, 1), (3, 2), (7, 2)],
        )
        layout.addWidget(card_p0)
        layout.addWidget(card_p1)

        card_def, def_box = _make_card()
        self._hdr_default_ttl = QLabel("")
        self._hdr_default_ttl.setObjectName("CardHeader")
        def_box.addWidget(self._hdr_default_ttl)

        self._desc_default_ttl = QLabel("")
        self._desc_default_ttl.setObjectName("SettingRowDesc")
        def_box.addWidget(self._desc_default_ttl)

        seg_row = QHBoxLayout()
        seg_row.setSpacing(8)
        self._default_group = QButtonGroup(self)
        self._default_group.setExclusive(True)

        self._seg_btn_0 = QPushButton("")
        self._seg_btn_0.setProperty("class", "SegmentBtn")
        self._seg_btn_0.setCheckable(True)
        self._seg_btn_0.setCursor(Qt.CursorShape.PointingHandCursor)

        self._seg_btn_1 = QPushButton("")
        self._seg_btn_1.setProperty("class", "SegmentBtn")
        self._seg_btn_1.setCheckable(True)
        self._seg_btn_1.setCursor(Qt.CursorShape.PointingHandCursor)

        self._default_group.addButton(self._seg_btn_0, 0)
        self._default_group.addButton(self._seg_btn_1, 1)
        seg_row.addWidget(self._seg_btn_0, stretch=1)
        seg_row.addWidget(self._seg_btn_1, stretch=1)
        def_box.addLayout(seg_row)
        layout.addWidget(card_def)

        self._picker_p0.duration_changed.connect(lambda _: self._update_default_segment_labels())
        self._picker_p1.duration_changed.connect(lambda _: self._update_default_segment_labels())

        layout.addStretch(1)
        return page

    def _build_preset_card(
        self,
        chips: list[tuple[int, int]],
    ) -> tuple[DurationPicker, QFrame, QLabel, QLabel]:
        card, box = _make_card()
        lbl_h = QLabel("")
        lbl_h.setObjectName("CardHeader")
        box.addWidget(lbl_h)

        top = QHBoxLayout()
        top.setSpacing(12)

        lbl_d = QLabel("")
        lbl_d.setObjectName("SettingRowDesc")
        lbl_d.setWordWrap(True)

        picker = DurationPicker(card)

        top.addWidget(lbl_d, stretch=1)
        top.addWidget(picker)
        box.addLayout(top)

        chips_row = QHBoxLayout()
        chips_row.setSpacing(8)
        chip_buttons: list[tuple[QPushButton, int]] = []
        for val, unit_idx in chips:
            chip_secs = val * _UNIT_MULTIPLIERS[unit_idx]
            chip = QPushButton("")
            chip.setProperty("class", "ChipBtn")
            chip.setCheckable(True)
            chip.setCursor(Qt.CursorShape.PointingHandCursor)
            chip.clicked.connect(
                lambda _=False, p=picker, v=val, ui=unit_idx: p.set_value_and_unit(v, ui)
            )
            chips_row.addWidget(chip)
            chip_buttons.append((chip, chip_secs))
            self._chip_entries.append((chip, chip_secs))
        chips_row.addStretch(1)
        box.addLayout(chips_row)

        def _sync_chips(total_secs: int) -> None:
            for btn, secs in chip_buttons:
                btn.setChecked(total_secs == secs)

        picker.duration_changed.connect(_sync_chips)
        return picker, card, lbl_h, lbl_d

    # --- Page 4: Hotkeys ---

    def _build_hotkeys_page(self) -> QWidget:
        page, layout, self._hk_title, self._hk_sub = self._create_page_shell()

        card_top, top_box = _make_card()
        self._sw_hotkeys = self._make_switch()
        hk_row, self._lbl_hk_enable_title, self._lbl_hk_enable_desc = _make_setting_row("", "", self._sw_hotkeys)
        top_box.addLayout(hk_row)
        top_box.addWidget(_make_divider())

        self._hotkey_edit = QLineEdit()
        self._hotkey_edit.setObjectName("HotkeyInput")
        self._hotkey_edit.setPlaceholderText("Ctrl+Alt+S")
        self._hotkey_edit.setFixedWidth(156)
        self._hotkey_edit.setAlignment(Qt.AlignmentFlag.AlignCenter)
        gq_row, self._lbl_gq_title, self._lbl_gq_desc = _make_setting_row("", "", self._hotkey_edit)
        top_box.addLayout(gq_row)
        layout.addWidget(card_top)

        card_map, map_box = _make_card()
        self._hdr_hk_map = QLabel("")
        self._hdr_hk_map.setObjectName("CardHeader")
        map_box.addWidget(self._hdr_hk_map)

        grid = QGridLayout()
        grid.setHorizontalSpacing(16)
        grid.setVerticalSpacing(8)

        for col_idx, col_key in enumerate(("hk_col_global", "hk_col_focus", "hk_col_action")):
            lbl_col = QLabel("")
            lbl_col.setObjectName("TableColHeader")
            if col_idx < 2:
                lbl_col.setAlignment(Qt.AlignmentFlag.AlignCenter)
            grid.addWidget(lbl_col, 0, col_idx)
            self._hk_col_labels.append((lbl_col, col_key))

        bindings = [
            ("Alt + 1", "1", "hk_preset_0"),
            ("Alt + 2", "2", "hk_preset_1"),
            ("Alt + 3", "3", "hk_forever"),
            ("Alt + Del", "Del", "hk_delete"),
            ("Alt + C", "C", "hk_ocr"),
            ("Alt + P", "P", "hk_pin"),
            ("", "Esc", "hk_esc"),
        ]
        for row_idx, (global_k, focus_k, desc_key) in enumerate(bindings, start=1):
            if global_k:
                k_global = QLabel(global_k)
                k_global.setObjectName("KeyCap")
            else:
                k_global = QLabel("—")
                k_global.setObjectName("KeyCapMuted")
            k_global.setAlignment(Qt.AlignmentFlag.AlignCenter)

            k_focus = QLabel(focus_k)
            k_focus.setObjectName("KeyCap")
            k_focus.setAlignment(Qt.AlignmentFlag.AlignCenter)

            lbl_desc = QLabel("")
            lbl_desc.setObjectName("SettingRowDesc")
            self._hk_desc_labels.append((lbl_desc, desc_key))

            grid.addWidget(k_global, row_idx, 0)
            grid.addWidget(k_focus, row_idx, 1)
            grid.addWidget(lbl_desc, row_idx, 2)

        grid.setColumnMinimumWidth(0, 88)
        grid.setColumnMinimumWidth(1, 64)
        grid.setColumnStretch(2, 1)
        map_box.addLayout(grid)
        layout.addWidget(card_map)

        layout.addStretch(1)
        return page

    @staticmethod
    def _create_page_shell() -> tuple[QWidget, QVBoxLayout, QLabel, QLabel]:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 24, 24, 20)
        layout.setSpacing(16)

        lbl_t = QLabel("")
        lbl_t.setObjectName("PageTitle")
        lbl_s = QLabel("")
        lbl_s.setObjectName("PageSubtitle")

        head = QVBoxLayout()
        head.setSpacing(4)
        head.addWidget(lbl_t)
        head.addWidget(lbl_s)
        layout.addLayout(head)
        return page, layout, lbl_t, lbl_s

    # --- Theme, language & state syncing ---

    def apply_theme(self, theme_setting: str) -> None:
        self._selected_theme = theme_setting
        resolved = resolve_theme(theme_setting)
        self.setStyleSheet(get_dialog_stylesheet(theme_setting))
        for card in self._theme_cards.values():
            card.set_host_theme(resolved)
        self._corner_picker.set_host_theme(resolved)
        for sw in self._switches:
            sw.set_host_theme(resolved)
        self._refresh_nav_icons()

    def apply_language(self, language: str) -> None:
        self._selected_language = language
        self.setWindowTitle(tr("settings_window_title", language))

        for btn, _icon_name, tr_key in self._nav_buttons:
            btn.setText(f"  {tr(tr_key, language)}")
        self._side_hint.setText(tr("sidebar_hint", language))
        self._foot_note.setText(tr("footer_note", language))
        self._btn_cancel.setText(tr("cancel", language))
        self._btn_save.setText(tr("save", language))

        # Page 1: General
        self._gen_title.setText(tr("general_title", language))
        self._gen_sub.setText(tr("general_subtitle", language))
        self._hdr_folder.setText(tr("card_folder", language))
        self._btn_browse.setText(tr("browse", language))
        self._btn_open_dir.setText(tr("open", language))
        self._dir_desc.setText(tr("card_folder_desc", language))
        self._lbl_lang_title.setText(tr("row_language", language))
        self._lbl_lang_desc.setText(tr("row_language_desc", language))
        self._lang_buttons["system"].setText(tr("lang_system", language))
        self._lang_buttons["ru"].setText(tr("lang_ru", language))
        self._lang_buttons["en"].setText(tr("lang_en", language))
        self._lbl_auto_title.setText(tr("row_autostart", language))
        self._lbl_auto_desc.setText(tr("row_autostart_desc", language))
        self._lbl_dnd_title.setText(tr("row_dnd", language))
        self._lbl_dnd_desc.setText(tr("row_dnd_desc", language))

        # Page 2: Appearance
        self._app_title.setText(tr("appearance_title", language))
        self._app_sub.setText(tr("appearance_subtitle", language))
        self._hdr_theme.setText(tr("card_theme", language))
        self._theme_cards["system"].set_label(tr("theme_system", language))
        self._theme_cards["dark"].set_label(tr("theme_dark", language))
        self._theme_cards["light"].set_label(tr("theme_light", language))
        self._hdr_pos.setText(tr("card_position", language))
        self._pos_desc.setText(tr("card_position_desc", language))
        self._on_corner_changed(self._corner_picker.corner())
        self._lbl_dismiss.setText(tr("row_dismiss", language))
        self._update_dismiss_pill(self._slider_dismiss.value())
        self._lbl_hover_title.setText(tr("row_hover_pause", language))
        self._lbl_hover_desc.setText(tr("row_hover_pause_desc", language))

        # Page 3: Timers
        self._tim_title.setText(tr("timers_title", language))
        self._tim_sub.setText(tr("timers_subtitle", language))
        self._hdr_p0.setText(tr("preset_0_title", language))
        self._desc_p0.setText(tr("preset_0_desc", language))
        self._hdr_p1.setText(tr("preset_1_title", language))
        self._desc_p1.setText(tr("preset_1_desc", language))
        self._hdr_default_ttl.setText(tr("default_ttl_title", language))
        self._desc_default_ttl.setText(tr("default_ttl_desc", language))
        self._picker_p0.apply_language(language)
        self._picker_p1.apply_language(language)
        for chip, secs in self._chip_entries:
            chip.setText(format_ttl_label(secs, language))
        self._update_default_segment_labels()

        # Page 4: Hotkeys
        self._hk_title.setText(tr("hotkeys_title", language))
        self._hk_sub.setText(tr("hotkeys_subtitle", language))
        self._lbl_hk_enable_title.setText(tr("row_hotkeys_enable", language))
        self._lbl_hk_enable_desc.setText(tr("row_hotkeys_enable_desc", language))
        self._lbl_gq_title.setText(tr("row_global_queue", language))
        self._lbl_gq_desc.setText(tr("row_global_queue_desc", language))
        self._hdr_hk_map.setText(tr("card_hotkeys_map", language))
        for lbl, key in self._hk_col_labels:
            lbl.setText(tr(key, language))
        for lbl, key in self._hk_desc_labels:
            lbl.setText(tr(key, language))

    def _preview_theme(self, mode: str) -> None:
        self._selected_theme = mode
        self.apply_theme(mode)

    def _preview_language(self, mode: str) -> None:
        self._selected_language = mode
        self.apply_language(mode)

    def _on_corner_changed(self, corner: str) -> None:
        key = _CORNER_KEYS.get(corner, "corner_bottom_right")
        self._corner_value_label.setText(tr(key, self._selected_language))

    def _update_dismiss_pill(self, value: int) -> None:
        unit = tr("sec_short", self._selected_language)
        self._dismiss_pill.setText(f"{value} {unit}")

    def _update_default_segment_labels(self) -> None:
        sec_0 = self._picker_p0.total_seconds()
        sec_1 = self._picker_p1.total_seconds()
        lbl_0 = format_ttl_label(sec_0, self._selected_language)
        lbl_1 = format_ttl_label(sec_1, self._selected_language)
        self._seg_btn_0.setText(tr("default_btn_0", self._selected_language, label=lbl_0))
        self._seg_btn_1.setText(tr("default_btn_1", self._selected_language, label=lbl_1))

    def load_from_config(self, config: AppConfig) -> None:
        self._config = config
        self._selected_theme = config.theme
        self._selected_language = config.language
        self.apply_theme(config.theme)

        self._watch_dir_edit.setText(config.watch_dir)
        self._sw_autostart.setChecked(is_autostart_enabled())
        self._sw_dnd_auto.setChecked(config.dnd_fullscreen_auto)

        if config.language in self._lang_buttons:
            self._lang_buttons[config.language].setChecked(True)
        if config.theme in self._theme_cards:
            self._theme_cards[config.theme].setChecked(True)

        self._corner_picker.set_corner(config.popup_corner)
        self._slider_dismiss.setValue(config.auto_dismiss_seconds)
        self._sw_hover_pause.setChecked(config.pause_on_hover)

        self._picker_p0.set_total_seconds(config.ttl_presets[0].seconds)
        self._picker_p1.set_total_seconds(config.ttl_presets[1].seconds)

        if config.default_preset_index == 0:
            self._seg_btn_0.setChecked(True)
        else:
            self._seg_btn_1.setChecked(True)

        self._sw_hotkeys.setChecked(config.hotkeys_enabled)
        self._hotkey_edit.setText(config.global_queue_hotkey)

        self.apply_language(config.language)

    def _browse_folder(self) -> None:
        selected = QFileDialog.getExistingDirectory(
            self,
            tr("browse_folder_title", self._selected_language),
            self._watch_dir_edit.text() or str(Path.home()),
        )
        if selected:
            self._watch_dir_edit.setText(str(Path(selected).resolve()))

    def _open_watch_dir(self) -> None:
        folder = Path(self._watch_dir_edit.text() or self._config.watch_dir)
        folder.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))

    def _cancel_clicked(self) -> None:
        self.apply_theme(self._config.theme)
        self.apply_language(self._config.language)
        self.reject()

    def _save_clicked(self) -> None:
        lang = self._selected_language
        hotkey_str = self._hotkey_edit.text().strip() or "Ctrl+Alt+S"
        if self._sw_hotkeys.isChecked() and parse_hotkey_string(hotkey_str) is None:
            QMessageBox.warning(
                self,
                tr("bad_hotkey_title", lang),
                tr("bad_hotkey_msg", lang, hotkey=hotkey_str),
            )
            return

        desired_autostart = self._sw_autostart.isChecked()
        if desired_autostart != is_autostart_enabled():
            ok, err = set_autostart(desired_autostart)
            if not ok:
                QMessageBox.warning(
                    self,
                    tr("autostart_err_title", lang),
                    tr("autostart_err_msg", lang, err=err),
                )

        sec_0 = self._picker_p0.total_seconds()
        sec_1 = self._picker_p1.total_seconds()
        presets = [
            TtlPreset(label=format_ttl_label(sec_0, lang), seconds=sec_0),
            TtlPreset(label=format_ttl_label(sec_1, lang), seconds=sec_1),
        ]

        updated = replace(
            self._config,
            watch_dir=self._watch_dir_edit.text().strip() or self._config.watch_dir,
            auto_dismiss_seconds=int(self._slider_dismiss.value()),
            ttl_presets=presets,
            default_preset_index=0 if self._seg_btn_0.isChecked() else 1,
            popup_corner=self._corner_picker.corner(),
            theme=self._selected_theme,
            language=self._selected_language,
            pause_on_hover=self._sw_hover_pause.isChecked(),
            dnd_fullscreen_auto=self._sw_dnd_auto.isChecked(),
            hotkeys_enabled=self._sw_hotkeys.isChecked(),
            global_queue_hotkey=hotkey_str,
        )
        self.settings_saved.emit(updated)
        self.accept()
