"""Theme detection, color tokens, and QSS templates for Screenly."""

from __future__ import annotations

import sys

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QGuiApplication

UI_FONT_FAMILY = '"Segoe UI Variable Text", "Segoe UI", "SF Pro Text", sans-serif'
MONO_FONT_FAMILY = '"Cascadia Mono", "Consolas", monospace'


def detect_system_theme() -> str:
    try:
        scheme = QGuiApplication.styleHints().colorScheme()
        if scheme == Qt.ColorScheme.Dark:
            return "dark"
        if scheme == Qt.ColorScheme.Light:
            return "light"
    except Exception:
        pass

    if sys.platform == "win32":
        try:
            import winreg

            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
            ) as key:
                apps_use_light, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
                return "light" if int(apps_use_light) == 1 else "dark"
        except Exception:
            pass

    return "dark"


def resolve_theme(theme_setting: str) -> str:
    if theme_setting in ("dark", "light"):
        return theme_setting
    return detect_system_theme()


DARK_TOKENS: dict[str, str] = {
    "ui_font": UI_FONT_FAMILY,
    "mono_font": MONO_FONT_FAMILY,
    "deepest": "#0F0F10",
    "bg": "#141415",
    "card": "#19191B",
    "card_alt": "#161618",
    "popup_bg": "rgba(25, 25, 27, 250)",
    "popup_border": "rgba(237, 237, 237, 24)",
    "raised": "#232325",
    "raised_hover": "#2B2B2E",
    "raised_pressed": "#1F1F22",
    "nav_hover": "#19191B",
    "nav_checked_bg": "#232325",
    "nav_checked_border": "rgba(237, 237, 237, 24)",
    "input_bg": "#0F0F10",
    "input_border": "rgba(237, 237, 237, 22)",
    "stepper_btn_bg": "#19191B",
    "stepper_btn_hover": "#232325",
    "stepper_btn_pressed": "#2B2B2E",
    "unit_hover": "#19191B",
    "segment_bg": "#141415",
    "keycap_bg": "#141415",
    "keycap_border": "rgba(237, 237, 237, 26)",
    "keycap_bottom": "rgba(237, 237, 237, 36)",
    "slider_handle_bg": "#EDEDED",
    "slider_handle_border": "#19191B",
    "slider_handle_hover": "#FFFFFF",
    "table_header_bg": "#141415",
    "table_header_text": "#85858B",
    "table_row_hover": "rgba(237, 237, 237, 10)",
    "table_row_border": "rgba(237, 237, 237, 12)",
    "btn_bg": "#232325",
    "btn_disabled_bg": "#19191B",
    "btn_disabled_text": "#5C5C62",
    "btn_disabled_border": "rgba(237, 237, 237, 12)",
    "primary_bg": "#EDEDED",
    "primary_text": "#141415",
    "primary_hover": "#FFFFFF",
    "primary_pressed": "#DCDCE0",
    "text_primary": "#EDEDED",
    "text_secondary": "#A1A1A6",
    "text_muted": "#85858B",
    "accent": "#4A90D9",
    "accent_text": "#EDEDED",
    "accent_soft": "rgba(74, 144, 217, 30)",
    "accent_soft_strong": "rgba(74, 144, 217, 36)",
    "accent_soft_hover": "rgba(74, 144, 217, 48)",
    "accent_border": "rgba(74, 144, 217, 125)",
    "accent_border_strong": "rgba(74, 144, 217, 145)",
    "accent_border_hover": "rgba(74, 144, 217, 165)",
    "positive": "#4CC38A",
    "positive_soft": "rgba(76, 195, 138, 28)",
    "positive_border": "rgba(76, 195, 138, 95)",
    "positive_text": "#86E1B4",
    "warning": "#D49B42",
    "warning_soft": "rgba(212, 155, 66, 28)",
    "warning_border": "rgba(212, 155, 66, 90)",
    "warning_text": "#E7BC73",
    "negative": "#E5484D",
    "negative_soft": "rgba(229, 72, 77, 28)",
    "negative_border": "rgba(229, 72, 77, 100)",
    "negative_text": "#F39A9D",
    "hairline": "rgba(237, 237, 237, 20)",
    "hairline_soft": "rgba(237, 237, 237, 16)",
    "hairline_strong": "rgba(237, 237, 237, 38)",
    "extend_bg": "#19191B",
    "rename_bg": "#141415",
    "rename_skip_bg": "#232325",
}

