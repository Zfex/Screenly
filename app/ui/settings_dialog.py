"""Modern sidebar-based Settings dialog for Screenly with custom painted controls."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from PyQt6.QtCore import QPointF, QRectF, Qt, QUrl, pyqtSignal
from PyQt6.QtGui import (
    QColor,
    QDesktopServices,
    QIcon,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
)
from PyQt6.QtWidgets import (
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
from app.ui.icons import _render_icon_pixmap
from app.ui.styles import get_dialog_stylesheet, resolve_theme

_CORNER_LABELS = {
    "top_left": "Левый верхний угол",
    "top_right": "Правый верхний угол",
    "bottom_left": "Левый нижний угол",
    "bottom_right": "Правый нижний угол",
}

_UNIT_ITEMS = [
    ("мин", 60),
    ("ч", 3600),
    ("дн", 86400),
]


def _split_duration(seconds: int) -> tuple[int, int]:
    sec = max(60, int(seconds))
    if sec % 86400 == 0:
        return max(1, sec // 86400), 2
    if sec % 3600 == 0:
        return max(1, sec // 3600), 1
    return max(1, round(sec / 60)), 0


class ToggleSwitch(QCheckBox):
    """Sleek iOS/macOS-style pill toggle switch drawn smoothly via QPainter."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedSize(44, 24)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def hitButton(self, pos) -> bool:  # noqa: N802
        return self.rect().contains(pos)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        rect = QRectF(1.0, 1.0, self.width() - 2.0, self.height() - 2.0)
        radius = rect.height() / 2.0

        if self.isChecked():
            grad = QLinearGradient(rect.topLeft(), rect.topRight())
            grad.setColorAt(0.0, QColor("#6366F1"))
            grad.setColorAt(1.0, QColor("#06B6D4"))
            painter.setBrush(grad)
            painter.setPen(Qt.PenStyle.NoPen)
        else:
            painter.setBrush(QColor(120, 132, 158, 70))
            painter.setPen(QPen(QColor(148, 163, 184, 95), 1.0))

        painter.drawRoundedRect(rect, radius, radius)

        # Circular thumb
        margin = 3.5
        thumb_d = self.height() - 2 * margin
        thumb_x = (self.width() - thumb_d - margin) if self.isChecked() else margin
        thumb_rect = QRectF(thumb_x, margin, thumb_d, thumb_d)

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(0, 0, 0, 45))
        painter.drawEllipse(thumb_rect.translated(0, 1.0))
        painter.setBrush(QColor("#FFFFFF"))
        painter.drawEllipse(thumb_rect)
        painter.end()


