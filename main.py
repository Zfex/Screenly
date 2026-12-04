"""Entry point for Ephemeral Screenshot Widget."""

from __future__ import annotations

import logging
import signal
import sys
from logging.handlers import RotatingFileHandler

from PyQt6.QtCore import QLockFile, QTimer
from PyQt6.QtWidgets import QApplication, QMessageBox, QSystemTrayIcon

from app.config import APP_NAME, get_app_data_dir
from app.ui.icons import create_app_icon
from app.ui.tray_app import TrayApplication


def _configure_logging() -> None:
    log_file = get_app_data_dir() / "app.log"
    handlers: list[logging.Handler] = [
        RotatingFileHandler(log_file, maxBytes=1_000_000, backupCount=2, encoding="utf-8"),
    ]
    if sys.stdout is not None:
        handlers.append(logging.StreamHandler(sys.stdout))

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=handlers,
    )


def main() -> int:
    _configure_logging()
    logger = logging.getLogger(__name__)

    qt_app = QApplication(sys.argv)
    qt_app.setApplicationName(APP_NAME)
    qt_app.setApplicationDisplayName("Screenly")
    qt_app.setWindowIcon(create_app_icon())
    # Crucial for tray apps: closing dialogs or hiding the popup must not quit the app
    qt_app.setQuitOnLastWindowClosed(False)

    # Single-instance guard so two tray icons & watchers never run simultaneously
    lock_path = str(get_app_data_dir() / "app.lock")
    lock_file = QLockFile(lock_path)
    lock_file.setStaleLockTime(0)
    if not lock_file.tryLock(100):
        logger.warning("Another instance is already running (lock: %s).", lock_path)
        QMessageBox.information(
            None,
            "Screenly",
            "Приложение Screenly уже запущено и работает в системном трее.",
        )
        return 0

    if not QSystemTrayIcon.isSystemTrayAvailable():
        logger.error("System tray is not available on this desktop environment.")
        QMessageBox.critical(
            None,
            "Ошибка запуска",
            "Системный трей недоступен в текущей среде рабочего стола.",
        )
        return 1

    controller = TrayApplication(qt_app)
    controller.start()

    # Allow Ctrl+C to cleanly stop the app only when launched from an interactive terminal
    sig_timer: QTimer | None = None
    if sys.stdin is not None and sys.stdin.isatty():
        signal.signal(signal.SIGINT, lambda *_: controller.shutdown())
        sig_timer = QTimer()
        sig_timer.setInterval(250)
        sig_timer.timeout.connect(lambda: None)
        sig_timer.start()

    try:
        return qt_app.exec()
    finally:
        lock_file.unlock()


if __name__ == "__main__":
    sys.exit(main())
