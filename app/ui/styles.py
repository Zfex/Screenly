"""Graphite + cool steel blue dark/light QSS themes and shared color tokens for Screenly."""

from __future__ import annotations

import sys

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QGuiApplication

UI_FONT_FAMILY = '"Segoe UI Variable Text", "Segoe UI", "SF Pro Text", sans-serif'
MONO_FONT_FAMILY = '"Cascadia Mono", "Consolas", monospace'


def detect_system_theme() -> str:
    """Detect whether the OS is currently using 'dark' or 'light' theme."""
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
    """Resolve 'system' | 'dark' | 'light' into 'dark' or 'light'."""
    if theme_setting in ("dark", "light"):
        return theme_setting
    return detect_system_theme()


DARK_TOKENS: dict[str, str] = {
    "deepest": "#0F0F10",
    "bg": "#141415",
    "card": "#19191B",
    "raised": "#232325",
    "raised_hover": "#2B2B2E",
    "text_primary": "#EDEDED",
    "text_secondary": "#A1A1A6",
    "text_muted": "#85858B",
    "accent": "#4A90D9",
    "accent_text": "#7CB4EC",
    "positive": "#4CC38A",
    "warning": "#D49B42",
    "negative": "#E5484D",
    "hairline": "rgba(237, 237, 237, 20)",
    "hairline_strong": "rgba(237, 237, 237, 38)",
}

LIGHT_TOKENS: dict[str, str] = {
    "deepest": "#F4F4F5",
    "bg": "#FAFAFA",
    "card": "#FFFFFF",
    "raised": "#F4F4F5",
    "raised_hover": "#EAEAEF",
    "text_primary": "#171717",
    "text_secondary": "#525252",
    "text_muted": "#737373",
    "accent": "#2563A8",
    "accent_text": "#1D4E89",
    "positive": "#16A34A",
    "warning": "#B45309",
    "negative": "#DC2626",
    "hairline": "rgba(23, 23, 23, 22)",
    "hairline_strong": "rgba(23, 23, 23, 44)",
}


def get_theme_tokens(theme_setting: str) -> dict[str, str]:
    """Return the resolved token dictionary for custom-painted controls and icons."""
    return LIGHT_TOKENS if resolve_theme(theme_setting) == "light" else DARK_TOKENS