class ThemePreviewCard(QPushButton):
    """Visual clickable theme preview card (System / Dark / Light)."""

    def __init__(self, mode: str, label: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.mode = mode
        self._label = label
        self._is_light_host = False
        self.setCheckable(True)
        self.setFixedSize(134, 92)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def set_host_theme(self, resolved_theme: str) -> None:
        self._is_light_host = resolved_theme == "light"
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        outer = QRectF(1.5, 1.5, self.width() - 3.0, self.height() - 3.0)
        bg = QColor("#FFFFFF") if self._is_light_host else QColor("#10141F")
        if self.isChecked():
            border = QColor("#6366F1")
            border_w = 2.0
        elif self.underMouse():
            border = QColor("#818CF8")
            border_w = 1.4
        else:
            border = QColor("#CBD5E1") if self._is_light_host else QColor(255, 255, 255, 32)
            border_w = 1.0

        painter.setBrush(bg)
        painter.setPen(QPen(border, border_w))
        painter.drawRoundedRect(outer, 10, 10)

        # Miniature desktop preview box
        preview = QRectF(10, 10, self.width() - 20, 52)
        clip = QPainterPath()
        clip.addRoundedRect(preview, 6, 6)
        painter.save()
        painter.setClipPath(clip)

        if self.mode == "dark":
            self._draw_mini_scene(painter, preview, dark=True)
        elif self.mode == "light":
            self._draw_mini_scene(painter, preview, dark=False)
        else:
            # Split half-dark / half-light for System theme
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
            painter.setPen(QPen(QColor("#6366F1"), 1.0))
            painter.drawLine(QPointF(preview.center().x(), preview.top()), QPointF(preview.center().x(), preview.bottom()))

        painter.restore()

        # Subtle outline on preview box
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor(148, 163, 184, 70), 1.0))
        painter.drawRoundedRect(preview, 6, 6)

        # Label text
        text_color = QColor("#3730A3" if self._is_light_host else "#EEF2FF") if self.isChecked() else (
            QColor("#334155") if self._is_light_host else QColor("#CBD5E1")
        )
        painter.setPen(text_color)
        font = painter.font()
        font.setPixelSize(12)
        font.setBold(self.isChecked())
        painter.setFont(font)
        painter.drawText(QRectF(0, 64, self.width(), 24), Qt.AlignmentFlag.AlignCenter, self._label)
        painter.end()

    @staticmethod
    def _draw_mini_scene(painter: QPainter, r: QRectF, dark: bool) -> None:
        desktop = QColor("#1B2132") if dark else QColor("#E2E8F0")
        card = QColor("#0F131D") if dark else QColor("#FFFFFF")
        accent = QColor("#6366F1")
        muted = QColor(255, 255, 255, 45) if dark else QColor(15, 23, 42, 45)

        painter.fillRect(r, desktop)
        # Mini popup in bottom-right corner
        pop = QRectF(r.right() - 48, r.bottom() - 32, 42, 26)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(card)
        painter.drawRoundedRect(pop, 4, 4)
        painter.setBrush(muted)
        painter.drawRoundedRect(QRectF(pop.left() + 4, pop.top() + 4, 34, 11), 2, 2)
        painter.setBrush(accent)
        painter.drawRoundedRect(QRectF(pop.left() + 4, pop.top() + 18, 16, 4), 2, 2)
        painter.setBrush(muted)
        painter.drawRoundedRect(QRectF(pop.left() + 22, pop.top() + 18, 16, 4), 2, 2)


class CornerPickerWidget(QWidget):
    """Interactive miniature monitor showing 4 clickable screen corners."""

    corner_changed = pyqtSignal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._selected = "bottom_right"
        self._hovered: str | None = None
        self._is_light_host = False
        self.setFixedSize(226, 128)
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
        m = 14.0
        w, h = 68.0, 38.0
        screen_bottom = self.height() - 18.0
        return {
            "top_left": QRectF(m, m, w, h),
            "top_right": QRectF(self.width() - m - w, m, w, h),
            "bottom_left": QRectF(m, screen_bottom - h - 6.0, w, h),
            "bottom_right": QRectF(self.width() - m - w, screen_bottom - h - 6.0, w, h),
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

        # Monitor frame
        monitor = QRectF(2, 2, self.width() - 4, self.height() - 4)
        screen_bg = QColor("#E2E8F0") if self._is_light_host else QColor("#0F131D")
        frame_border = QColor("#94A3B8") if self._is_light_host else QColor(255, 255, 255, 40)
        painter.setBrush(screen_bg)
        painter.setPen(QPen(frame_border, 1.5))
        painter.drawRoundedRect(monitor, 10, 10)

        # Subtle taskbar at bottom of miniature monitor
        taskbar = QRectF(6, self.height() - 14, self.width() - 12, 8)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(15, 23, 42, 30) if self._is_light_host else QColor(255, 255, 255, 18))
        painter.drawRoundedRect(taskbar, 3, 3)

        # 4 clickable corner zones
        for name, rect in self._corner_rects().items():
            is_sel = name == self._selected
            is_hov = name == self._hovered
            if is_sel:
                grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
                grad.setColorAt(0.0, QColor("#6366F1"))
                grad.setColorAt(1.0, QColor("#06B6D4"))
                painter.setBrush(grad)
                painter.setPen(QPen(QColor("#FFFFFF"), 1.5))
            elif is_hov:
                painter.setBrush(QColor(99, 102, 241, 65))
                painter.setPen(QPen(QColor("#818CF8"), 1.2))
            else:
                painter.setBrush(QColor(255, 255, 255, 130) if self._is_light_host else QColor(255, 255, 255, 14))
                painter.setPen(QPen(QColor(148, 163, 184, 95), 1.0, Qt.PenStyle.DashLine))

            painter.drawRoundedRect(rect, 7, 7)

            # Mini card bar decoration inside active corner
            if is_sel:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor(255, 255, 255, 210))
                painter.drawRoundedRect(QRectF(rect.left() + 8, rect.top() + 8, rect.width() - 16, 12), 3, 3)
                painter.setBrush(QColor(255, 255, 255, 140))
                painter.drawRoundedRect(QRectF(rect.left() + 8, rect.top() + 24, 22, 6), 2, 2)
                painter.drawRoundedRect(QRectF(rect.right() - 30, rect.top() + 24, 22, 6), 2, 2)

        painter.end()


