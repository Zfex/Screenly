"""System tray controller coordinating watcher, floating popup, pins, scheduler, DND, settings, and hotkeys."""

from __future__ import annotations

import logging
import sys
from collections import deque
from dataclasses import replace
from pathlib import Path

from PyQt6.QtCore import QObject, QTimer, QUrl, pyqtSignal
from PyQt6.QtGui import QAction, QActionGroup, QDesktopServices, QGuiApplication
from PyQt6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from app.config import AppConfig, format_ttl_label, get_app_data_dir
from app.database import ScreenshotDatabase
from app.dnd import is_fullscreen_app_active
from app.hotkeys import GlobalHotkeyManager
from app.i18n import tr
from app.scheduler import CleanupEngine
from app.ui.icons import create_app_icon
from app.ui.pin_window import PinnedScreenshotWindow
from app.ui.popup_widget import ScreenshotPopupWidget
from app.ui.queue_dialog import QueueDialog
from app.ui.settings_dialog import SettingsDialog
from app.watcher import ScreenshotWatcher

logger = logging.getLogger(__name__)


def _unique_target_path(directory: Path, stem: str, suffix: str) -> Path:
    """Return a non-colliding file path inside directory (appending _1, _2, ... if needed)."""
    candidate = directory / f"{stem}{suffix}"
    counter = 1
    while candidate.exists():
        candidate = directory / f"{stem}_{counter}{suffix}"
        counter += 1
    return candidate


class _WatcherBridge(QObject):
    """Thread-safe bridge from watchdog background thread to Qt UI thread."""

    screenshot_detected = pyqtSignal(str)