_POPUP_DARK = f"""
QWidget {{
    font-family: {UI_FONT_FAMILY};
}}

QFrame#PopupCard {{
    background-color: rgba(25, 25, 27, 250);
    border: 1px solid rgba(237, 237, 237, 24);
    border-radius: 20px;
}}

QLabel#TitleLabel {{
    color: #EDEDED;
    font-size: 13px;
    font-weight: 500;
}}

QLabel#SubtitleLabel {{
    color: #85858B;
    font-family: {MONO_FONT_FAMILY};
    font-size: 11px;
    font-weight: 400;
}}

QLabel#SubtitleLabel[paused="true"] {{
    color: #D49B42;
}}

QLabel#QueueBadge {{
    background-color: #232325;
    color: #A1A1A6;
    border: 1px solid rgba(237, 237, 237, 20);
    border-radius: 6px;
    padding: 4px 8px;
    font-family: {MONO_FONT_FAMILY};
    font-size: 11px;
    font-weight: 500;
}}

QPushButton#BtnPin {{
    background-color: #232325;
    color: #A1A1A6;
    border: 1px solid rgba(237, 237, 237, 20);
    border-radius: 6px;
    padding: 4px 6px;
    min-height: 20px;
    min-width: 20px;
}}

QPushButton#BtnPin:hover {{
    background-color: #2B2B2E;
    border-color: rgba(237, 237, 237, 38);
    color: #EDEDED;
}}

QPushButton#BtnPin:pressed {{
    background-color: #1F1F22;
}}

QPushButton#BatchBtn {{
    background-color: #232325;
    color: #A1A1A6;
    border: 1px solid rgba(237, 237, 237, 20);
    border-radius: 6px;
    padding: 4px 8px;
    min-height: 20px;
    font-family: {MONO_FONT_FAMILY};
    font-size: 11px;
    font-weight: 500;
}}

QPushButton#BatchBtn:hover {{
    background-color: #2B2B2E;
    border-color: rgba(237, 237, 237, 38);
    color: #EDEDED;
}}

QPushButton#BatchBtn:checked {{
    background-color: rgba(74, 144, 217, 36);
    border-color: rgba(74, 144, 217, 145);
    color: #EDEDED;
}}

QPushButton#BtnOcr {{
    background-color: #232325;
    color: #A1A1A6;
    border: 1px solid rgba(237, 237, 237, 20);
    border-radius: 6px;
    padding: 4px 10px;
    min-height: 20px;
    font-size: 12px;
    font-weight: 500;
}}

QPushButton#BtnOcr:hover {{
    background-color: #2B2B2E;
    border-color: rgba(237, 237, 237, 38);
    color: #EDEDED;
}}

QPushButton#BtnOcr:pressed {{
    background-color: #1F1F22;
}}

QPushButton#BtnOcr[state="success"] {{
    background-color: rgba(76, 195, 138, 28);
    border-color: rgba(76, 195, 138, 90);
    color: #86E1B4;
}}

QPushButton#BtnOcr[state="warn"] {{
    background-color: rgba(212, 155, 66, 28);
    border-color: rgba(212, 155, 66, 90);
    color: #E7BC73;
}}

QProgressBar#CountdownBar {{
    background-color: rgba(237, 237, 237, 16);
    border: none;
    border-radius: 1px;
    max-height: 2px;
    min-height: 2px;
}}

QProgressBar#CountdownBar::chunk {{
    background-color: #4A90D9;
    border-radius: 1px;
}}

QProgressBar#CountdownBar[paused="true"]::chunk {{
    background-color: #D49B42;
}}

QPushButton[class="ActionBtn"] {{
    background-color: #232325;
    color: #EDEDED;
    border: 1px solid rgba(237, 237, 237, 20);
    border-radius: 8px;
    padding: 8px 12px;
    min-height: 18px;
    font-size: 12px;
    font-weight: 500;
    text-align: left;
}}

QPushButton[class="ActionBtn"]:hover {{
    background-color: #2B2B2E;
    border-color: rgba(237, 237, 237, 38);
}}

QPushButton[class="ActionBtn"]:pressed {{
    background-color: #1F1F22;
}}

QPushButton[defaultPreset="true"] {{
    background-color: rgba(74, 144, 217, 30);
    border: 1px solid rgba(74, 144, 217, 120);
    color: #EDEDED;
}}

QPushButton[defaultPreset="true"]:hover {{
    background-color: rgba(74, 144, 217, 48);
    border-color: rgba(74, 144, 217, 165);
}}

QPushButton#BtnDelete {{
    color: #A1A1A6;
}}

QPushButton#BtnDelete:hover {{
    background-color: rgba(229, 72, 77, 30);
    border-color: rgba(229, 72, 77, 110);
    color: #F39A9D;
}}

QFrame#RenamePanel {{
    background-color: #141415;
    border: 1px solid rgba(237, 237, 237, 22);
    border-radius: 8px;
}}

QLabel#RenameHint {{
    color: #A1A1A6;
    font-size: 12px;
    font-weight: 500;
}}

QLabel#RenameExtLabel {{
    color: #85858B;
    font-family: {MONO_FONT_FAMILY};
    font-size: 12px;
}}

QLineEdit#RenameInput {{
    background-color: #0F0F10;
    color: #EDEDED;
    border: 1px solid rgba(237, 237, 237, 24);
    border-radius: 6px;
    padding: 6px 8px;
    font-size: 12px;
}}

QLineEdit#RenameInput:focus {{
    border-color: #4A90D9;
}}

QPushButton#BtnRenameSave {{
    background-color: #EDEDED;
    color: #141415;
    border: none;
    border-radius: 6px;
    padding: 6px 12px;
    font-size: 12px;
    font-weight: 500;
}}

QPushButton#BtnRenameSave:hover {{
    background-color: #FFFFFF;
}}

QPushButton#BtnRenameSkip {{
    background-color: #232325;
    color: #A1A1A6;
    border: 1px solid rgba(237, 237, 237, 20);
    border-radius: 6px;
    padding: 6px 12px;
    font-size: 12px;
    font-weight: 400;
}}

QPushButton#BtnRenameSkip:hover {{
    background-color: #2B2B2E;
    color: #EDEDED;
}}
"""