class DurationPicker(QWidget):
    """Sleek modern duration picker: [ − | 15 | + ] stepper + [ мин | ч | дн ] segmented pill."""

    duration_changed = pyqtSignal(int)  # total seconds

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._unit_index = 0

        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)

        # --- Left: Unified Stepper Pill [ − | 15 | + ] ---
        stepper = QFrame(self)
        stepper.setObjectName("StepperBox")
        stepper.setFixedHeight(34)
        st_layout = QHBoxLayout(stepper)
        st_layout.setContentsMargins(3, 3, 3, 3)
        st_layout.setSpacing(2)

        btn_minus = QPushButton("−", stepper)
        btn_minus.setProperty("class", "StepperBtn")
        btn_minus.setFixedSize(26, 26)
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
        btn_plus.setFixedSize(26, 26)
        btn_plus.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_plus.setAutoRepeat(True)
        btn_plus.clicked.connect(lambda: self._spin.stepUp())

        st_layout.addWidget(btn_minus)
        st_layout.addWidget(self._spin)
        st_layout.addWidget(btn_plus)
        row.addWidget(stepper)

        # --- Right: Unified Segmented Unit Pill [ мин | ч | дн ] ---
        unit_pill = QFrame(self)
        unit_pill.setObjectName("UnitPill")
        unit_pill.setFixedHeight(34)
        u_layout = QHBoxLayout(unit_pill)
        u_layout.setContentsMargins(3, 3, 3, 3)
        u_layout.setSpacing(2)

        self._unit_group = QButtonGroup(self)
        self._unit_group.setExclusive(True)
        for idx, (u_label, _mult) in enumerate(_UNIT_ITEMS):
            u_btn = QPushButton(u_label, unit_pill)
            u_btn.setProperty("class", "UnitBtn")
            u_btn.setCheckable(True)
            u_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            u_btn.setFixedHeight(26)
            self._unit_group.addButton(u_btn, idx)
            u_layout.addWidget(u_btn)

        self._unit_group.button(0).setChecked(True)
        self._unit_group.idClicked.connect(self._on_unit_clicked)
        row.addWidget(unit_pill)

    def _on_unit_clicked(self, idx: int) -> None:
        self._unit_index = idx
        self._emit_change()

    def _emit_change(self) -> None:
        self.duration_changed.emit(self.total_seconds())

    def set_value_and_unit(self, value: int, unit_index: int) -> None:
        self._spin.blockSignals(True)
        self._spin.setValue(max(1, min(365, value)))
        self._spin.blockSignals(False)

        self._unit_index = max(0, min(len(_UNIT_ITEMS) - 1, unit_index))
        btn = self._unit_group.button(self._unit_index)
        if btn is not None:
            btn.setChecked(True)
        self._emit_change()

    def set_total_seconds(self, seconds: int) -> None:
        val, unit_idx = _split_duration(seconds)
        self.set_value_and_unit(val, unit_idx)

    def total_seconds(self) -> int:
        return int(self._spin.value()) * _UNIT_ITEMS[self._unit_index][1]


def _make_card() -> tuple[QFrame, QVBoxLayout]:
    card = QFrame()
    card.setObjectName("SettingCard")
    layout = QVBoxLayout(card)
    layout.setContentsMargins(16, 14, 16, 14)
    layout.setSpacing(12)
    return card, layout


def _make_divider() -> QFrame:
    div = QFrame()
    div.setObjectName("SettingDivider")
    return div


def _make_setting_row(title: str, desc: str, control: QWidget) -> QHBoxLayout:
    row = QHBoxLayout()
    row.setSpacing(14)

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
    return row


