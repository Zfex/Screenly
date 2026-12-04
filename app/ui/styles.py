"""Dark, light, and system-aware QSS themes for Ephemeral Screenshot Widget."""

from __future__ import annotations

import sys

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QGuiApplication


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


_POPUP_DARK = """
QFrame#PopupCard {
    background-color: rgba(20, 23, 31, 244);
    border: 1px solid rgba(255, 255, 255, 34);
    border-radius: 16px;
}

QLabel#TitleLabel {
    color: #F8FAFC;
    font-size: 13px;
    font-weight: 600;
}

QLabel#SubtitleLabel {
    color: #94A3B8;
    font-size: 11px;
}

QLabel#SubtitleLabel[paused="true"] {
    color: #FBBF24;
}

QLabel#QueueBadge {
    background-color: rgba(99, 102, 241, 60);
    color: #C7D2FE;
    border: 1px solid rgba(129, 140, 248, 100);
    border-radius: 9px;
    padding: 1px 7px;
    font-size: 11px;
    font-weight: 600;
}

QPushButton#BtnOcr {
    background-color: rgba(255, 255, 255, 14);
    color: #CBD5E1;
    border: 1px solid rgba(255, 255, 255, 24);
    border-radius: 8px;
    padding: 3px 8px;
    font-size: 11px;
    font-weight: 600;
}

QPushButton#BtnOcr:hover {
    background-color: rgba(56, 189, 248, 42);
    border-color: rgba(56, 189, 248, 130);
    color: #E0F2FE;
}

QPushButton#BtnOcr[state="success"] {
    background-color: rgba(16, 185, 129, 55);
    border-color: rgba(52, 211, 153, 150);
    color: #D1FAE5;
}

QPushButton#BtnOcr[state="warn"] {
    background-color: rgba(245, 158, 11, 45);
    border-color: rgba(251, 191, 36, 130);
    color: #FEF3C7;
}

QProgressBar#CountdownBar {
    background-color: rgba(255, 255, 255, 18);
    border: none;
    border-radius: 2px;
    max-height: 4px;
    min-height: 4px;
}

QProgressBar#CountdownBar::chunk {
    background: qlineargradient(
        x1: 0, y1: 0, x2: 1, y2: 0,
        stop: 0 #6366F1,
        stop: 1 #22D3EE
    );
    border-radius: 2px;
}

QProgressBar#CountdownBar[paused="true"]::chunk {
    background: qlineargradient(
        x1: 0, y1: 0, x2: 1, y2: 0,
        stop: 0 #F59E0B,
        stop: 1 #FBBF24
    );
}

QPushButton[class="ActionBtn"] {
    background-color: rgba(255, 255, 255, 14);
    color: #E2E8F0;
    border: 1px solid rgba(255, 255, 255, 22);
    border-radius: 10px;
    padding: 8px 10px;
    font-size: 12px;
    font-weight: 600;
}

QPushButton[class="ActionBtn"]:hover {
    background-color: rgba(255, 255, 255, 26);
    border-color: rgba(255, 255, 255, 48);
}

QPushButton[class="ActionBtn"]:pressed {
    background-color: rgba(255, 255, 255, 36);
}

QPushButton[defaultPreset="true"] {
    background-color: rgba(99, 102, 241, 48);
    border: 1px solid rgba(129, 140, 248, 130);
    color: #EEF2FF;
}

QPushButton[defaultPreset="true"]:hover {
    background-color: rgba(99, 102, 241, 82);
    border-color: rgba(165, 180, 252, 180);
}

QPushButton#BtnPreset0:hover {
    background-color: rgba(14, 165, 233, 55);
    border-color: rgba(56, 189, 248, 140);
    color: #E0F2FE;
}

QPushButton#BtnForever:hover {
    background-color: rgba(16, 185, 129, 48);
    border-color: rgba(52, 211, 153, 135);
    color: #D1FAE5;
}

QPushButton#BtnDelete {
    color: #FCA5A5;
    border-color: rgba(248, 113, 113, 50);
}

QPushButton#BtnDelete:hover {
    background-color: rgba(239, 68, 68, 72);
    border-color: rgba(248, 113, 113, 160);
    color: #FEE2E2;
}

QFrame#RenamePanel {
    background-color: rgba(255, 255, 255, 10);
    border: 1px solid rgba(52, 211, 153, 95);
    border-radius: 10px;
}

QLabel#RenameHint {
    color: #A7F3D0;
    font-size: 11px;
    font-weight: 600;
}

QLabel#RenameExtLabel {
    color: #94A3B8;
    font-size: 12px;
}

QLineEdit#RenameInput {
    background-color: rgba(15, 23, 42, 220);
    color: #F8FAFC;
    border: 1px solid rgba(148, 163, 184, 70);
    border-radius: 7px;
    padding: 5px 8px;
    font-size: 12px;
}

QLineEdit#RenameInput:focus {
    border-color: #34D399;
}

QPushButton#BtnRenameSave {
    background-color: rgba(16, 185, 129, 65);
    color: #ECFDF5;
    border: 1px solid rgba(52, 211, 153, 150);
    border-radius: 7px;
    padding: 5px 10px;
    font-size: 11px;
    font-weight: 600;
}

QPushButton#BtnRenameSave:hover {
    background-color: rgba(16, 185, 129, 105);
}

QPushButton#BtnRenameSkip {
    background-color: rgba(255, 255, 255, 14);
    color: #CBD5E1;
    border: 1px solid rgba(255, 255, 255, 28);
    border-radius: 7px;
    padding: 5px 10px;
    font-size: 11px;
}

QPushButton#BtnRenameSkip:hover {
    background-color: rgba(255, 255, 255, 26);
}
"""