_POPUP_LIGHT = f"""
QWidget {{
    font-family: {UI_FONT_FAMILY};
}}

QFrame#PopupCard {{
    background-color: rgba(255, 255, 255, 252);
    border: 1px solid rgba(23, 23, 23, 26);
    border-radius: 20px;
}}

QLabel#TitleLabel {{
    color: #171717;
    font-size: 13px;
    font-weight: 500;
}}

QLabel#SubtitleLabel {{
    color: #737373;
    font-family: {MONO_FONT_FAMILY};
    font-size: 11px;
    font-weight: 400;
}}

QLabel#SubtitleLabel[paused="true"] {{
    color: #B45309;
}}

QLabel#QueueBadge {{
    background-color: #F4F4F5;
    color: #525252;
    border: 1px solid rgba(23, 23, 23, 22);
    border-radius: 6px;
    padding: 4px 8px;
    font-family: {MONO_FONT_FAMILY};
    font-size: 11px;
    font-weight: 500;
}}

QPushButton#BtnPin {{
    background-color: #F4F4F5;
    color: #525252;
    border: 1px solid rgba(23, 23, 23, 22);
    border-radius: 6px;
    padding: 4px 6px;
    min-height: 20px;
    min-width: 20px;
}}

QPushButton#BtnPin:hover {{
    background-color: #EAEAEF;
    border-color: rgba(23, 23, 23, 40);
    color: #171717;
}}

QPushButton#BtnPin:pressed {{
    background-color: #E2E2E7;
}}

QPushButton#BatchBtn {{
    background-color: #F4F4F5;
    color: #525252;
    border: 1px solid rgba(23, 23, 23, 22);
    border-radius: 6px;
    padding: 4px 8px;
    min-height: 20px;
    font-family: {MONO_FONT_FAMILY};
    font-size: 11px;
    font-weight: 500;
}}

QPushButton#BatchBtn:hover {{
    background-color: #EAEAEF;
    border-color: rgba(23, 23, 23, 40);
    color: #171717;
}}

QPushButton#BatchBtn:checked {{
    background-color: rgba(37, 99, 168, 24);
    border-color: rgba(37, 99, 168, 130);
    color: #1D4E89;
}}

QPushButton#BtnOcr {{
    background-color: #F4F4F5;
    color: #525252;
    border: 1px solid rgba(23, 23, 23, 22);
    border-radius: 6px;
    padding: 4px 10px;
    min-height: 20px;
    font-size: 12px;
    font-weight: 500;
}}

QPushButton#BtnOcr:hover {{
    background-color: #EAEAEF;
    border-color: rgba(23, 23, 23, 40);
    color: #171717;
}}

QPushButton#BtnOcr[state="success"] {{
    background-color: rgba(22, 163, 74, 22);
    border-color: rgba(22, 163, 74, 90);
    color: #15803D;
}}

QPushButton#BtnOcr[state="warn"] {{
    background-color: rgba(180, 83, 9, 22);
    border-color: rgba(180, 83, 9, 90);
    color: #92400E;
}}

QProgressBar#CountdownBar {{
    background-color: rgba(23, 23, 23, 18);
    border: none;
    border-radius: 1px;
    max-height: 2px;
    min-height: 2px;
}}

QProgressBar#CountdownBar::chunk {{
    background-color: #2563A8;
    border-radius: 1px;
}}

QProgressBar#CountdownBar[paused="true"]::chunk {{
    background-color: #B45309;
}}

QPushButton[class="ActionBtn"] {{
    background-color: #F4F4F5;
    color: #171717;
    border: 1px solid rgba(23, 23, 23, 20);
    border-radius: 8px;
    padding: 8px 12px;
    min-height: 18px;
    font-size: 12px;
    font-weight: 500;
    text-align: left;
}}

QPushButton[class="ActionBtn"]:hover {{
    background-color: #EAEAEF;
    border-color: rgba(23, 23, 23, 40);
}}

QPushButton[class="ActionBtn"]:pressed {{
    background-color: #E2E2E7;
}}

QPushButton[defaultPreset="true"] {{
    background-color: rgba(37, 99, 168, 22);
    border: 1px solid rgba(37, 99, 168, 105);
    color: #171717;
}}

QPushButton[defaultPreset="true"]:hover {{
    background-color: rgba(37, 99, 168, 36);
    border-color: rgba(37, 99, 168, 150);
}}

QPushButton#BtnDelete {{
    color: #525252;
}}

QPushButton#BtnDelete:hover {{
    background-color: rgba(220, 38, 38, 20);
    border-color: rgba(220, 38, 38, 100);
    color: #B91C1C;
}}

QFrame#RenamePanel {{
    background-color: #FAFAFA;
    border: 1px solid rgba(23, 23, 23, 22);
    border-radius: 8px;
}}

QLabel#RenameHint {{
    color: #525252;
    font-size: 12px;
    font-weight: 500;
}}

QLabel#RenameExtLabel {{
    color: #737373;
    font-family: {MONO_FONT_FAMILY};
    font-size: 12px;
}}

QLineEdit#RenameInput {{
    background-color: #FFFFFF;
    color: #171717;
    border: 1px solid rgba(23, 23, 23, 30);
    border-radius: 6px;
    padding: 6px 8px;
    font-size: 12px;
}}

QLineEdit#RenameInput:focus {{
    border-color: #2563A8;
}}

QPushButton#BtnRenameSave {{
    background-color: #171717;
    color: #FFFFFF;
    border: none;
    border-radius: 6px;
    padding: 6px 12px;
    font-size: 12px;
    font-weight: 500;
}}

QPushButton#BtnRenameSave:hover {{
    background-color: #2E2E32;
}}

QPushButton#BtnRenameSkip {{
    background-color: #FFFFFF;
    color: #525252;
    border: 1px solid rgba(23, 23, 23, 24);
    border-radius: 6px;
    padding: 6px 12px;
    font-size: 12px;
    font-weight: 400;
}}

QPushButton#BtnRenameSkip:hover {{
    background-color: #F4F4F5;
    color: #171717;
}}
"""