LIGHT_TOKENS: dict[str, str] = {
    "ui_font": UI_FONT_FAMILY,
    "mono_font": MONO_FONT_FAMILY,
    "deepest": "#F4F4F5",
    "bg": "#FAFAFA",
    "card": "#FFFFFF",
    "card_alt": "#FAFAFA",
    "popup_bg": "rgba(255, 255, 255, 252)",
    "popup_border": "rgba(23, 23, 23, 26)",
    "raised": "#F4F4F5",
    "raised_hover": "#EAEAEF",
    "raised_pressed": "#E2E2E7",
    "nav_hover": "rgba(23, 23, 23, 12)",
    "nav_checked_bg": "#FFFFFF",
    "nav_checked_border": "rgba(23, 23, 23, 24)",
    "input_bg": "#FFFFFF",
    "input_border": "rgba(23, 23, 23, 28)",
    "stepper_btn_bg": "#FFFFFF",
    "stepper_btn_hover": "#EAEAEF",
    "stepper_btn_pressed": "#DFDFE6",
    "unit_hover": "rgba(23, 23, 23, 12)",
    "segment_bg": "#FAFAFA",
    "keycap_bg": "#F4F4F5",
    "keycap_border": "rgba(23, 23, 23, 28)",
    "keycap_bottom": "rgba(23, 23, 23, 42)",
    "slider_handle_bg": "#FFFFFF",
    "slider_handle_border": "#2563A8",
    "slider_handle_hover": "#FFFFFF",
    "table_header_bg": "#F4F4F5",
    "table_header_text": "#525252",
    "table_row_hover": "rgba(23, 23, 23, 8)",
    "table_row_border": "rgba(23, 23, 23, 12)",
    "btn_bg": "#FFFFFF",
    "btn_disabled_bg": "#FAFAFA",
    "btn_disabled_text": "#A1A1A6",
    "btn_disabled_border": "rgba(23, 23, 23, 14)",
    "primary_bg": "#171717",
    "primary_text": "#FFFFFF",
    "primary_hover": "#2E2E32",
    "primary_pressed": "#3F3F46",
    "text_primary": "#171717",
    "text_secondary": "#525252",
    "text_muted": "#737373",
    "accent": "#2563A8",
    "accent_text": "#1D4E89",
    "accent_soft": "rgba(37, 99, 168, 22)",
    "accent_soft_strong": "rgba(37, 99, 168, 24)",
    "accent_soft_hover": "rgba(37, 99, 168, 36)",
    "accent_border": "rgba(37, 99, 168, 105)",
    "accent_border_strong": "rgba(37, 99, 168, 130)",
    "accent_border_hover": "rgba(37, 99, 168, 150)",
    "positive": "#16A34A",
    "positive_soft": "rgba(22, 163, 74, 22)",
    "positive_border": "rgba(22, 163, 74, 90)",
    "positive_text": "#15803D",
    "warning": "#B45309",
    "warning_soft": "rgba(180, 83, 9, 22)",
    "warning_border": "rgba(180, 83, 9, 90)",
    "warning_text": "#92400E",
    "negative": "#DC2626",
    "negative_soft": "rgba(220, 38, 38, 20)",
    "negative_border": "rgba(220, 38, 38, 95)",
    "negative_text": "#B91C1C",
    "hairline": "rgba(23, 23, 23, 22)",
    "hairline_soft": "rgba(23, 23, 23, 16)",
    "hairline_strong": "rgba(23, 23, 23, 44)",
    "extend_bg": "#FAFAFA",
    "rename_bg": "#FAFAFA",
    "rename_skip_bg": "#FFFFFF",
}


def get_theme_tokens(theme_setting: str) -> dict[str, str]:
    return LIGHT_TOKENS if resolve_theme(theme_setting) == "light" else DARK_TOKENS