_POPUP_LIGHT = """
QFrame#PopupCard {
    background-color: rgba(248, 250, 252, 246);
    border: 1px solid rgba(15, 23, 42, 32);
    border-radius: 16px;
}

QLabel#TitleLabel {
    color: #0F172A;
    font-size: 13px;
    font-weight: 600;
}

QLabel#SubtitleLabel {
    color: #475569;
    font-size: 11px;
}

QLabel#SubtitleLabel[paused="true"] {
    color: #B45309;
}

QLabel#QueueBadge {
    background-color: rgba(99, 102, 241, 30);
    color: #4338CA;
    border: 1px solid rgba(99, 102, 241, 80);
    border-radius: 9px;
    padding: 1px 7px;
    font-size: 11px;
    font-weight: 600;
}

QPushButton#BtnOcr {
    background-color: rgba(15, 23, 42, 12);
    color: #334155;
    border: 1px solid rgba(15, 23, 42, 26);
    border-radius: 8px;
    padding: 3px 8px;
    font-size: 11px;
    font-weight: 600;
}

QPushButton#BtnOcr:hover {
    background-color: rgba(14, 165, 233, 28);
    border-color: rgba(14, 165, 233, 120);
    color: #0369A1;
}

QPushButton#BtnOcr[state="success"] {
    background-color: rgba(16, 185, 129, 32);
    border-color: rgba(16, 185, 129, 130);
    color: #047857;
}

QPushButton#BtnOcr[state="warn"] {
    background-color: rgba(245, 158, 11, 32);
    border-color: rgba(217, 119, 6, 120);
    color: #92400E;
}

QProgressBar#CountdownBar {
    background-color: rgba(15, 23, 42, 22);
    border: none;
    border-radius: 2px;
    max-height: 4px;
    min-height: 4px;
}

QProgressBar#CountdownBar::chunk {
    background: qlineargradient(
        x1: 0, y1: 0, x2: 1, y2: 0,
        stop: 0 #4F46E5,
        stop: 1 #0891B2
    );
    border-radius: 2px;
}

QProgressBar#CountdownBar[paused="true"]::chunk {
    background: qlineargradient(
        x1: 0, y1: 0, x2: 1, y2: 0,
        stop: 0 #D97706,
        stop: 1 #F59E0B
    );
}

QPushButton[class="ActionBtn"] {
    background-color: #FFFFFF;
    color: #1E293B;
    border: 1px solid rgba(15, 23, 42, 32);
    border-radius: 10px;
    padding: 8px 10px;
    font-size: 12px;
    font-weight: 600;
}

QPushButton[class="ActionBtn"]:hover {
    background-color: #F1F5F9;
    border-color: rgba(15, 23, 42, 60);
}

QPushButton[class="ActionBtn"]:pressed {
    background-color: #E2E8F0;
}

QPushButton[defaultPreset="true"] {
    background-color: rgba(99, 102, 241, 28);
    border: 1px solid rgba(79, 70, 229, 115);
    color: #312E81;
}

QPushButton[defaultPreset="true"]:hover {
    background-color: rgba(99, 102, 241, 46);
}

QPushButton#BtnPreset0:hover {
    background-color: rgba(14, 165, 233, 28);
    border-color: rgba(14, 165, 233, 120);
    color: #0C4A6E;
}

QPushButton#BtnForever:hover {
    background-color: rgba(16, 185, 129, 28);
    border-color: rgba(16, 185, 129, 120);
    color: #065F46;
}

QPushButton#BtnDelete {
    color: #B91C1C;
    border-color: rgba(220, 38, 38, 55);
}

QPushButton#BtnDelete:hover {
    background-color: rgba(239, 68, 68, 28);
    border-color: rgba(220, 38, 38, 130);
    color: #991B1B;
}

QFrame#RenamePanel {
    background-color: rgba(16, 185, 129, 16);
    border: 1px solid rgba(16, 185, 129, 95);
    border-radius: 10px;
}

QLabel#RenameHint {
    color: #047857;
    font-size: 11px;
    font-weight: 600;
}

QLabel#RenameExtLabel {
    color: #475569;
    font-size: 12px;
}

QLineEdit#RenameInput {
    background-color: #FFFFFF;
    color: #0F172A;
    border: 1px solid rgba(15, 23, 42, 45);
    border-radius: 7px;
    padding: 5px 8px;
    font-size: 12px;
}

QLineEdit#RenameInput:focus {
    border-color: #059669;
}

QPushButton#BtnRenameSave {
    background-color: #10B981;
    color: #FFFFFF;
    border: none;
    border-radius: 7px;
    padding: 5px 10px;
    font-size: 11px;
    font-weight: 600;
}

QPushButton#BtnRenameSave:hover {
    background-color: #059669;
}

QPushButton#BtnRenameSkip {
    background-color: #FFFFFF;
    color: #334155;
    border: 1px solid rgba(15, 23, 42, 32);
    border-radius: 7px;
    padding: 5px 10px;
    font-size: 11px;
}

QPushButton#BtnRenameSkip:hover {
    background-color: #F1F5F9;
}
"""