_DIALOG_DARK = f"""
QDialog {{
    background-color: #141415;
    color: #EDEDED;
    font-family: {UI_FONT_FAMILY};
}}

QFrame#SettingsSidebar {{
    background-color: #0F0F10;
    border-right: 1px solid rgba(237, 237, 237, 20);
}}

QFrame#SettingsFooter {{
    background-color: #141415;
    border-top: 1px solid rgba(237, 237, 237, 20);
}}

QLabel#BrandTitle {{
    color: #EDEDED;
    font-size: 15px;
    font-weight: 600;
}}

QLabel#VersionBadge {{
    background-color: transparent;
    color: #85858B;
    border: none;
    padding: 0px;
    font-family: {MONO_FONT_FAMILY};
    font-size: 11px;
    font-weight: 400;
}}

QPushButton[class="NavBtn"] {{
    background-color: transparent;
    color: #A1A1A6;
    border: 1px solid transparent;
    border-radius: 8px;
    padding: 8px 12px;
    min-height: 20px;
    text-align: left;
    font-size: 13px;
    font-weight: 400;
}}

QPushButton[class="NavBtn"]:hover {{
    background-color: #19191B;
    color: #EDEDED;
}}

QPushButton[class="NavBtn"]:checked {{
    background-color: #232325;
    border: 1px solid rgba(237, 237, 237, 24);
    color: #EDEDED;
    font-weight: 500;
}}

QLabel#PageTitle {{
    color: #EDEDED;
    font-size: 20px;
    font-weight: 500;
}}

QLabel#PageSubtitle {{
    color: #A1A1A6;
    font-size: 13px;
    font-weight: 400;
}}

QFrame#SettingCard {{
    background-color: #19191B;
    border: 1px solid rgba(237, 237, 237, 20);
    border-radius: 12px;
}}

QFrame#SettingDivider {{
    background-color: rgba(237, 237, 237, 16);
    max-height: 1px;
    min-height: 1px;
}}

QLabel#CardHeader {{
    color: #EDEDED;
    font-size: 13px;
    font-weight: 500;
}}

QLabel#SettingRowTitle {{
    color: #EDEDED;
    font-size: 13px;
    font-weight: 500;
}}

QLabel#SettingRowDesc {{
    color: #85858B;
    font-size: 12px;
    font-weight: 400;
}}

QLabel#TableColHeader {{
    color: #85858B;
    font-size: 12px;
    font-weight: 400;
}}

QLabel#ValuePill {{
    background-color: #232325;
    color: #EDEDED;
    border: 1px solid rgba(237, 237, 237, 20);
    border-radius: 6px;
    padding: 4px 8px;
    font-family: {MONO_FONT_FAMILY};
    font-size: 12px;
    font-weight: 500;
}}

QLabel#KeyCap {{
    background-color: #141415;
    color: #EDEDED;
    border: 1px solid rgba(237, 237, 237, 26);
    border-bottom: 2px solid rgba(237, 237, 237, 36);
    border-radius: 4px;
    padding: 2px 8px;
    font-family: {MONO_FONT_FAMILY};
    font-size: 11px;
    font-weight: 500;
}}

QLabel#KeyCapMuted {{
    color: #85858B;
    font-family: {MONO_FONT_FAMILY};
    font-size: 11px;
}}

QPushButton[class="ChipBtn"] {{
    background-color: #232325;
    color: #A1A1A6;
    border: 1px solid rgba(237, 237, 237, 18);
    border-radius: 6px;
    padding: 4px 10px;
    min-height: 20px;
    font-family: {MONO_FONT_FAMILY};
    font-size: 12px;
    font-weight: 400;
}}

QPushButton[class="ChipBtn"]:hover {{
    background-color: #2B2B2E;
    border-color: rgba(237, 237, 237, 34);
    color: #EDEDED;
}}

QPushButton[class="ChipBtn"]:checked {{
    background-color: rgba(74, 144, 217, 34);
    border-color: rgba(74, 144, 217, 145);
    color: #EDEDED;
    font-weight: 500;
}}

QFrame#StepperBox {{
    background-color: #0F0F10;
    border: 1px solid rgba(237, 237, 237, 22);
    border-radius: 8px;
}}

QFrame#StepperBox:hover {{
    border-color: rgba(237, 237, 237, 40);
}}

QPushButton[class="StepperBtn"] {{
    background-color: #19191B;
    color: #EDEDED;
    border: none;
    border-radius: 6px;
    padding: 0px;
    font-size: 15px;
    font-weight: 400;
}}

QPushButton[class="StepperBtn"]:hover {{
    background-color: #232325;
}}

QPushButton[class="StepperBtn"]:pressed {{
    background-color: #2B2B2E;
}}

QSpinBox#StepperSpin {{
    background-color: transparent;
    color: #EDEDED;
    border: none;
    padding: 0px 4px;
    font-family: {MONO_FONT_FAMILY};
    font-size: 13px;
    font-weight: 500;
}}

QFrame#UnitPill {{
    background-color: #0F0F10;
    border: 1px solid rgba(237, 237, 237, 22);
    border-radius: 8px;
}}

QPushButton[class="UnitBtn"] {{
    background-color: transparent;
    color: #A1A1A6;
    border: none;
    border-radius: 6px;
    padding: 4px 10px;
    font-size: 12px;
    font-weight: 400;
}}

QPushButton[class="UnitBtn"]:hover {{
    color: #EDEDED;
    background-color: #19191B;
}}

QPushButton[class="UnitBtn"]:checked {{
    background-color: #4A90D9;
    color: #FFFFFF;
    font-weight: 500;
}}

QPushButton[class="SegmentBtn"] {{
    background-color: #141415;
    color: #A1A1A6;
    border: 1px solid rgba(237, 237, 237, 20);
    border-radius: 8px;
    padding: 8px 12px;
    min-height: 20px;
    font-size: 13px;
    font-weight: 400;
}}

QPushButton[class="SegmentBtn"]:hover {{
    color: #EDEDED;
    border-color: rgba(237, 237, 237, 36);
}}

QPushButton[class="SegmentBtn"]:checked {{
    background-color: rgba(74, 144, 217, 30);
    border-color: rgba(74, 144, 217, 145);
    color: #EDEDED;
    font-weight: 500;
}}

QSlider::groove:horizontal {{
    height: 4px;
    background: rgba(237, 237, 237, 22);
    border-radius: 2px;
}}

QSlider::sub-page:horizontal {{
    background: #4A90D9;
    border-radius: 2px;
}}

QSlider::handle:horizontal {{
    background: #EDEDED;
    border: 2px solid #19191B;
    width: 14px;
    height: 14px;
    margin: -6px 0;
    border-radius: 8px;
}}

QSlider::handle:horizontal:hover {{
    background: #FFFFFF;
}}

QLabel#DialogTitle {{
    color: #EDEDED;
    font-size: 18px;
    font-weight: 500;
}}

QLabel#DialogSubtitle {{
    color: #85858B;
    font-size: 12px;
    font-weight: 400;
}}

QLabel#EmptyState {{
    color: #85858B;
    font-size: 13px;
    padding: 40px 24px;
}}

QLabel#HintLabel {{
    color: #85858B;
    font-size: 12px;
    font-weight: 400;
}}

QLineEdit, QSpinBox, QComboBox {{
    background-color: #0F0F10;
    color: #EDEDED;
    border: 1px solid rgba(237, 237, 237, 22);
    border-radius: 8px;
    padding: 6px 12px;
    min-height: 22px;
    font-size: 13px;
}}

QLineEdit:focus, QSpinBox:focus, QComboBox:focus {{
    border-color: #4A90D9;
}}

QLineEdit#HotkeyInput {{
    font-family: {MONO_FONT_FAMILY};
    font-size: 12px;
}}

QComboBox QAbstractItemView {{
    background-color: #19191B;
    color: #EDEDED;
    border: 1px solid rgba(237, 237, 237, 24);
    selection-background-color: #232325;
}}

QTableWidget {{
    background-color: #19191B;
    alternate-background-color: #161618;
    border: 1px solid rgba(237, 237, 237, 20);
    border-radius: 12px;
    gridline-color: transparent;
    color: #EDEDED;
    selection-background-color: rgba(74, 144, 217, 36);
    selection-color: #EDEDED;
    outline: none;
    font-size: 13px;
}}

QTableWidget::item {{
    padding: 8px 12px;
    border-bottom: 1px solid rgba(237, 237, 237, 12);
}}

QTableWidget::item:hover {{
    background-color: rgba(237, 237, 237, 10);
}}

QTableWidget::item:selected {{
    background-color: rgba(74, 144, 217, 36);
    color: #EDEDED;
}}

QHeaderView::section {{
    background-color: #141415;
    color: #85858B;
    border: none;
    border-bottom: 1px solid rgba(237, 237, 237, 20);
    padding: 10px 12px;
    font-size: 12px;
    font-weight: 500;
    text-align: left;
}}

QPushButton {{
    background-color: #232325;
    color: #EDEDED;
    border: 1px solid rgba(237, 237, 237, 20);
    border-radius: 8px;
    padding: 7px 14px;
    min-height: 20px;
    font-size: 13px;
    font-weight: 400;
}}

QPushButton:hover {{
    background-color: #2B2B2E;
    border-color: rgba(237, 237, 237, 38);
}}

QPushButton:pressed {{
    background-color: #1F1F22;
}}

QPushButton:focus {{
    border-color: #4A90D9;
}}

QPushButton:disabled {{
    background-color: #19191B;
    color: #5C5C62;
    border-color: rgba(237, 237, 237, 12);
}}

QPushButton#PrimaryBtn {{
    background-color: #EDEDED;
    border: 1px solid #EDEDED;
    color: #141415;
    font-weight: 500;
    padding: 7px 18px;
}}

QPushButton#PrimaryBtn:hover {{
    background-color: #FFFFFF;
    border-color: #FFFFFF;
}}

QPushButton#PrimaryBtn:pressed {{
    background-color: #DCDCE0;
}}

QPushButton#RowOpenBtn,
QPushButton#RowKeepBtn,
QPushButton#RowDeleteBtn {{
    background-color: #232325;
    border: 1px solid rgba(237, 237, 237, 18);
    border-radius: 6px;
    padding: 4px 10px;
    min-height: 20px;
    font-size: 12px;
    font-weight: 400;
    color: #A1A1A6;
}}

QPushButton#RowOpenBtn:hover {{
    background-color: #2B2B2E;
    border-color: rgba(237, 237, 237, 36);
    color: #EDEDED;
}}

QPushButton#RowKeepBtn:hover {{
    background-color: rgba(76, 195, 138, 28);
    border-color: rgba(76, 195, 138, 95);
    color: #86E1B4;
}}

QPushButton#RowDeleteBtn:hover {{
    background-color: rgba(229, 72, 77, 28);
    border-color: rgba(229, 72, 77, 100);
    color: #F39A9D;
}}

QPushButton#RowExtendBtn {{
    background-color: #19191B;
    border: 1px solid rgba(237, 237, 237, 18);
    border-radius: 6px;
    padding: 4px 8px;
    min-height: 20px;
    font-family: {MONO_FONT_FAMILY};
    font-size: 11px;
    font-weight: 400;
    color: #A1A1A6;
}}

QPushButton#RowExtendBtn:hover {{
    background-color: rgba(74, 144, 217, 30);
    border-color: rgba(74, 144, 217, 125);
    color: #EDEDED;
}}

QFrame#PreviewPanel {{
    background-color: #19191B;
    border: 1px solid rgba(237, 237, 237, 20);
    border-radius: 12px;
}}

QLabel#PreviewTitle {{
    color: #EDEDED;
    font-size: 13px;
    font-weight: 500;
}}

QLabel#PreviewMeta {{
    color: #85858B;
    font-family: {MONO_FONT_FAMILY};
    font-size: 11px;
    font-weight: 400;
}}

QLineEdit#QueueSearch {{
    background-color: #0F0F10;
    color: #EDEDED;
    border: 1px solid rgba(237, 237, 237, 22);
    border-radius: 8px;
    padding: 6px 12px;
    min-height: 22px;
    font-size: 13px;
}}

QLineEdit#QueueSearch:focus {{
    border-color: #4A90D9;
}}
"""