_POPUP_TEMPLATE = """
QWidget {
    font-family: %(ui_font)s;
}

QFrame#PopupCard {
    background-color: %(popup_bg)s;
    border: 1px solid %(popup_border)s;
    border-radius: 20px;
}

QLabel#TitleLabel {
    color: %(text_primary)s;
    font-size: 13px;
    font-weight: 500;
}

QLabel#SubtitleLabel {
    color: %(text_muted)s;
    font-family: %(mono_font)s;
    font-size: 11px;
    font-weight: 400;
}

QLabel#SubtitleLabel[paused="true"] {
    color: %(warning)s;
}

QLabel#QueueBadge {
    background-color: %(raised)s;
    color: %(text_secondary)s;
    border: 1px solid %(hairline)s;
    border-radius: 6px;
    padding: 4px 8px;
    font-family: %(mono_font)s;
    font-size: 11px;
    font-weight: 500;
}

QPushButton#BtnPin {
    background-color: %(raised)s;
    color: %(text_secondary)s;
    border: 1px solid %(hairline)s;
    border-radius: 6px;
    padding: 4px 6px;
    min-height: 20px;
    min-width: 20px;
}

QPushButton#BtnPin:hover {
    background-color: %(raised_hover)s;
    border-color: %(hairline_strong)s;
    color: %(text_primary)s;
}

QPushButton#BtnPin:pressed {
    background-color: %(raised_pressed)s;
}

QPushButton#BatchBtn {
    background-color: %(raised)s;
    color: %(text_secondary)s;
    border: 1px solid %(hairline)s;
    border-radius: 6px;
    padding: 4px 8px;
    min-height: 20px;
    font-family: %(mono_font)s;
    font-size: 11px;
    font-weight: 500;
}

QPushButton#BatchBtn:hover {
    background-color: %(raised_hover)s;
    border-color: %(hairline_strong)s;
    color: %(text_primary)s;
}

QPushButton#BatchBtn:checked {
    background-color: %(accent_soft_strong)s;
    border-color: %(accent_border_strong)s;
    color: %(accent_text)s;
}

QPushButton#BtnOcr {
    background-color: %(raised)s;
    color: %(text_secondary)s;
    border: 1px solid %(hairline)s;
    border-radius: 6px;
    padding: 4px 10px;
    min-height: 20px;
    font-size: 12px;
    font-weight: 500;
}

QPushButton#BtnOcr:hover {
    background-color: %(raised_hover)s;
    border-color: %(hairline_strong)s;
    color: %(text_primary)s;
}

QPushButton#BtnOcr:pressed {
    background-color: %(raised_pressed)s;
}

QPushButton#BtnOcr[state="success"] {
    background-color: %(positive_soft)s;
    border-color: %(positive_border)s;
    color: %(positive_text)s;
}

QPushButton#BtnOcr[state="warn"] {
    background-color: %(warning_soft)s;
    border-color: %(warning_border)s;
    color: %(warning_text)s;
}

QProgressBar#CountdownBar {
    background-color: %(hairline_soft)s;
    border: none;
    border-radius: 1px;
    max-height: 2px;
    min-height: 2px;
}

QProgressBar#CountdownBar::chunk {
    background-color: %(accent)s;
    border-radius: 1px;
}

QProgressBar#CountdownBar[paused="true"]::chunk {
    background-color: %(warning)s;
}

QPushButton[class="ActionBtn"] {
    background-color: %(raised)s;
    color: %(text_primary)s;
    border: 1px solid %(hairline)s;
    border-radius: 8px;
    padding: 8px 12px;
    min-height: 18px;
    font-size: 12px;
    font-weight: 500;
    text-align: left;
}

QPushButton[class="ActionBtn"]:hover {
    background-color: %(raised_hover)s;
    border-color: %(hairline_strong)s;
}

QPushButton[class="ActionBtn"]:pressed {
    background-color: %(raised_pressed)s;
}

QPushButton[defaultPreset="true"] {
    background-color: %(accent_soft)s;
    border: 1px solid %(accent_border)s;
    color: %(text_primary)s;
}

QPushButton[defaultPreset="true"]:hover {
    background-color: %(accent_soft_hover)s;
    border-color: %(accent_border_hover)s;
}

QPushButton#BtnDelete {
    color: %(text_secondary)s;
}

QPushButton#BtnDelete:hover {
    background-color: %(negative_soft)s;
    border-color: %(negative_border)s;
    color: %(negative_text)s;
}

QFrame#RenamePanel {
    background-color: %(rename_bg)s;
    border: 1px solid %(hairline)s;
    border-radius: 8px;
}

QLabel#RenameHint {
    color: %(text_secondary)s;
    font-size: 12px;
    font-weight: 500;
}

QLabel#RenameExtLabel {
    color: %(text_muted)s;
    font-family: %(mono_font)s;
    font-size: 12px;
}

QLineEdit#RenameInput {
    background-color: %(input_bg)s;
    color: %(text_primary)s;
    border: 1px solid %(input_border)s;
    border-radius: 6px;
    padding: 6px 8px;
    font-size: 12px;
}

QLineEdit#RenameInput:focus {
    border-color: %(accent)s;
}

QPushButton#BtnRenameSave {
    background-color: %(primary_bg)s;
    color: %(primary_text)s;
    border: none;
    border-radius: 6px;
    padding: 6px 12px;
    font-size: 12px;
    font-weight: 500;
}

QPushButton#BtnRenameSave:hover {
    background-color: %(primary_hover)s;
}

QPushButton#BtnRenameSkip {
    background-color: %(rename_skip_bg)s;
    color: %(text_secondary)s;
    border: 1px solid %(hairline)s;
    border-radius: 6px;
    padding: 6px 12px;
    font-size: 12px;
    font-weight: 400;
}

QPushButton#BtnRenameSkip:hover {
    background-color: %(raised_hover)s;
    color: %(text_primary)s;
}
"""