class SettingsDialog(QDialog):
    """Modern two-pane Settings window for Screenly."""

    settings_saved = pyqtSignal(object)  # emits updated AppConfig

    def __init__(self, config: AppConfig, app_icon: QIcon, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._config = config
        self._selected_theme = config.theme

        self.setWindowTitle("Настройки — Screenly")
        self.setWindowIcon(app_icon)
        self.resize(740, 540)
        self.setMinimumSize(680, 500)

        self._build_ui()
        self.load_from_config(config)

    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # Main split: Left Sidebar + Right Stacked Content
        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)

        # --- Left Navigation Sidebar ---
        sidebar = QFrame()
        sidebar.setObjectName("SettingsSidebar")
        sidebar.setFixedWidth(196)
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(14, 18, 14, 16)
        side_layout.setSpacing(6)

        brand_row = QHBoxLayout()
        brand_row.setSpacing(9)
        icon_lbl = QLabel()
        icon_lbl.setPixmap(_render_icon_pixmap(30))
        brand_title = QLabel("Screenly")
        brand_title.setObjectName("BrandTitle")
        ver_badge = QLabel(f"v{__version__[:3]}")
        ver_badge.setObjectName("VersionBadge")

        brand_row.addWidget(icon_lbl)
        brand_row.addWidget(brand_title)
        brand_row.addWidget(ver_badge)
        brand_row.addStretch(1)
        side_layout.addLayout(brand_row)
        side_layout.addSpacing(14)

        self._nav_group = QButtonGroup(self)
        self._nav_group.setExclusive(True)
        nav_items = [
            ("⚙   Общие", 0),
            ("🎨   Внешний вид", 1),
            ("⏱   Таймеры", 2),
            ("⌨   Горячие клавиши", 3),
        ]
        for text, idx in nav_items:
            btn = QPushButton(text)
            btn.setProperty("class", "NavBtn")
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            self._nav_group.addButton(btn, idx)
            side_layout.addWidget(btn)
            if idx == 0:
                btn.setChecked(True)

        side_layout.addStretch(1)
        side_hint = QLabel("Локально • Без облака")
        side_hint.setObjectName("HintLabel")
        side_layout.addWidget(side_hint)

        body.addWidget(sidebar)

        # --- Right Pages ---
        self._stack = QStackedWidget()
        self._stack.addWidget(self._build_general_page())
        self._stack.addWidget(self._build_appearance_page())
        self._stack.addWidget(self._build_timers_page())
        self._stack.addWidget(self._build_hotkeys_page())
        self._nav_group.idClicked.connect(self._stack.setCurrentIndex)

        body.addWidget(self._stack, stretch=1)
        outer.addLayout(body, stretch=1)

        # --- Footer Action Bar ---
        footer = QFrame()
        footer.setObjectName("SettingsFooter")
        foot_layout = QHBoxLayout(footer)
        foot_layout.setContentsMargins(20, 12, 20, 12)
        foot_layout.setSpacing(10)

        foot_note = QLabel("Изменения применяются сразу без перезапуска Screenly")
        foot_note.setObjectName("HintLabel")
        foot_layout.addWidget(foot_note)
        foot_layout.addStretch(1)

        btn_cancel = QPushButton("Отмена")
        btn_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_cancel.clicked.connect(self._cancel_clicked)

        btn_save = QPushButton("Сохранить")
        btn_save.setObjectName("PrimaryBtn")
        btn_save.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_save.clicked.connect(self._save_clicked)

        foot_layout.addWidget(btn_cancel)
        foot_layout.addWidget(btn_save)
        outer.addWidget(footer)

    # --- Page 1: General ---

    def _build_general_page(self) -> QWidget:
        page, layout = self._create_page_shell(
            "Общие",
            "Папка отслеживания скриншотов, автозагрузка и режим фокуса",
        )

        # Folder card
        card_dir, dir_box = _make_card()
        hdr = QLabel("ПАПКА СО СКРИНШОТАМИ")
        hdr.setObjectName("CardHeader")
        dir_box.addWidget(hdr)

        dir_row = QHBoxLayout()
        dir_row.setSpacing(8)
        self._watch_dir_edit = QLineEdit()
        self._watch_dir_edit.setReadOnly(True)

        btn_browse = QPushButton("Выбрать...")
        btn_browse.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_browse.clicked.connect(self._browse_folder)

        btn_open = QPushButton("Открыть")
        btn_open.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_open.clicked.connect(self._open_watch_dir)

        dir_row.addWidget(self._watch_dir_edit, stretch=1)
        dir_row.addWidget(btn_browse)
        dir_row.addWidget(btn_open)
        dir_box.addLayout(dir_row)

        dir_desc = QLabel("Screenly автоматически отслеживает новые PNG, JPG, WebP и BMP файлы в этой папке.")
        dir_desc.setObjectName("SettingRowDesc")
        dir_desc.setWordWrap(True)
        dir_box.addWidget(dir_desc)
        layout.addWidget(card_dir)

        # Startup & DND card
        card_sys, sys_box = _make_card()
        self._sw_autostart = ToggleSwitch()
        sys_box.addLayout(
            _make_setting_row(
                "Запускать вместе с системой",
                "Автоматически запускать Screenly в трее при входе в Windows / macOS",
                self._sw_autostart,
            )
        )
        sys_box.addWidget(_make_divider())

        self._sw_dnd_auto = ToggleSwitch()
        sys_box.addLayout(
            _make_setting_row(
                "Авто-режим «Не беспокоить» (DND)",
                "Не показывать всплывающую карточку во время игр, фильмов, презентаций и звонков — тихо ставить дефолтный таймер",
                self._sw_dnd_auto,
            )
        )
        layout.addWidget(card_sys)

        layout.addStretch(1)
        return page

    # --- Page 2: Appearance ---

    def _build_appearance_page(self) -> QWidget:
        page, layout = self._create_page_shell(
            "Внешний вид",
            "Оформление, расположение карточки на экране и поведение таймера",
        )

        # Theme cards
        card_theme, theme_box = _make_card()
        hdr_t = QLabel("ТЕМА ОФОРМЛЕНИЯ")
        hdr_t.setObjectName("CardHeader")
        theme_box.addWidget(hdr_t)

        cards_row = QHBoxLayout()
        cards_row.setSpacing(12)
        self._theme_group = QButtonGroup(self)
        self._theme_group.setExclusive(True)
        self._theme_cards: dict[str, ThemePreviewCard] = {}

        for mode, title in (("system", "Системная"), ("dark", "Тёмная"), ("light", "Светлая")):
            card_btn = ThemePreviewCard(mode, title)
            card_btn.clicked.connect(lambda _=False, m=mode: self._preview_theme(m))
            self._theme_group.addButton(card_btn)
            self._theme_cards[mode] = card_btn
            cards_row.addWidget(card_btn)

        cards_row.addStretch(1)
        theme_box.addLayout(cards_row)
        layout.addWidget(card_theme)

        # Corner picker + Dismiss slider
        card_pos, pos_box = _make_card()
        pos_row = QHBoxLayout()
        pos_row.setSpacing(18)

        pos_info = QVBoxLayout()
        pos_info.setSpacing(4)
        lbl_pos_hdr = QLabel("УГОЛ ПОЯВЛЕНИЯ ВИДЖЕТА")
        lbl_pos_hdr.setObjectName("CardHeader")
        self._corner_value_label = QLabel("Правый нижний угол")
        self._corner_value_label.setObjectName("SettingRowTitle")
        lbl_pos_desc = QLabel("Нажмите на нужный угол мини-экрана. Карточка будет плавно выезжать с соответствующей стороны.")
        lbl_pos_desc.setObjectName("SettingRowDesc")
        lbl_pos_desc.setWordWrap(True)

        pos_info.addWidget(lbl_pos_hdr)
        pos_info.addWidget(self._corner_value_label)
        pos_info.addWidget(lbl_pos_desc)
        pos_info.addStretch(1)

        self._corner_picker = CornerPickerWidget()
        self._corner_picker.corner_changed.connect(self._on_corner_changed)

        pos_row.addLayout(pos_info, stretch=1)
        pos_row.addWidget(self._corner_picker)
        pos_box.addLayout(pos_row)

        pos_box.addWidget(_make_divider())

        # Auto-dismiss slider row
        slider_top = QHBoxLayout()
        lbl_dis_title = QLabel("Время до автоскрытия")
        lbl_dis_title.setObjectName("SettingRowTitle")
        self._dismiss_pill = QLabel("10 сек")
        self._dismiss_pill.setObjectName("ValuePill")
        slider_top.addWidget(lbl_dis_title)
        slider_top.addStretch(1)
        slider_top.addWidget(self._dismiss_pill)
        pos_box.addLayout(slider_top)

        self._slider_dismiss = QSlider(Qt.Orientation.Horizontal)
        self._slider_dismiss.setRange(3, 60)
        self._slider_dismiss.valueChanged.connect(lambda v: self._dismiss_pill.setText(f"{v} сек"))
        pos_box.addWidget(self._slider_dismiss)

        pos_box.addWidget(_make_divider())

        self._sw_hover_pause = ToggleSwitch()
        pos_box.addLayout(
            _make_setting_row(
                "Пауза таймера при наведении мыши",
                "Пока курсор находится над виджетом, обратный отсчёт останавливается",
                self._sw_hover_pause,
            )
        )
        layout.addWidget(card_pos)

        layout.addStretch(1)
        return page

    # --- Page 3: Timers (TTL presets) ---

    def _build_timers_page(self) -> QWidget:
        page, layout = self._create_page_shell(
            "Таймеры удаления",
            "Настройте оба пресета кнопок и выберите срок жизни по умолчанию",
        )

        self._picker_p0, card_p0 = self._build_preset_card(
            "КНОПКА 1 (ЛЕВАЯ)",
            "Короткий срок для быстрых пересылок",
            chips=[("5 мин", 5, 0), ("15 мин", 15, 0), ("30 мин", 30, 0), ("1 час", 1, 1)],
        )
        self._picker_p1, card_p1 = self._build_preset_card(
            "КНОПКА 2 (ПРАВАЯ)",
            "Длинный срок для задач на день или неделю",
            chips=[("1 час", 1, 1), ("6 часов", 6, 1), ("24 часа", 24, 1), ("3 дня", 3, 2), ("7 дней", 7, 2)],
        )
        layout.addWidget(card_p0)
        layout.addWidget(card_p1)

        # Default preset segmented selector
        card_def, def_box = _make_card()
        hdr_d = QLabel("ТАЙМЕР ПО УМОЛЧАНИЮ (АВТОСКРЫТИЕ И DND)")
        hdr_d.setObjectName("CardHeader")
        def_box.addWidget(hdr_d)

        seg_row = QHBoxLayout()
        seg_row.setSpacing(8)
        self._default_group = QButtonGroup(self)
        self._default_group.setExclusive(True)

        self._seg_btn_0 = QPushButton("Кнопка 1")
        self._seg_btn_0.setProperty("class", "SegmentBtn")
        self._seg_btn_0.setCheckable(True)
        self._seg_btn_0.setCursor(Qt.CursorShape.PointingHandCursor)

        self._seg_btn_1 = QPushButton("Кнопка 2")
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
        header: str,
        desc: str,
        chips: list[tuple[str, int, int]],
    ) -> tuple[DurationPicker, QFrame]:
        card, box = _make_card()
        lbl_h = QLabel(header)
        lbl_h.setObjectName("CardHeader")
        box.addWidget(lbl_h)

        top = QHBoxLayout()
        top.setSpacing(12)

        lbl_d = QLabel(desc)
        lbl_d.setObjectName("SettingRowDesc")
        lbl_d.setWordWrap(True)

        picker = DurationPicker(card)

        top.addWidget(lbl_d, stretch=1)
        top.addWidget(picker)
        box.addLayout(top)

        chips_row = QHBoxLayout()
        chips_row.setSpacing(6)
        chip_buttons: list[tuple[QPushButton, int]] = []
        for chip_label, val, unit_idx in chips:
            chip_secs = val * _UNIT_ITEMS[unit_idx][1]
            chip = QPushButton(chip_label)
            chip.setProperty("class", "ChipBtn")
            chip.setCheckable(True)
            chip.setCursor(Qt.CursorShape.PointingHandCursor)
            chip.clicked.connect(
                lambda _=False, p=picker, v=val, ui=unit_idx: p.set_value_and_unit(v, ui)
            )
            chips_row.addWidget(chip)
            chip_buttons.append((chip, chip_secs))
        chips_row.addStretch(1)
        box.addLayout(chips_row)

        def _sync_chips(total_secs: int) -> None:
            for btn, secs in chip_buttons:
                btn.setChecked(total_secs == secs)

        picker.duration_changed.connect(_sync_chips)
        return picker, card

    # --- Page 4: Hotkeys ---

    def _build_hotkeys_page(self) -> QWidget:
        page, layout = self._create_page_shell(
            "Горячие клавиши",
            "Быстрое управление карточкой и глобальный вызов очереди",
        )

        card_top, top_box = _make_card()
        self._sw_hotkeys = ToggleSwitch()
        top_box.addLayout(
            _make_setting_row(
                "Включить горячие клавиши",
                "Активирует глобальный хоткей очереди и сочетания клавиш пока виден виджет",
                self._sw_hotkeys,
            )
        )
        top_box.addWidget(_make_divider())

        self._hotkey_edit = QLineEdit()
        self._hotkey_edit.setPlaceholderText("Ctrl+Alt+S")
        self._hotkey_edit.setFixedWidth(156)
        self._hotkey_edit.setAlignment(Qt.AlignmentFlag.AlignCenter)
        top_box.addLayout(
            _make_setting_row(
                "Открыть окно очереди (глобально)",
                "Работает из любого приложения (например, Ctrl+Alt+S или Ctrl+Shift+Q)",
                self._hotkey_edit,
            )
        )
        layout.addWidget(card_top)

        # Cheat-sheet card with keycap badges
        card_map, map_box = _make_card()
        hdr = QLabel("СОЧЕТАНИЯ ПОКА ОТКРЫТ ВИДЖЕТ")
        hdr.setObjectName("CardHeader")
        map_box.addWidget(hdr)

        grid = QGridLayout()
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(8)

        bindings = [
            ("Alt + 1", "1", "Назначить таймер кнопки 1"),
            ("Alt + 2", "2", "Назначить таймер кнопки 2"),
            ("Alt + 3", "3", "Оставить навсегда + быстрое имя"),
            ("Alt + Del", "Del", "Удалить скриншот в корзину"),
            ("Alt + C", "C", "OCR — скопировать текст с картинки"),
            ("—", "Esc", "Скрыть и назначить авто-таймер"),
        ]
        for row_idx, (global_k, focus_k, desc) in enumerate(bindings):
            k_global = QLabel(global_k)
            k_global.setObjectName("KeyCap")
            k_global.setAlignment(Qt.AlignmentFlag.AlignCenter)

            k_focus = QLabel(focus_k)
            k_focus.setObjectName("KeyCap")
            k_focus.setAlignment(Qt.AlignmentFlag.AlignCenter)

            lbl_desc = QLabel(desc)
            lbl_desc.setObjectName("SettingRowDesc")

            grid.addWidget(k_global, row_idx, 0)
            grid.addWidget(k_focus, row_idx, 1)
            grid.addWidget(lbl_desc, row_idx, 2)

        grid.setColumnStretch(2, 1)
        map_box.addLayout(grid)
        layout.addWidget(card_map)

        layout.addStretch(1)
        return page

    @staticmethod
    def _create_page_shell(title: str, subtitle: str) -> tuple[QWidget, QVBoxLayout]:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 20, 24, 16)
        layout.setSpacing(14)

        lbl_t = QLabel(title)
        lbl_t.setObjectName("PageTitle")
        lbl_s = QLabel(subtitle)
        lbl_s.setObjectName("PageSubtitle")

        head = QVBoxLayout()
        head.setSpacing(2)
        head.addWidget(lbl_t)
        head.addWidget(lbl_s)
        layout.addLayout(head)
        return page, layout

    # --- Theme & state syncing ---

    def apply_theme(self, theme_setting: str) -> None:
        resolved = resolve_theme(theme_setting)
        self.setStyleSheet(get_dialog_stylesheet(theme_setting))
        for card in self._theme_cards.values():
            card.set_host_theme(resolved)
        self._corner_picker.set_host_theme(resolved)

    def _preview_theme(self, mode: str) -> None:
        self._selected_theme = mode
        self.apply_theme(mode)

    def _on_corner_changed(self, corner: str) -> None:
        self._corner_value_label.setText(_CORNER_LABELS.get(corner, corner))

    def _update_default_segment_labels(self) -> None:
        sec_0 = self._picker_p0.total_seconds()
        sec_1 = self._picker_p1.total_seconds()
        self._seg_btn_0.setText(f"Кнопка 1  ({format_ttl_label(sec_0)})")
        self._seg_btn_1.setText(f"Кнопка 2  ({format_ttl_label(sec_1)})")

    def load_from_config(self, config: AppConfig) -> None:
        self._config = config
        self._selected_theme = config.theme
        self.apply_theme(config.theme)

        self._watch_dir_edit.setText(config.watch_dir)
        self._sw_autostart.setChecked(is_autostart_enabled())
        self._sw_dnd_auto.setChecked(config.dnd_fullscreen_auto)

        if config.theme in self._theme_cards:
            self._theme_cards[config.theme].setChecked(True)

        self._corner_picker.set_corner(config.popup_corner)
        self._on_corner_changed(config.popup_corner)

        self._slider_dismiss.setValue(config.auto_dismiss_seconds)
        self._dismiss_pill.setText(f"{config.auto_dismiss_seconds} сек")
        self._sw_hover_pause.setChecked(config.pause_on_hover)

        self._picker_p0.set_total_seconds(config.ttl_presets[0].seconds)
        self._picker_p1.set_total_seconds(config.ttl_presets[1].seconds)

        if config.default_preset_index == 0:
            self._seg_btn_0.setChecked(True)
        else:
            self._seg_btn_1.setChecked(True)
        self._update_default_segment_labels()

        self._sw_hotkeys.setChecked(config.hotkeys_enabled)
        self._hotkey_edit.setText(config.global_queue_hotkey)

    def _browse_folder(self) -> None:
        selected = QFileDialog.getExistingDirectory(
            self,
            "Выберите папку со скриншотами",
            self._watch_dir_edit.text() or str(Path.home()),
        )
        if selected:
            self._watch_dir_edit.setText(str(Path(selected).resolve()))

    def _open_watch_dir(self) -> None:
        folder = Path(self._watch_dir_edit.text() or self._config.watch_dir)
        folder.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))

    def _cancel_clicked(self) -> None:
        # Revert any live theme preview before closing
        self.apply_theme(self._config.theme)
        self.reject()

    def _save_clicked(self) -> None:
        hotkey_str = self._hotkey_edit.text().strip() or "Ctrl+Alt+S"
        if self._sw_hotkeys.isChecked() and parse_hotkey_string(hotkey_str) is None:
            QMessageBox.warning(
                self,
                "Некорректная комбинация клавиш",
                f"Не удалось распознать комбинацию «{hotkey_str}».\n"
                "Используйте формат вида Ctrl+Alt+S или Ctrl+Shift+Q.",
            )
            return

        desired_autostart = self._sw_autostart.isChecked()
        if desired_autostart != is_autostart_enabled():
            ok, err = set_autostart(desired_autostart)
            if not ok:
                QMessageBox.warning(
                    self,
                    "Автозагрузка",
                    f"Не удалось обновить автозагрузку:\n{err}",
                )

        sec_0 = self._picker_p0.total_seconds()
        sec_1 = self._picker_p1.total_seconds()
        presets = [
            TtlPreset(label=format_ttl_label(sec_0), seconds=sec_0),
            TtlPreset(label=format_ttl_label(sec_1), seconds=sec_1),
        ]

        updated = replace(
            self._config,
            watch_dir=self._watch_dir_edit.text().strip() or self._config.watch_dir,
            auto_dismiss_seconds=int(self._slider_dismiss.value()),
            ttl_presets=presets,
            default_preset_index=0 if self._seg_btn_0.isChecked() else 1,
            popup_corner=self._corner_picker.corner(),
            theme=self._selected_theme,
            pause_on_hover=self._sw_hover_pause.isChecked(),
            dnd_fullscreen_auto=self._sw_dnd_auto.isChecked(),
            hotkeys_enabled=self._sw_hotkeys.isChecked(),
            global_queue_hotkey=hotkey_str,
        )
        self.settings_saved.emit(updated)
        self.accept()