_DIALOG_LIGHT = f"""
QDialog {{
    background-color: #FAFAFA;
    color: #171717;
    font-family: {UI_FONT_FAMILY};
}}

QFrame#SettingsSidebar {{
    background-color: #F4F4F5;
    border-right: 1px solid rgba(23, 23, 23, 22);
}}

QFrame#SettingsFooter {{
    background-color: #FAFAFA;
    border-top: 1px solid rgba(23, 23, 23, 22);
}}

QLabel#BrandTitle {{
    color: #171717;
    font-size: 15px;
    font-weight: 600;
}}

QLabel#VersionBadge {{
    background-color: transparent;
    color: #737373;
    border: none;
    padding: 0px;
    font-family: {MONO_FONT_FAMILY};
    font-size: 11px;
    font-weight: 400;
}}

QPushButton[class="NavBtn"] {{
    background-color: transparent;
    color: #525252;
    border: 1px solid transparent;
    border-radius: 8px;
    padding: 8px 12px;
    min-height: 20px;
    text-align: left;
    font-size: 13px;
    font-weight: 400;
}}

QPushButton[class="NavBtn"]:hover {{
    background-color: rgba(23, 23, 23, 12);
    color: #171717;
}}

QPushButton[class="NavBtn"]:checked {{
    background-color: #FFFFFF;
    border: 1px solid rgba(23, 23, 23, 24);
    color: #171717;
    font-weight: 500;
}}

QLabel#PageTitle {{
    color: #171717;
    font-size: 20px;
    font-weight: 500;
}}

QLabel#PageSubtitle {{
    color: #525252;
    font-size: 13px;
    font-weight: 400;
}}

QFrame#SettingCard {{
    background-color: #FFFFFF;
    border: 1px solid rgba(23, 23, 23, 22);
    border-radius: 12px;
}}

QFrame#SettingDivider {{
    background-color: rgba(23, 23, 23, 16);
    max-height: 1px;
    min-height: 1px;
}}

QLabel#CardHeader {{
    color: #171717;
    font-size: 13px;
    font-weight: 500;
}}

QLabel#SettingRowTitle {{
    color: #171717;
    font-size: 13px;
    font-weight: 500;
}}

QLabel#SettingRowDesc {{
    color: #737373;
    font-size: 12px;
    font-weight: 400;
}}

QLabel#TableColHeader {{
    color: #737373;
    font-size: 12px;
    font-weight: 400;
}}

QLabel#ValuePill {{
    background-color: #F4F4F5;
    color: #171717;
    border: 1px solid rgba(23, 23, 23, 22);
    border-radius: 6px;
    padding: 4px 8px;
    font-family: {MONO_FONT_FAMILY};
    font-size: 12px;
    font-weight: 500;
}}

QLabel#KeyCap {{
    background-color: #F4F4F5;
    color: #171717;
    border: 1px solid rgba(23, 23, 23, 28);
    border-bottom: 2px solid rgba(23, 23, 23, 42);
    border-radius: 4px;
    padding: 2px 8px;
    font-family: {MONO_FONT_FAMILY};
    font-size: 11px;
    font-weight: 500;
}}

QLabel#KeyCapMuted {{
    color: #737373;
    font-family: {MONO_FONT_FAMILY};
    font-size: 11px;
}}

QPushButton[class="ChipBtn"] {{
    background-color: #F4F4F5;
    color: #525252;
    border: 1px solid rgba(23, 23, 23, 20);
    border-radius: 6px;
    padding: 4px 10px;
    min-height: 20px;
    font-family: {MONO_FONT_FAMILY};
    font-size: 12px;
    font-weight: 400;
}}

QPushButton[class="ChipBtn"]:hover {{
    background-color: #EAEAEF;
    border-color: rgba(23, 23, 23, 38);
    color: #171717;
}}

QPushButton[class="ChipBtn"]:checked {{
    background-color: rgba(37, 99, 168, 22);
    border-color: rgba(37, 99, 168, 130);
    color: #1D4E89;
    font-weight: 500;
}}

QFrame#StepperBox {{
    background-color: #F4F4F5;
    border: 1px solid rgba(23, 23, 23, 24);
    border-radius: 8px;
}}

QFrame#StepperBox:hover {{
    border-color: rgba(23, 23, 23, 46);
}}

QPushButton[class="StepperBtn"] {{
    background-color: #FFFFFF;
    color: #171717;
    border: none;
    border-radius: 6px;
    padding: 0px;
    font-size: 15px;
    font-weight: 400;
}}

QPushButton[class="StepperBtn"]:hover {{
    background-color: #EAEAEF;
}}

QPushButton[class="StepperBtn"]:pressed {{
    background-color: #DFDFE6;
}}

QSpinBox#StepperSpin {{
    background-color: transparent;
    color: #171717;
    border: none;
    padding: 0px 4px;
    font-family: {MONO_FONT_FAMILY};
    font-size: 13px;
    font-weight: 500;
}}

QFrame#UnitPill {{
    background-color: #F4F4F5;
    border: 1px solid rgba(23, 23, 23, 24);
    border-radius: 8px;
}}

QPushButton[class="UnitBtn"] {{
    background-color: transparent;
    color: #525252;
    border: none;
    border-radius: 6px;
    padding: 4px 10px;
    font-size: 12px;
    font-weight: 400;
}}

QPushButton[class="UnitBtn"]:hover {{
    color: #171717;
    background-color: rgba(23, 23, 23, 12);
}}

QPushButton[class="UnitBtn"]:checked {{
    background-color: #2563A8;
    color: #FFFFFF;
    font-weight: 500;
}}

QPushButton[class="SegmentBtn"] {{
    background-color: #FAFAFA;
    color: #525252;
    border: 1px solid rgba(23, 23, 23, 22);
    border-radius: 8px;
    padding: 8px 12px;
    min-height: 20px;
    font-size: 13px;
    font-weight: 400;
}}

QPushButton[class="SegmentBtn"]:hover {{
    color: #171717;
    border-color: rgba(23, 23, 23, 44);
}}

QPushButton[class="SegmentBtn"]:checked {{
    background-color: rgba(37, 99, 168, 22);
    border-color: rgba(37, 99, 168, 130);
    color: #1D4E89;
    font-weight: 500;
}}

QSlider::groove:horizontal {{
    height: 4px;
    background: rgba(23, 23, 23, 22);
    border-radius: 2px;
}}

QSlider::sub-page:horizontal {{
    background: #2563A8;
    border-radius: 2px;
}}

QSlider::handle:horizontal {{
    background: #FFFFFF;
    border: 2px solid #2563A8;
    width: 14px;
    height: 14px;
    margin: -6px 0;
    border-radius: 8px;
}}

QLabel#DialogTitle {{
    color: #171717;
    font-size: 18px;
    font-weight: 500;
}}

QLabel#DialogSubtitle {{
    color: #737373;
    font-size: 12px;
    font-weight: 400;
}}

QLabel#EmptyState {{
    color: #737373;
    font-size: 13px;
    padding: 40px 24px;
}}

QLabel#HintLabel {{
    color: #737373;
    font-size: 12px;
    font-weight: 400;
}}

QLineEdit, QSpinBox, QComboBox {{
    background-color: #FFFFFF;
    color: #171717;
    border: 1px solid rgba(23, 23, 23, 28);
    border-radius: 8px;
    padding: 6px 12px;
    min-height: 22px;
    font-size: 13px;
}}

QLineEdit:focus, QSpinBox:focus, QComboBox:focus {{
    border-color: #2563A8;
}}

QLineEdit#HotkeyInput {{
    font-family: {MONO_FONT_FAMILY};
    font-size: 12px;
}}

QComboBox QAbstractItemView {{
    background-color: #FFFFFF;
    color: #171717;
    border: 1px solid rgba(23, 23, 23, 26);
    selection-background-color: #F4F4F5;
    selection-color: #171717;
}}

QTableWidget {{
    background-color: #FFFFFF;
    alternate-background-color: #FAFAFA;
    border: 1px solid rgba(23, 23, 23, 22);
    border-radius: 12px;
    gridline-color: transparent;
    color: #171717;
    selection-background-color: rgba(37, 99, 168, 22);
    selection-color: #171717;
    outline: none;
    font-size: 13px;
}}

QTableWidget::item {{
    padding: 8px 12px;
    border-bottom: 1px solid rgba(23, 23, 23, 12);
}}

QTableWidget::item:hover {{
    background-color: rgba(23, 23, 23, 8);
}}

QTableWidget::item:selected {{
    background-color: rgba(37, 99, 168, 22);
    color: #171717;
}}

QHeaderView::section {{
    background-color: #F4F4F5;
    color: #525252;
    border: none;
    border-bottom: 1px solid rgba(23, 23, 23, 22);
    padding: 10px 12px;
    font-size: 12px;
    font-weight: 500;
    text-align: left;
}}

QPushButton {{
    background-color: #FFFFFF;
    color: #171717;
    border: 1px solid rgba(23, 23, 23, 24);
    border-radius: 8px;
    padding: 7px 14px;
    min-height: 20px;
    font-size: 13px;
    font-weight: 400;
}}

QPushButton:hover {{
    background-color: #F4F4F5;
    border-color: rgba(23, 23, 23, 44);
}}

QPushButton:pressed {{
    background-color: #EAEAEF;
}}

QPushButton:focus {{
    border-color: #2563A8;
}}

QPushButton:disabled {{
    background-color: #FAFAFA;
    color: #A1A1A6;
    border-color: rgba(23, 23, 23, 14);
}}

QPushButton#PrimaryBtn {{
    background-color: #171717;
    border: 1px solid #171717;
    color: #FFFFFF;
    font-weight: 500;
    padding: 7px 18px;
}}

QPushButton#PrimaryBtn:hover {{
    background-color: #2E2E32;
    border-color: #2E2E32;
}}

QPushButton#PrimaryBtn:pressed {{
    background-color: #3F3F46;
}}

QPushButton#RowOpenBtn,
QPushButton#RowKeepBtn,
QPushButton#RowDeleteBtn {{
    background-color: #F4F4F5;
    border: 1px solid rgba(23, 23, 23, 20);
    border-radius: 6px;
    padding: 4px 10px;
    min-height: 20px;
    font-size: 12px;
    font-weight: 400;
    color: #525252;
}}

QPushButton#RowOpenBtn:hover {{
    background-color: #EAEAEF;
    border-color: rgba(23, 23, 23, 40);
    color: #171717;
}}

QPushButton#RowKeepBtn:hover {{
    background-color: rgba(22, 163, 74, 20);
    border-color: rgba(22, 163, 74, 90);
    color: #15803D;
}}

QPushButton#RowDeleteBtn:hover {{
    background-color: rgba(220, 38, 38, 18);
    border-color: rgba(220, 38, 38, 95);
    color: #B91C1C;
}}

QPushButton#RowExtendBtn {{
    background-color: #FAFAFA;
    border: 1px solid rgba(23, 23, 23, 20);
    border-radius: 6px;
    padding: 4px 8px;
    min-height: 20px;
    font-family: {MONO_FONT_FAMILY};
    font-size: 11px;
    font-weight: 400;
    color: #525252;
}}

QPushButton#RowExtendBtn:hover {{
    background-color: rgba(37, 99, 168, 20);
    border-color: rgba(37, 99, 168, 110);
    color: #1D4E89;
}}

QFrame#PreviewPanel {{
    background-color: #FFFFFF;
    border: 1px solid rgba(23, 23, 23, 22);
    border-radius: 12px;
}}

QLabel#PreviewTitle {{
    color: #171717;
    font-size: 13px;
    font-weight: 500;
}}

QLabel#PreviewMeta {{
    color: #737373;
    font-family: {MONO_FONT_FAMILY};
    font-size: 11px;
    font-weight: 400;
}}

QLineEdit#QueueSearch {{
    background-color: #FFFFFF;
    color: #171717;
    border: 1px solid rgba(23, 23, 23, 28);
    border-radius: 8px;
    padding: 6px 12px;
    min-height: 22px;
    font-size: 13px;
}}

QLineEdit#QueueSearch:focus {{
    border-color: #2563A8;
}}
"""


def get_popup_stylesheet(theme_setting: str) -> str:
    return _POPUP_LIGHT if resolve_theme(theme_setting) == "light" else _POPUP_DARK


def get_dialog_stylesheet(theme_setting: str) -> str:
    return _DIALOG_LIGHT if resolve_theme(theme_setting) == "light" else _DIALOG_DARK


# Backward-compatible aliases
POPUP_STYLESHEET = _POPUP_DARK
DIALOG_STYLESHEET = _DIALOG_DARK