_DIALOG_TEMPLATE = """
QDialog {
    background-color: %(bg)s;
    color: %(text_primary)s;
    font-family: %(ui_font)s;
}

QFrame#SettingsSidebar {
    background-color: %(deepest)s;
    border-right: 1px solid %(hairline)s;
}

QFrame#SettingsFooter {
    background-color: %(bg)s;
    border-top: 1px solid %(hairline)s;
}

QLabel#BrandTitle {
    color: %(text_primary)s;
    font-size: 15px;
    font-weight: 600;
}

QLabel#VersionBadge {
    background-color: transparent;
    color: %(text_muted)s;
    border: none;
    padding: 0px;
    font-family: %(mono_font)s;
    font-size: 11px;
    font-weight: 400;
}

QPushButton[class="NavBtn"] {
    background-color: transparent;
    color: %(text_secondary)s;
    border: 1px solid transparent;
    border-radius: 8px;
    padding: 8px 12px;
    min-height: 20px;
    text-align: left;
    font-size: 13px;
    font-weight: 400;
}

QPushButton[class="NavBtn"]:hover {
    background-color: %(nav_hover)s;
    color: %(text_primary)s;
}

QPushButton[class="NavBtn"]:checked {
    background-color: %(nav_checked_bg)s;
    border: 1px solid %(nav_checked_border)s;
    color: %(text_primary)s;
    font-weight: 500;
}

QLabel#PageTitle {
    color: %(text_primary)s;
    font-size: 20px;
    font-weight: 500;
}

QLabel#PageSubtitle {
    color: %(text_secondary)s;
    font-size: 13px;
    font-weight: 400;
}

QFrame#SettingCard,
QFrame#PreviewPanel {
    background-color: %(card)s;
    border: 1px solid %(hairline)s;
    border-radius: 12px;
}

QFrame#SettingDivider {
    background-color: %(hairline_soft)s;
    max-height: 1px;
    min-height: 1px;
}

QLabel#CardHeader,
QLabel#SettingRowTitle,
QLabel#PreviewTitle {
    color: %(text_primary)s;
    font-size: 13px;
    font-weight: 500;
}

QLabel#SettingRowDesc,
QLabel#TableColHeader,
QLabel#HintLabel,
QLabel#DialogSubtitle {
    color: %(text_muted)s;
    font-size: 12px;
    font-weight: 400;
}

QLabel#PreviewMeta {
    color: %(text_muted)s;
    font-family: %(mono_font)s;
    font-size: 11px;
    font-weight: 400;
}

QLabel#ValuePill {
    background-color: %(raised)s;
    color: %(text_primary)s;
    border: 1px solid %(hairline)s;
    border-radius: 6px;
    padding: 4px 8px;
    font-family: %(mono_font)s;
    font-size: 12px;
    font-weight: 500;
}

QLabel#KeyCap {
    background-color: %(keycap_bg)s;
    color: %(text_primary)s;
    border: 1px solid %(keycap_border)s;
    border-bottom: 2px solid %(keycap_bottom)s;
    border-radius: 4px;
    padding: 2px 8px;
    font-family: %(mono_font)s;
    font-size: 11px;
    font-weight: 500;
}

QLabel#KeyCapMuted {
    color: %(text_muted)s;
    font-family: %(mono_font)s;
    font-size: 11px;
}

QPushButton[class="ChipBtn"] {
    background-color: %(raised)s;
    color: %(text_secondary)s;
    border: 1px solid %(hairline)s;
    border-radius: 6px;
    padding: 4px 10px;
    min-height: 20px;
    font-family: %(mono_font)s;
    font-size: 12px;
    font-weight: 400;
}

QPushButton[class="ChipBtn"]:hover {
    background-color: %(raised_hover)s;
    border-color: %(hairline_strong)s;
    color: %(text_primary)s;
}

QPushButton[class="ChipBtn"]:checked {
    background-color: %(accent_soft)s;
    border-color: %(accent_border_strong)s;
    color: %(accent_text)s;
    font-weight: 500;
}

QFrame#StepperBox,
QFrame#UnitPill {
    background-color: %(deepest)s;
    border: 1px solid %(hairline)s;
    border-radius: 8px;
}

QFrame#StepperBox:hover {
    border-color: %(hairline_strong)s;
}

QPushButton[class="StepperBtn"] {
    background-color: %(stepper_btn_bg)s;
    color: %(text_primary)s;
    border: none;
    border-radius: 6px;
    padding: 0px;
    font-size: 15px;
    font-weight: 400;
}

QPushButton[class="StepperBtn"]:hover {
    background-color: %(stepper_btn_hover)s;
}

QPushButton[class="StepperBtn"]:pressed {
    background-color: %(stepper_btn_pressed)s;
}

QSpinBox#StepperSpin {
    background-color: transparent;
    color: %(text_primary)s;
    border: none;
    padding: 0px 4px;
    font-family: %(mono_font)s;
    font-size: 13px;
    font-weight: 500;
}

QPushButton[class="UnitBtn"] {
    background-color: transparent;
    color: %(text_secondary)s;
    border: none;
    border-radius: 6px;
    padding: 4px 10px;
    font-size: 12px;
    font-weight: 400;
}

QPushButton[class="UnitBtn"]:hover {
    color: %(text_primary)s;
    background-color: %(unit_hover)s;
}

QPushButton[class="UnitBtn"]:checked {
    background-color: %(accent)s;
    color: #FFFFFF;
    font-weight: 500;
}

QPushButton[class="SegmentBtn"] {
    background-color: %(segment_bg)s;
    color: %(text_secondary)s;
    border: 1px solid %(hairline)s;
    border-radius: 8px;
    padding: 8px 12px;
    min-height: 20px;
    font-size: 13px;
    font-weight: 400;
}

QPushButton[class="SegmentBtn"]:hover {
    color: %(text_primary)s;
    border-color: %(hairline_strong)s;
}

QPushButton[class="SegmentBtn"]:checked {
    background-color: %(accent_soft)s;
    border-color: %(accent_border_strong)s;
    color: %(accent_text)s;
    font-weight: 500;
}

QSlider::groove:horizontal {
    height: 4px;
    background: %(hairline)s;
    border-radius: 2px;
}

QSlider::sub-page:horizontal {
    background: %(accent)s;
    border-radius: 2px;
}

QSlider::handle:horizontal {
    background: %(slider_handle_bg)s;
    border: 2px solid %(slider_handle_border)s;
    width: 14px;
    height: 14px;
    margin: -6px 0;
    border-radius: 8px;
}

QSlider::handle:horizontal:hover {
    background: %(slider_handle_hover)s;
}

QLabel#DialogTitle {
    color: %(text_primary)s;
    font-size: 18px;
    font-weight: 500;
}

QLabel#EmptyState {
    color: %(text_muted)s;
    font-size: 13px;
    padding: 40px 24px;
}

QLineEdit, QSpinBox, QComboBox {
    background-color: %(input_bg)s;
    color: %(text_primary)s;
    border: 1px solid %(input_border)s;
    border-radius: 8px;
    padding: 6px 12px;
    min-height: 22px;
    font-size: 13px;
}

QLineEdit:focus, QSpinBox:focus, QComboBox:focus {
    border-color: %(accent)s;
}

QLineEdit#HotkeyInput {
    font-family: %(mono_font)s;
    font-size: 12px;
}

QComboBox QAbstractItemView {
    background-color: %(card)s;
    color: %(text_primary)s;
    border: 1px solid %(hairline)s;
    selection-background-color: %(raised)s;
    selection-color: %(text_primary)s;
}

QTableWidget {
    background-color: %(card)s;
    alternate-background-color: %(card_alt)s;
    border: 1px solid %(hairline)s;
    border-radius: 12px;
    gridline-color: transparent;
    color: %(text_primary)s;
    selection-background-color: %(accent_soft_strong)s;
    selection-color: %(text_primary)s;
    outline: none;
    font-size: 13px;
}

QTableWidget::item {
    padding: 8px 12px;
    border-bottom: 1px solid %(table_row_border)s;
}

QTableWidget::item:hover {
    background-color: %(table_row_hover)s;
}

QTableWidget::item:selected {
    background-color: %(accent_soft_strong)s;
    color: %(text_primary)s;
}

QHeaderView::section {
    background-color: %(table_header_bg)s;
    color: %(table_header_text)s;
    border: none;
    border-bottom: 1px solid %(hairline)s;
    padding: 10px 12px;
    font-size: 12px;
    font-weight: 500;
    text-align: left;
}

QPushButton {
    background-color: %(btn_bg)s;
    color: %(text_primary)s;
    border: 1px solid %(hairline)s;
    border-radius: 8px;
    padding: 7px 14px;
    min-height: 20px;
    font-size: 13px;
    font-weight: 400;
}

QPushButton:hover {
    background-color: %(raised_hover)s;
    border-color: %(hairline_strong)s;
}

QPushButton:pressed {
    background-color: %(raised_pressed)s;
}

QPushButton:focus {
    border-color: %(accent)s;
}

QPushButton:disabled {
    background-color: %(btn_disabled_bg)s;
    color: %(btn_disabled_text)s;
    border-color: %(btn_disabled_border)s;
}

QPushButton#PrimaryBtn {
    background-color: %(primary_bg)s;
    border: 1px solid %(primary_bg)s;
    color: %(primary_text)s;
    font-weight: 500;
    padding: 7px 18px;
}

QPushButton#PrimaryBtn:hover {
    background-color: %(primary_hover)s;
    border-color: %(primary_hover)s;
}

QPushButton#PrimaryBtn:pressed {
    background-color: %(primary_pressed)s;
}

QPushButton#RowOpenBtn,
QPushButton#RowKeepBtn,
QPushButton#RowDeleteBtn {
    background-color: %(raised)s;
    border: 1px solid %(hairline)s;
    border-radius: 6px;
    padding: 4px 10px;
    min-height: 20px;
    font-size: 12px;
    font-weight: 400;
    color: %(text_secondary)s;
}

QPushButton#RowOpenBtn:hover {
    background-color: %(raised_hover)s;
    border-color: %(hairline_strong)s;
    color: %(text_primary)s;
}

QPushButton#RowKeepBtn:hover {
    background-color: %(positive_soft)s;
    border-color: %(positive_border)s;
    color: %(positive_text)s;
}

QPushButton#RowDeleteBtn:hover {
    background-color: %(negative_soft)s;
    border-color: %(negative_border)s;
    color: %(negative_text)s;
}

QPushButton#RowExtendBtn {
    background-color: %(extend_bg)s;
    border: 1px solid %(hairline)s;
    border-radius: 6px;
    padding: 4px 8px;
    min-height: 20px;
    font-family: %(mono_font)s;
    font-size: 11px;
    font-weight: 400;
    color: %(text_secondary)s;
}

QPushButton#RowExtendBtn:hover {
    background-color: %(accent_soft)s;
    border-color: %(accent_border)s;
    color: %(accent_text)s;
}
"""

POPUP_STYLESHEET = _POPUP_TEMPLATE % DARK_TOKENS
DIALOG_STYLESHEET = _DIALOG_TEMPLATE % DARK_TOKENS
_POPUP_LIGHT = _POPUP_TEMPLATE % LIGHT_TOKENS
_DIALOG_LIGHT = _DIALOG_TEMPLATE % LIGHT_TOKENS


def get_popup_stylesheet(theme_setting: str) -> str:
    return _POPUP_LIGHT if resolve_theme(theme_setting) == "light" else POPUP_STYLESHEET


def get_dialog_stylesheet(theme_setting: str) -> str:
    return _DIALOG_LIGHT if resolve_theme(theme_setting) == "light" else DIALOG_STYLESHEET