_DIALOG_DARK = """
QDialog {
    background-color: #0F1219;
    color: #E2E8F0;
    font-family: "Segoe UI", "SF Pro Text", sans-serif;
}

QFrame#SettingsSidebar {
    background-color: #141824;
    border-right: 1px solid rgba(255, 255, 255, 16);
}

QFrame#SettingsFooter {
    background-color: #131722;
    border-top: 1px solid rgba(255, 255, 255, 16);
}

QLabel#BrandTitle {
    color: #F8FAFC;
    font-size: 16px;
    font-weight: 700;
}

QLabel#VersionBadge {
    background-color: rgba(99, 102, 241, 42);
    color: #C7D2FE;
    border: 1px solid rgba(129, 140, 248, 85);
    border-radius: 8px;
    padding: 1px 6px;
    font-size: 10px;
    font-weight: 600;
}

QPushButton[class="NavBtn"] {
    background-color: transparent;
    color: #94A3B8;
    border: none;
    border-radius: 9px;
    padding: 9px 12px;
    text-align: left;
    font-size: 13px;
    font-weight: 500;
}

QPushButton[class="NavBtn"]:hover {
    background-color: rgba(255, 255, 255, 10);
    color: #E2E8F0;
}

QPushButton[class="NavBtn"]:checked {
    background-color: rgba(99, 102, 241, 48);
    color: #EEF2FF;
    font-weight: 600;
}

QLabel#PageTitle {
    color: #F8FAFC;
    font-size: 18px;
    font-weight: 700;
}

QLabel#PageSubtitle {
    color: #94A3B8;
    font-size: 12px;
}

QFrame#SettingCard {
    background-color: #161B28;
    border: 1px solid rgba(255, 255, 255, 18);
    border-radius: 12px;
}

QFrame#SettingDivider {
    background-color: rgba(255, 255, 255, 14);
    max-height: 1px;
    min-height: 1px;
}

QLabel#CardHeader {
    color: #CBD5E1;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.4px;
}

QLabel#SettingRowTitle {
    color: #F1F5F9;
    font-size: 13px;
    font-weight: 600;
}

QLabel#SettingRowDesc {
    color: #94A3B8;
    font-size: 11px;
}

QLabel#ValuePill {
    background-color: rgba(99, 102, 241, 45);
    color: #E0E7FF;
    border: 1px solid rgba(129, 140, 248, 100);
    border-radius: 8px;
    padding: 3px 9px;
    font-size: 12px;
    font-weight: 700;
}

QLabel#KeyCap {
    background-color: #0F131D;
    color: #C7D2FE;
    border: 1px solid rgba(255, 255, 255, 34);
    border-bottom: 2px solid rgba(255, 255, 255, 44);
    border-radius: 6px;
    padding: 2px 7px;
    font-family: "Cascadia Code", "Consolas", monospace;
    font-size: 11px;
    font-weight: 600;
}

QPushButton[class="ChipBtn"] {
    background-color: rgba(255, 255, 255, 10);
    color: #CBD5E1;
    border: 1px solid rgba(255, 255, 255, 22);
    border-radius: 10px;
    padding: 4px 11px;
    min-height: 18px;
    font-size: 11px;
    font-weight: 600;
}

QPushButton[class="ChipBtn"]:hover {
    background-color: rgba(99, 102, 241, 36);
    border-color: rgba(129, 140, 248, 110);
    color: #EEF2FF;
}

QPushButton[class="ChipBtn"]:checked {
    background-color: rgba(99, 102, 241, 62);
    border-color: #818CF8;
    color: #FFFFFF;
}

QFrame#StepperBox {
    background-color: #0E121C;
    border: 1px solid rgba(255, 255, 255, 26);
    border-radius: 10px;
}

QFrame#StepperBox:hover {
    border-color: rgba(129, 140, 248, 95);
}

QPushButton[class="StepperBtn"] {
    background-color: rgba(255, 255, 255, 10);
    color: #E2E8F0;
    border: none;
    border-radius: 7px;
    padding: 0px;
    font-size: 16px;
    font-weight: 600;
}

QPushButton[class="StepperBtn"]:hover {
    background-color: rgba(99, 102, 241, 48);
    color: #FFFFFF;
}

QPushButton[class="StepperBtn"]:pressed {
    background-color: rgba(99, 102, 241, 82);
}

QSpinBox#StepperSpin {
    background-color: transparent;
    color: #F8FAFC;
    border: none;
    padding: 0px 2px;
    font-size: 14px;
    font-weight: 700;
}

QFrame#UnitPill {
    background-color: #0E121C;
    border: 1px solid rgba(255, 255, 255, 26);
    border-radius: 10px;
}

QPushButton[class="UnitBtn"] {
    background-color: transparent;
    color: #94A3B8;
    border: none;
    border-radius: 7px;
    padding: 4px 10px;
    font-size: 12px;
    font-weight: 600;
}

QPushButton[class="UnitBtn"]:hover {
    color: #E2E8F0;
    background-color: rgba(255, 255, 255, 10);
}

QPushButton[class="UnitBtn"]:checked {
    background: qlineargradient(x1: 0, y1: 0, x2: 1, y2: 0, stop: 0 #6366F1, stop: 1 #4F46E5);
    color: #FFFFFF;
}

QPushButton[class="SegmentBtn"] {
    background-color: #10141F;
    color: #94A3B8;
    border: 1px solid rgba(255, 255, 255, 22);
    border-radius: 9px;
    padding: 7px 14px;
    font-size: 12px;
    font-weight: 600;
}

QPushButton[class="SegmentBtn"]:hover {
    color: #E2E8F0;
    border-color: rgba(255, 255, 255, 42);
}

QPushButton[class="SegmentBtn"]:checked {
    background-color: rgba(99, 102, 241, 60);
    border-color: #818CF8;
    color: #FFFFFF;
}

QSlider::groove:horizontal {
    height: 6px;
    background: rgba(255, 255, 255, 22);
    border-radius: 3px;
}

QSlider::sub-page:horizontal {
    background: qlineargradient(x1: 0, y1: 0, x2: 1, y2: 0, stop: 0 #6366F1, stop: 1 #22D3EE);
    border-radius: 3px;
}

QSlider::handle:horizontal {
    background: #FFFFFF;
    border: 2px solid #6366F1;
    width: 16px;
    height: 16px;
    margin: -6px 0;
    border-radius: 9px;
}

QLabel#DialogTitle {
    color: #F8FAFC;
    font-size: 16px;
    font-weight: 700;
}

QLabel#DialogSubtitle {
    color: #94A3B8;
    font-size: 12px;
}

QLabel#EmptyState {
    color: #64748B;
    font-size: 13px;
    padding: 36px 16px;
}

QLabel#HintLabel {
    color: #94A3B8;
    font-size: 11px;
}

QLineEdit, QSpinBox, QComboBox {
    background-color: #10141F;
    color: #F1F5F9;
    border: 1px solid rgba(255, 255, 255, 26);
    border-radius: 8px;
    padding: 5px 10px;
    min-height: 22px;
}

QLineEdit:focus, QSpinBox:focus, QComboBox:focus {
    border-color: #6366F1;
}

QComboBox QAbstractItemView {
    background-color: #1B202E;
    color: #F1F5F9;
    selection-background-color: #4F46E5;
}

QTableWidget {
    background-color: #171B26;
    alternate-background-color: #1C2130;
    border: 1px solid rgba(255, 255, 255, 20);
    border-radius: 10px;
    gridline-color: rgba(255, 255, 255, 10);
    color: #E2E8F0;
    selection-background-color: rgba(99, 102, 241, 55);
    outline: none;
}

QTableWidget::item {
    padding: 6px 8px;
}

QHeaderView::section {
    background-color: #1D2230;
    color: #94A3B8;
    border: none;
    border-bottom: 1px solid rgba(255, 255, 255, 16);
    padding: 8px;
    font-size: 11px;
    font-weight: 600;
}

QPushButton {
    background-color: #1E2433;
    color: #E2E8F0;
    border: 1px solid rgba(255, 255, 255, 24);
    border-radius: 8px;
    padding: 6px 13px;
    font-size: 12px;
    font-weight: 500;
}

QPushButton:hover {
    background-color: #2A3247;
    border-color: rgba(255, 255, 255, 48);
}

QPushButton#PrimaryBtn {
    background: qlineargradient(x1: 0, y1: 0, x2: 1, y2: 0, stop: 0 #6366F1, stop: 1 #4F46E5);
    border: 1px solid #818CF8;
    color: #FFFFFF;
    font-weight: 600;
    padding: 7px 18px;
}

QPushButton#PrimaryBtn:hover {
    background: qlineargradient(x1: 0, y1: 0, x2: 1, y2: 0, stop: 0 #5558E6, stop: 1 #4338CA);
}

QPushButton#RowKeepBtn {
    background-color: rgba(16, 185, 129, 32);
    border-color: rgba(52, 211, 153, 95);
    color: #A7F3D0;
    padding: 4px 10px;
    font-size: 11px;
}

QPushButton#RowKeepBtn:hover {
    background-color: rgba(16, 185, 129, 64);
}

QPushButton#RowDeleteBtn {
    background-color: rgba(239, 68, 68, 28);
    border-color: rgba(248, 113, 113, 90);
    color: #FCA5A5;
    padding: 4px 10px;
    font-size: 11px;
}

QPushButton#RowDeleteBtn:hover {
    background-color: rgba(239, 68, 68, 64);
}

QPushButton#RowOpenBtn {
    padding: 4px 8px;
    font-size: 11px;
}
"""