class TrayApplication(QObject):
    """Main application controller living in the OS system tray."""

    def __init__(self, qt_app: QApplication) -> None:
        super().__init__()
        self._app = qt_app
        self._data_dir = get_app_data_dir()
        self._config = AppConfig.load(self._data_dir)
        self._db = ScreenshotDatabase(self._data_dir / "screenly.db")
        self._cleanup = CleanupEngine(self._db)

        self._pending_popups: deque[Path] = deque()
        self._popup_active = False
        self._pinned_windows: list[PinnedScreenshotWindow] = []

        # Native global hotkeys (Windows Win32 RegisterHotKey; safe no-op elsewhere)
        self._hotkeys = GlobalHotkeyManager(qt_app)
        self._global_queue_hk_id: int | None = None
        self._popup_hk_ids: list[int] = []

        # Floating screenshot popup
        self._popup = ScreenshotPopupWidget(config=self._config)
        self._popup.decision_made.connect(self._on_popup_decision)
        self._popup.batch_decision_made.connect(self._on_popup_batch_decision)
        self._popup.rename_and_keep_requested.connect(self._on_rename_and_keep)
        self._popup.pin_requested.connect(self._open_pinned_window)
        self._popup.popup_closed.connect(self._on_popup_closed)

        # Queue management window
        self._queue_dialog = QueueDialog(
            db=self._db,
            cleanup_engine=self._cleanup,
            watch_dir_getter=lambda: self._config.watch_dir,
            app_icon=create_app_icon(),
        )
        self._queue_dialog.apply_theme(self._config.theme)
        self._queue_dialog.apply_language(self._config.language)
        self._queue_dialog.queue_changed.connect(self._refresh_tray_state)
        self._queue_dialog.pin_requested.connect(self._open_pinned_window)

        # Settings dialog
        self._settings_dialog = SettingsDialog(
            config=self._config,
            app_icon=create_app_icon(),
        )
        self._settings_dialog.settings_saved.connect(self._apply_new_config)

        # React automatically if OS switches dark/light mode while theme == "system"
        try:
            QGuiApplication.styleHints().colorSchemeChanged.connect(self._on_system_theme_changed)
        except Exception:
            pass

        # System tray icon and menu
        self._tray = QSystemTrayIcon(create_app_icon(), self)
        self._setup_tray_menu()
        self._tray.activated.connect(self._on_tray_activated)
        self._tray.show()

        # Watchdog bridge & filesystem observer
        self._bridge = _WatcherBridge()
        self._bridge.screenshot_detected.connect(self._enqueue_screenshot)
        self._watcher = ScreenshotWatcher(
            watch_dir=self._config.watch_dir,
            on_screenshot_ready=lambda p: self._bridge.screenshot_detected.emit(str(p)),
        )

        # 30-second background scheduler
        self._scheduler_timer = QTimer(self)
        self._scheduler_timer.setInterval(self._config.scheduler_interval_seconds * 1000)
        self._scheduler_timer.timeout.connect(self._run_cleanup_sweep)

        self._register_global_queue_hotkey()
        self._refresh_tray_state()

    def _lang(self) -> str:
        return self._config.language

    def start(self) -> None:
        """Start filesystem watcher and background cleanup scheduler."""
        self._watcher.start()
        self._scheduler_timer.start()
        self._run_cleanup_sweep()

        logger.info("Screenly started. Watching: %s", self._config.watch_dir)
        self._tray.showMessage(
            "Screenly",
            tr("tray_started_msg", self._lang(), watch_dir=self._config.watch_dir),
            QSystemTrayIcon.MessageIcon.Information,
            3000,
        )

    def shutdown(self) -> None:
        """Gracefully stop background threads, close pinned windows, unregister hotkeys, and exit."""
        logger.info("Shutting down Screenly...")
        self._unregister_popup_hotkeys()
        self._hotkeys.unregister_all()
        self._scheduler_timer.stop()
        self._watcher.stop()
        for win in list(self._pinned_windows):
            win.close()
        self._pinned_windows.clear()
        self._popup.hide()
        self._queue_dialog.hide()
        self._settings_dialog.hide()
        self._tray.hide()
        self._app.quit()

    def _setup_tray_menu(self) -> None:
        menu = QMenu()
        lang = self._lang()

        self._action_queue = QAction(tr("tray_queue", lang, count=0), menu)
        font = self._action_queue.font()
        font.setBold(True)
        self._action_queue.setFont(font)
        self._action_queue.triggered.connect(self._open_queue_dialog)
        menu.addAction(self._action_queue)

        self._action_open_folder = QAction(tr("tray_open_folder", lang), menu)
        self._action_open_folder.triggered.connect(self._open_screenshots_folder)
        menu.addAction(self._action_open_folder)

        menu.addSeparator()

        self._action_dnd = QAction(tr("tray_dnd", lang), menu)
        self._action_dnd.setCheckable(True)
        self._action_dnd.setChecked(self._config.dnd_manual)
        self._action_dnd.toggled.connect(self._toggle_manual_dnd)
        menu.addAction(self._action_dnd)

        self._lang_menu = menu.addMenu(tr("tray_language", lang))
        self._lang_action_group = QActionGroup(self._lang_menu)
        self._lang_action_group.setExclusive(True)
        self._lang_actions: dict[str, QAction] = {}
        for mode, key in (("system", "lang_system"), ("ru", "lang_ru"), ("en", "lang_en")):
            act = QAction(tr(key, lang), self._lang_menu)
            act.setCheckable(True)
            act.setChecked(self._config.language == mode)
            act.triggered.connect(lambda _=False, m=mode: self._select_language_from_tray(m))
            self._lang_action_group.addAction(act)
            self._lang_menu.addAction(act)
            self._lang_actions[mode] = act

        self._action_settings = QAction(tr("tray_settings", lang), menu)
        self._action_settings.triggered.connect(self._open_settings_dialog)
        menu.addAction(self._action_settings)

        menu.addSeparator()

        self._action_exit = QAction(tr("tray_exit", lang), menu)
        self._action_exit.triggered.connect(self.shutdown)
        menu.addAction(self._action_exit)

        self._tray.setContextMenu(menu)

    def _retranslate_tray_menu(self) -> None:
        lang = self._lang()
        self._action_open_folder.setText(tr("tray_open_folder", lang))
        self._action_dnd.setText(tr("tray_dnd", lang))
        self._lang_menu.setTitle(tr("tray_language", lang))
        self._lang_actions["system"].setText(tr("lang_system", lang))
        self._lang_actions["ru"].setText(tr("lang_ru", lang))
        self._lang_actions["en"].setText(tr("lang_en", lang))
        if self._config.language in self._lang_actions:
            self._lang_actions[self._config.language].setChecked(True)
        self._action_settings.setText(tr("tray_settings", lang))
        self._action_exit.setText(tr("tray_exit", lang))

    def _select_language_from_tray(self, mode: str) -> None:
        if mode == self._config.language:
            return
        self._apply_new_config(replace(self._config, language=mode))

    def _refresh_tray_state(self) -> None:
        lang = self._lang()
        count = self._db.count()
        self._action_queue.setText(tr("tray_queue", lang, count=count))
        self._tray.setIcon(create_app_icon(badge_count=count))

        dnd_status = tr("tray_dnd_on_suffix", lang) if self._config.dnd_manual else ""
        self._tray.setToolTip(
            tr(
                "tray_tooltip",
                lang,
                dnd=dnd_status,
                watch_dir=self._config.watch_dir,
                count=count,
            )
        )

    def _on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self._open_queue_dialog()
        elif reason == QSystemTrayIcon.ActivationReason.Trigger and sys.platform != "darwin":
            self._open_queue_dialog()

    def _open_queue_dialog(self) -> None:
        self._queue_dialog.refresh_list()
        self._queue_dialog.show()
        self._queue_dialog.raise_()
        self._queue_dialog.activateWindow()

    def _open_settings_dialog(self) -> None:
        self._settings_dialog.load_from_config(self._config)
        self._settings_dialog.show()
        self._settings_dialog.raise_()
        self._settings_dialog.activateWindow()

    def _open_screenshots_folder(self) -> None:
        folder = Path(self._config.watch_dir)
        folder.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))

    def _open_pinned_window(self, raw_path: str) -> None:
        path = Path(raw_path)
        if not path.exists():
            return
        win = PinnedScreenshotWindow(path, language=self._lang())
        if not win.is_valid:
            win.close()
            return
        win.closed.connect(self._on_pinned_closed)
        self._pinned_windows.append(win)
        win.show()
        win.raise_()

    def _on_pinned_closed(self, win: object) -> None:
        try:
            self._pinned_windows.remove(win)  # type: ignore[arg-type]
        except ValueError:
            pass

    def _toggle_manual_dnd(self, checked: bool) -> None:
        self._config.dnd_manual = checked
        self._config.save(self._data_dir)
        self._refresh_tray_state()

    def _apply_new_config(self, new_config: AppConfig) -> None:
        old_watch_dir = self._config.watch_dir
        self._config = new_config
        self._config.save(self._data_dir)

        if new_config.watch_dir != old_watch_dir:
            self._watcher.set_watch_dir(new_config.watch_dir)

        self._popup.apply_config(new_config)
        self._queue_dialog.apply_theme(new_config.theme)
        self._queue_dialog.apply_language(new_config.language)
        self._settings_dialog.apply_theme(new_config.theme)
        self._settings_dialog.apply_language(new_config.language)
        for win in self._pinned_windows:
            win.set_language(new_config.language)
        self._action_dnd.setChecked(new_config.dnd_manual)

        self._retranslate_tray_menu()
        self._register_global_queue_hotkey()
        self._refresh_tray_state()
        if self._queue_dialog.isVisible():
            self._queue_dialog.refresh_list()

        logger.info(
            "Settings updated: corner=%s, theme=%s, lang=%s, watch_dir=%s",
            new_config.popup_corner,
            new_config.theme,
            new_config.language,
            new_config.watch_dir,
        )

    def _on_system_theme_changed(self, *_args) -> None:
        if self._config.theme == "system":
            self._popup.apply_config(self._config)
            self._queue_dialog.apply_theme("system")
            self._settings_dialog.apply_theme("system")

    # --- Hotkey management ---

    def _register_global_queue_hotkey(self) -> None:
        self._hotkeys.unregister(self._global_queue_hk_id)
        self._global_queue_hk_id = None
        if self._config.hotkeys_enabled and self._config.global_queue_hotkey:
            self._global_queue_hk_id = self._hotkeys.register(
                self._config.global_queue_hotkey,
                self._open_queue_dialog,
            )

    def _register_popup_hotkeys(self) -> None:
        self._unregister_popup_hotkeys()
        if not self._config.hotkeys_enabled:
            return
        bindings = [
            ("Alt+1", lambda: self._popup.trigger_preset(0)),
            ("Alt+2", lambda: self._popup.trigger_preset(1)),
            ("Alt+3", self._popup.trigger_forever),
            ("Alt+Delete", self._popup.trigger_delete),
            ("Alt+C", self._popup.trigger_ocr),
            ("Alt+P", self._popup.trigger_pin),
        ]
        for shortcut, cb in bindings:
            hk_id = self._hotkeys.register(shortcut, cb)
            if hk_id is not None:
                self._popup_hk_ids.append(hk_id)

    def _unregister_popup_hotkeys(self) -> None:
        for hk_id in self._popup_hk_ids:
            self._hotkeys.unregister(hk_id)
        self._popup_hk_ids.clear()

    # --- Screenshot detection & popup queue ---

    def _is_dnd_active(self) -> bool:
        if self._config.dnd_manual:
            return True
        if self._config.dnd_fullscreen_auto and is_fullscreen_app_active():
            return True
        return False

    def _enqueue_screenshot(self, raw_path: str) -> None:
        path = Path(raw_path)
        if not path.exists():
            return

        # DND mode: silently schedule with the default TTL without disturbing the user
        if self._is_dnd_active():
            preset = self._config.default_preset
            label = format_ttl_label(preset.seconds, self._lang())
            self._db.schedule_file(
                path,
                ttl_seconds=preset.seconds,
                ttl_label=tr("dnd_suffix", self._lang(), label=label),
            )
            self._refresh_tray_state()
            if self._queue_dialog.isVisible():
                self._queue_dialog.refresh_list()
            logger.info("DND active — silently scheduled '%s' for %s.", path.name, label)
            return

        self._pending_popups.append(path)
        if self._popup_active:
            self._popup.set_queued_count(len(self._pending_popups))
        else:
            self._show_next_popup()

    def _show_next_popup(self) -> None:
        while self._pending_popups:
            next_path = self._pending_popups.popleft()
            if next_path.exists():
                self._popup_active = True
                self._popup.show_screenshot(next_path, pending_after_current=len(self._pending_popups))
                self._register_popup_hotkeys()
                return
        self._popup_active = False

    def _apply_decision_to_path(self, path: Path, action: str) -> None:
        lang = self._lang()
        if action == "preset_0":
            preset = self._config.ttl_presets[0]
            self._db.schedule_file(
                path,
                ttl_seconds=preset.seconds,
                ttl_label=format_ttl_label(preset.seconds, lang),
            )
        elif action == "preset_1":
            preset = self._config.ttl_presets[1]
            self._db.schedule_file(
                path,
                ttl_seconds=preset.seconds,
                ttl_label=format_ttl_label(preset.seconds, lang),
            )
        elif action == "auto_default":
            preset = self._config.default_preset
            label = format_ttl_label(preset.seconds, lang)
            self._db.schedule_file(
                path,
                ttl_seconds=preset.seconds,
                ttl_label=tr("auto_suffix", lang, label=label),
            )
        elif action == "forever":
            self._db.remove_by_path(path)
        elif action == "delete_now":
            ok, err = self._cleanup.trash_now(path)
            if not ok and err:
                self._tray.showMessage(
                    tr("tray_delete_err_title", lang),
                    f"{path.name}: {err}",
                    QSystemTrayIcon.MessageIcon.Warning,
                    4000,
                )

    def _on_popup_decision(self, raw_path: str, action: str) -> None:
        self._unregister_popup_hotkeys()
        self._apply_decision_to_path(Path(raw_path), action)
        self._refresh_tray_state()
        if self._queue_dialog.isVisible():
            self._queue_dialog.refresh_list()

    def _on_popup_batch_decision(self, raw_path: str, action: str) -> None:
        """Apply the chosen action to the current screenshot AND all pending popups."""
        self._unregister_popup_hotkeys()
        targets: list[Path] = [Path(raw_path)]
        while self._pending_popups:
            queued = self._pending_popups.popleft()
            if queued.exists():
                targets.append(queued)

        for path in targets:
            self._apply_decision_to_path(path, action)

        logger.info("Applied batch action '%s' to %d screenshots.", action, len(targets))
        self._refresh_tray_state()
        if self._queue_dialog.isVisible():
            self._queue_dialog.refresh_list()

    def _on_rename_and_keep(self, raw_path: str, new_stem: str) -> None:
        """Safely rename a screenshot kept forever without re-triggering the watcher."""
        old_path = Path(raw_path)
        self._unregister_popup_hotkeys()

        if old_path.exists():
            target = _unique_target_path(old_path.parent, new_stem, old_path.suffix)
            self._watcher.ignore_path(target, ttl_seconds=6.0)
            try:
                old_path.rename(target)
                logger.info("Renamed and kept forever: '%s' -> '%s'", old_path.name, target.name)
                self._db.remove_by_path(target)
            except OSError as exc:
                logger.warning("Failed to rename '%s' to '%s': %s", old_path, target, exc)
                self._tray.showMessage(
                    tr("tray_rename_err_title", self._lang()),
                    f"{old_path.name}: {exc}",
                    QSystemTrayIcon.MessageIcon.Warning,
                    4000,
                )

        self._db.remove_by_path(old_path)
        self._refresh_tray_state()
        if self._queue_dialog.isVisible():
            self._queue_dialog.refresh_list()

    def _on_popup_closed(self) -> None:
        self._unregister_popup_hotkeys()
        self._popup_active = False
        self._show_next_popup()

    def _run_cleanup_sweep(self) -> None:
        report = self._cleanup.run_sweep()
        if report.changed:
            self._refresh_tray_state()
            if self._queue_dialog.isVisible():
                self._queue_dialog.refresh_list()