_DIALOG_LIGHT = """
QDialog {
    background-color: #F4F6FB;
    color: #0F172A;
    font-family: "Segoe UI", "SF Pro Text", sans-serif;
}

QFrame#SettingsSidebar {
    background-color: #FFFFFF;
    border-right: 1px solid #E2E8F0;
}

QFrame#SettingsFooter {
    background-color: #FFFFFF;
    border-top: 1px solid #E2E8F0;
}

QLabel#BrandTitle {
    color: #0F172A;
    font-size: 16px;
    font-weight: 700;
}

QLabel#VersionBadge {
    background-color: #EEF2FF;
    color: #4338CA;
    border: 1px solid #C7D2FE;
    border-radius: 8px;
    padding: 1px 6px;
    font-size: 10px;
    font-weight: 600;
}

QPushButton[class="NavBtn"] {
    background-color: transparent;
    color: #475569;
    border: none;
    border-radius: 9px;
    padding: 9px 12px;
    text-align: left;
    font-size: 13px;
    font-weight: 500;
}

QPushButton[class="NavBtn"]:hover {
    background-color: #F1F5F9;
    color: #0F172A;
}

QPushButton[class="NavBtn"]:checked {
    background-color: #EEF2FF;
    color: #3730A3;
    font-weight: 600;
}

QLabel#PageTitle {
    color: #0F172A;
    font-size: 18px;
    font-weight: 700;
}

QLabel#PageSubtitle {
    color: #64748B;
    font-size: 12px;
}

QFrame#SettingCard {
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 12px;
}

QFrame#SettingDivider {
    background-color: #E2E8F0;
    max-height: 1px;
    min-height: 1px;
}

QLabel#CardHeader {
    color: #64748B;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.4px;
}

QLabel#SettingRowTitle {
    color: #0F172A;
    font-size: 13px;
    font-weight: 600;
}

QLabel#SettingRowDesc {
    color: #64748B;
    font-size: 11px;
}

QLabel#ValuePill {
    background-color: #EEF2FF;
    color: #3730A3;
    border: 1px solid #C7D2FE;
    border-radius: 8px;
    padding: 3px 9px;
    font-size: 12px;
    font-weight: 700;
}

QLabel#KeyCap {
    background-color: #F1F5F9;
    color: #312E81;
    border: 1px solid #CBD5E1;
    border-bottom: 2px solid #94A3B8;
    border-radius: 6px;
    padding: 2px 7px;
    font-family: "Cascadia Code", "Consolas", monospace;
    font-size: 11px;
    font-weight: 600;
}

QPushButton[class="ChipBtn"] {
    background-color: #F1F5F9;
    color: #334155;
    border: 1px solid #CBD5E1;
    border-radius: 10px;
    padding: 4px 11px;
    min-height: 18px;
    font-size: 11px;
    font-weight: 600;
}

QPushButton[class="ChipBtn"]:hover {
    background-color: #EEF2FF;
    border-color: #818CF8;
    color: #3730A3;
}

QPushButton[class="ChipBtn"]:checked {
    background-color: #4F46E5;
    border-color: #4F46E5;
    color: #FFFFFF;
}

QFrame#StepperBox {
    background-color: #F8FAFC;
    border: 1px solid #CBD5E1;
    border-radius: 10px;
}

QFrame#StepperBox:hover {
    border-color: #818CF8;
}

QPushButton[class="StepperBtn"] {
    background-color: rgba(15, 23, 42, 10);
    color: #1E293B;
    border: none;
    border-radius: 7px;
    padding: 0px;
    font-size: 16px;
    font-weight: 600;
}

QPushButton[class="StepperBtn"]:hover {
    background-color: #E0E7FF;
    color: #312E81;
}

QPushButton[class="StepperBtn"]:pressed {
    background-color: #C7D2FE;
}

QSpinBox#StepperSpin {
    background-color: transparent;
    color: #0F172A;
    border: none;
    padding: 0px 2px;
    font-size: 14px;
    font-weight: 700;
}

QFrame#UnitPill {
    background-color: #F1F5F9;
    border: 1px solid #CBD5E1;
    border-radius: 10px;
}

QPushButton[class="UnitBtn"] {
    background-color: transparent;
    color: #475569;
    border: none;
    border-radius: 7px;
    padding: 4px 10px;
    font-size: 12px;
    font-weight: 600;
}

QPushButton[class="UnitBtn"]:hover {
    color: #0F172A;
    background-color: rgba(15, 23, 42, 10);
}

QPushButton[class="UnitBtn"]:checked {
    background: qlineargradient(x1: 0, y1: 0, x2: 1, y2: 0, stop: 0 #6366F1, stop: 1 #4F46E5);
    color: #FFFFFF;
}

QPushButton[class="SegmentBtn"] {
    background-color: #F8FAFC;
    color: #475569;
    border: 1px solid #CBD5E1;
    border-radius: 9px;
    padding: 7px 14px;
    font-size: 12px;
    font-weight: 600;
}

QPushButton[class="SegmentBtn"]:hover {
    color: #0F172A;
    border-color: #94A3B8;
}

QPushButton[class="SegmentBtn"]:checked {
    background-color: #EEF2FF;
    border-color: #4F46E5;
    color: #312E81;
}

QSlider::groove:horizontal {
    height: 6px;
    background: #E2E8F0;
    border-radius: 3px;
}

QSlider::sub-page:horizontal {
    background: qlineargradient(x1: 0, y1: 0, x2: 1, y2: 0, stop: 0 #4F46E5, stop: 1 #0891B2);
    border-radius: 3px;
}

QSlider::handle:horizontal {
    background: #FFFFFF;
    border: 2px solid #4F46E5;
    width: 16px;
    height: 16px;
    margin: -6px 0;
    border-radius: 9px;
}

QLabel#DialogTitle {
    color: #0F172A;
    font-size: 16px;
    font-weight: 700;
}

QLabel#DialogSubtitle {
    color: #475569;
    font-size: 12px;
}

QLabel#EmptyState {
    color: #64748B;
    font-size: 13px;
    padding: 36px 16px;
}

QLabel#HintLabel {
    color: #64748B;
    font-size: 11px;
}

QLineEdit, QSpinBox, QComboBox {
    background-color: #FFFFFF;
    color: #0F172A;
    border: 1px solid #CBD5E1;
    border-radius: 8px;
    padding: 5px 10px;
    min-height: 22px;
}

QLineEdit:focus, QSpinBox:focus, QComboBox:focus {
    border-color: #4F46E5;
}

QComboBox QAbstractItemView {
    background-color: #FFFFFF;
    color: #0F172A;
    selection-background-color: #E0E7FF;
    selection-color: #1E1B4B;
}

QTableWidget {
    background-color: #FFFFFF;
    alternate-background-color: #F1F5F9;
    border: 1px solid #CBD5E1;
    border-radius: 10px;
    gridline-color: #E2E8F0;
    color: #0F172A;
    selection-background-color: #E0E7FF;
    selection-color: #1E1B4B;
    outline: none;
}

QTableWidget::item {
    padding: 6px 8px;
}

QHeaderView::section {
    background-color: #F1F5F9;
    color: #475569;
    border: none;
    border-bottom: 1px solid #CBD5E1;
    padding: 8px;
    font-size: 11px;
    font-weight: 600;
}

QPushButton {
    background-color: #FFFFFF;
    color: #1E293B;
    border: 1px solid #CBD5E1;
    border-radius: 8px;
    padding: 6px 13px;
    font-size: 12px;
    font-weight: 500;
}

QPushButton:hover {
    background-color: #F1F5F9;
    border-color: #94A3B8;
}

QPushButton#PrimaryBtn {
    background: qlineargradient(x1: 0, y1: 0, x2: 1, y2: 0, stop: 0 #6366F1, stop: 1 #4F46E5);
    border: 1px solid #4F46E5;
    color: #FFFFFF;
    font-weight: 600;
    padding: 7px 18px;
}

QPushButton#PrimaryBtn:hover {
    background: qlineargradient(x1: 0, y1: 0, x2: 1, y2: 0, stop: 0 #4F46E5, stop: 1 #4338CA);
}

QPushButton#RowKeepBtn {
    background-color: rgba(16, 185, 129, 26);
    border-color: rgba(16, 185, 129, 100);
    color: #047857;
    padding: 4px 10px;
    font-size: 11px;
}

QPushButton#RowKeepBtn:hover {
    background-color: rgba(16, 185, 129, 52);
}

QPushButton#RowDeleteBtn {
    background-color: rgba(239, 68, 68, 22);
    border-color: rgba(220, 38, 38, 95);
    color: #B91C1C;
    padding: 4px 10px;
    font-size: 11px;
}

QPushButton#RowDeleteBtn:hover {
    background-color: rgba(239, 68, 68, 45);
}

QPushButton#RowOpenBtn {
    padding: 4px 8px;
    font-size: 11px;
}
"""


def get_popup_stylesheet(theme_setting: str) -> str:
    return _POPUP_LIGHT if resolve_theme(theme_setting) == "light" else _POPUP_DARK


def get_dialog_stylesheet(theme_setting: str) -> str:
    return _DIALOG_LIGHT if resolve_theme(theme_setting) == "light" else _DIALOG_DARK


# Backward-compatible aliases
POPUP_STYLESHEET = _POPUP_DARK
DIALOG_STYLESHEET = _DIALOG_DARK
