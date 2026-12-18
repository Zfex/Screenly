"""Lightweight RU / EN localization with OS locale detection for Screenly."""

from __future__ import annotations

import locale
from typing import Any

VALID_LANGUAGES = ("system", "ru", "en")


def detect_system_language() -> str:
    """Detect whether the OS UI prefers Russian ('ru') or English ('en')."""
    try:
        from PyQt6.QtCore import QLocale

        name = QLocale.system().name().lower()
        if name.startswith("ru"):
            return "ru"
        if name:
            return "en"
    except Exception:
        pass

    try:
        loc = (locale.getlocale()[0] or "").lower()
        if loc.startswith("ru") or "russian" in loc:
            return "ru"
    except Exception:
        pass

    return "en"


def resolve_language(setting: str) -> str:
    """Resolve 'system' | 'ru' | 'en' into 'ru' or 'en'."""
    if setting in ("ru", "en"):
        return setting
    return detect_system_language()


def format_ttl_label_i18n(seconds: int, lang: str = "ru") -> str:
    """Format a TTL duration in seconds into a concise localized label."""
    sec = max(60, int(seconds))
    code = resolve_language(lang)

    if code == "en":
        if sec % 86400 == 0:
            days = sec // 86400
            if days == 1:
                return "24 hours"
            return f"{days} days"
        if sec % 3600 == 0:
            hours = sec // 3600
            return "1 hour" if hours == 1 else f"{hours} hours"
        mins = max(1, round(sec / 60))
        return f"{mins} min"

    # Russian
    if sec % 86400 == 0:
        days = sec // 86400
        if days == 1:
            return "24 часа"
        if 2 <= days % 10 <= 4 and not (12 <= days % 100 <= 14):
            return f"{days} дня"
        if days % 10 == 1 and days % 100 != 11:
            return f"{days} день"
        return f"{days} дней"
    if sec % 3600 == 0:
        hours = sec // 3600
        if hours % 10 == 1 and hours % 100 != 11:
            return f"{hours} час"
        if 2 <= hours % 10 <= 4 and not (12 <= hours % 100 <= 14):
            return f"{hours} часа"
        return f"{hours} часов"
    mins = max(1, round(sec / 60))
    return f"{mins} мин"


def format_remaining_time_i18n(seconds: float, lang: str = "ru") -> str:
    """Format remaining seconds into a concise localized countdown string."""
    total = int(max(0, round(seconds)))
    code = resolve_language(lang)

    if code == "en":
        if total == 0:
            return "Deleting…"
        hours, rem = divmod(total, 3600)
        minutes, secs = divmod(rem, 60)
        if hours > 0:
            return f"{hours}h {minutes:02d}m"
        if minutes > 0:
            return f"{minutes}m {secs:02d}s"
        return f"{secs}s"

    if total == 0:
        return "Удаляется…"
    hours, rem = divmod(total, 3600)
    minutes, secs = divmod(rem, 60)
    if hours > 0:
        return f"{hours} ч {minutes:02d} мин"
    if minutes > 0:
        return f"{minutes} мин {secs:02d} сек"
    return f"{secs} сек"


_STRINGS: dict[str, dict[str, str]] = {
    "ru": {
        # Common
        "app_running_msg": "Приложение Screenly уже запущено и работает в системном трее.",
        "tray_unavailable_title": "Ошибка запуска",
        "tray_unavailable_msg": "Системный трей недоступен в текущей среде рабочего стола.",
        "cancel": "Отмена",
        "save": "Сохранить",
        "close": "Закрыть",
        "open": "Открыть",
        "delete": "Удалить",
        "keep": "Оставить",
        "refresh": "Обновить",
        "browse": "Выбрать",
        "sec_short": "с",
        # Units
        "unit_min": "мин",
        "unit_hour": "ч",
        "unit_day": "дн",
        # Corners
        "corner_top_left": "Левый верхний угол",
        "corner_top_right": "Правый верхний угол",
        "corner_bottom_left": "Левый нижний угол",
        "corner_bottom_right": "Правый нижний угол",
        # Tray
        "tray_started_msg": "Отслеживание скриншотов запущено:\n{watch_dir}",
        "tray_queue": "Очередь на удаление ({count})",
        "tray_open_folder": "Открыть папку со скриншотами",
        "tray_dnd": "Не беспокоить (DND)",
        "tray_language": "Язык",
        "tray_settings": "Настройки…",
        "tray_exit": "Выход",
        "tray_dnd_on_suffix": " • Не беспокоить (ВКЛ)",
        "tray_tooltip": "Screenly{dnd}\nПапка: {watch_dir}\nВ очереди на удаление: {count}",
        "tray_delete_err_title": "Не удалось удалить скриншот",
        "tray_rename_err_title": "Не удалось переименовать файл",
        "auto_suffix": "{label} (авто)",
        "dnd_suffix": "{label} (DND)",
        # Popup
        "popup_new_screenshot": "Новый скриншот",
        "popup_preview_tooltip": "Открыть скриншот",
        "popup_preview_unavailable": "Предпросмотр недоступен",
        "popup_ocr_btn": "Текст",
        "popup_ocr_tooltip": "Распознать текст со скриншота и скопировать в буфер (Alt+C / C)",
        "popup_ocr_busy": "OCR…",
        "popup_ocr_copied": "Скопировано",
        "popup_ocr_copied_tip": "Скопировано символов: {count}",
        "popup_ocr_empty": "Нет текста",
        "popup_ocr_empty_tip": "На изображении не найден распознаваемый текст",
        "popup_ocr_error": "Ошибка OCR",
        "popup_ocr_error_tip": "Не удалось выполнить OCR",
        "popup_pin_tooltip": "Закрепить скриншот поверх всех окон (Alt+P / P)",
        "popup_batch_off": "+{count}",
        "popup_batch_on": "Ко всем ({total})",
        "popup_batch_tip": "Применить следующее действие ко всем скриншотам в очереди ({total})",
        "popup_forever": "Навсегда",
        "popup_delete": "Удалить",
        "popup_tip_preset": "Удалить через {label}",
        "popup_tip_forever": "Оставить навсегда с переименованием",
        "popup_tip_delete": "Удалить файл в корзину",
        "popup_rename_hint": "Имя файла для сохранения",
        "popup_rename_placeholder": "чек_доставка",
        "popup_rename_save_tip": "Сохранить с новым именем (Enter)",
        "popup_rename_skip": "Оставить имя",
        "popup_rename_skip_tip": "Оставить исходное имя (Esc)",
        "popup_status_rename": "Переименование · пауза",
        "popup_status_ocr": "Распознавание текста · пауза",
        "popup_status_paused": "Пауза · {sec:02d} с",
        "popup_status_auto": "Авто {label} · {sec:02d} с",
        "popup_status_batch": "Ко всем ({total}) · пауза",
        # Pin window
        "pin_title": "Screenly — Закреплённый скриншот",
        "pin_copy": "Копировать",
        "pin_copied": "Скопировано",
        "pin_reset_zoom": "Масштаб 100%",
        "pin_opacity": "Прозрачность",
        "pin_close": "Закрыть (Esc)",
        "pin_hint": "Колесо — масштаб · Ctrl+колесо — прозрачность · Двойной клик или Esc — закрыть",
        # Queue dialog
        "queue_window_title": "Очередь на удаление",
        "queue_title": "Очередь на удаление",
        "queue_subtitle": "{watch_dir}  ·  в очереди: {count}",
        "queue_subtitle_filtered": "{watch_dir}  ·  показано {shown} из {count}",
        "queue_search_placeholder": "Поиск по имени файла…",
        "queue_col_file": "Скриншот",
        "queue_col_ttl": "Таймер",
        "queue_col_left": "Осталось",
        "queue_col_actions": "Действия",
        "queue_empty": "В очереди нет скриншотов на удаление\nНовые снимки появятся здесь после назначения таймера",
        "queue_empty_search": "По запросу ничего не найдено",
        "queue_open_folder": "Открыть папку",
        "queue_cancel_all": "Оставить все навсегда",
        "queue_keep_tip": "Убрать из очереди и оставить файл навсегда",
        "queue_delete_tip": "Переместить файл в корзину сейчас",
        "queue_extend_1h": "+1 ч",
        "queue_extend_24h": "+24 ч",
        "queue_extend_1h_tip": "Продлить таймер на 1 час",
        "queue_extend_24h_tip": "Продлить таймер на 24 часа",
        "queue_preview_empty": "Выберите скриншот в списке для предпросмотра",
        "queue_preview_pin": "Закрепить",
        "queue_preview_pin_tip": "Закрепить скриншот поверх всех окон",
        "queue_preview_meta": "{dims} · {size}",
        "queue_delete_err_title": "Не удалось удалить файл",
        "queue_cancel_all_title": "Отменить удаление всех файлов?",
        "queue_cancel_all_msg": "Убрать из очереди все {count} скриншот(ов) и сохранить их навсегда?",
        "queue_missing_title": "Файл не найден",
        "queue_missing_msg": "Файл уже отсутствует:\n{path}",
        # Settings dialog
        "settings_window_title": "Настройки",
        "nav_general": "Общие",
        "nav_appearance": "Внешний вид",
        "nav_timers": "Таймеры",
        "nav_hotkeys": "Горячие клавиши",
        "sidebar_hint": "Работает локально",
        "footer_note": "Настройки применяются сразу",
        "general_title": "Общие",
        "general_subtitle": "Папка отслеживания, язык, автозагрузка и режим фокуса",
        "card_folder": "Папка со скриншотами",
        "card_folder_desc": "Отслеживаются новые PNG, JPG, WebP и BMP файлы в выбранной папке",
        "row_language": "Язык интерфейса",
        "row_language_desc": "Применяется ко всем окнам, карточке и меню трея",
        "lang_system": "Системный",
        "lang_ru": "Русский",
        "lang_en": "English",
        "row_autostart": "Запускать вместе с системой",
        "row_autostart_desc": "Стартовать Screenly в трее при входе в Windows или macOS",
        "row_dnd": "Автоматический режим «Не беспокоить»",
        "row_dnd_desc": "Скрывать карточку во время игр, видео и звонков и сразу назначать таймер по умолчанию",
        "appearance_title": "Внешний вид",
        "appearance_subtitle": "Тема оформления, положение карточки и поведение таймера",
        "card_theme": "Тема оформления",
        "theme_system": "Системная",
        "theme_dark": "Тёмная",
        "theme_light": "Светлая",
        "card_position": "Положение на экране",
        "card_position_desc": "Выберите угол монитора с курсором, в котором появляется карточка",
        "row_dismiss": "Время до автоскрытия",
        "row_hover_pause": "Пауза таймера при наведении",
        "row_hover_pause_desc": "Останавливать обратный отсчёт, пока курсор находится над карточкой",
        "timers_title": "Таймеры удаления",
        "timers_subtitle": "Настройте два пресета кнопок и срок хранения по умолчанию",
        "preset_0_title": "Первая кнопка",
        "preset_0_desc": "Короткий срок для быстрых пересылок",
        "preset_1_title": "Вторая кнопка",
        "preset_1_desc": "Длинный срок для задач на день или неделю",
        "default_ttl_title": "Таймер по умолчанию",
        "default_ttl_desc": "Назначается автоматически после автоскрытия карточки или в режиме «Не беспокоить»",
        "default_btn_0": "Первая кнопка · {label}",
        "default_btn_1": "Вторая кнопка · {label}",
        "hotkeys_title": "Горячие клавиши",
        "hotkeys_subtitle": "Управление карточкой с клавиатуры и глобальный вызов очереди",
        "row_hotkeys_enable": "Включить горячие клавиши",
        "row_hotkeys_enable_desc": "Глобальный вызов очереди и сочетания клавиш при открытой карточке",
        "row_global_queue": "Открыть окно очереди",
        "row_global_queue_desc": "Работает из любого приложения, например Ctrl+Alt+S или Ctrl+Shift+Q",
        "card_hotkeys_map": "Клавиши при открытой карточке",
        "hk_col_global": "Глобально",
        "hk_col_focus": "В фокусе",
        "hk_col_action": "Действие",
        "hk_preset_0": "Назначить таймер первой кнопки",
        "hk_preset_1": "Назначить таймер второй кнопки",
        "hk_forever": "Оставить навсегда с переименованием",
        "hk_delete": "Переместить скриншот в корзину",
        "hk_ocr": "Распознать и скопировать текст (OCR)",
        "hk_pin": "Закрепить скриншот поверх всех окон",
        "hk_esc": "Скрыть и назначить таймер по умолчанию",
        "browse_folder_title": "Выберите папку со скриншотами",
        "bad_hotkey_title": "Некорректная комбинация клавиш",
        "bad_hotkey_msg": "Не удалось распознать комбинацию «{hotkey}».\nИспользуйте формат вида Ctrl+Alt+S или Ctrl+Shift+Q.",
        "autostart_err_title": "Автозагрузка",
        "ocr_err_no_packs": "В Windows не установлены языковые пакеты OCR.",
        "ocr_err_open_image": "Не удалось открыть изображение.",
        "ocr_err_unavailable": "OCR недоступен: установите Tesseract или pyobjc-framework-Vision (macOS).",
        "ocr_err_tesseract": "Ошибка Tesseract OCR",
        "ocr_err_missing_file": "Файл скриншота не найден.",
        "autostart_err_msg": "Не удалось обновить автозагрузку:\n{err}",
    },
    "en": {
        # Common
        "app_running_msg": "Screenly is already running in the system tray.",
        "tray_unavailable_title": "Launch error",
        "tray_unavailable_msg": "System tray is not available in this desktop environment.",
        "cancel": "Cancel",
        "save": "Save",
        "close": "Close",
        "open": "Open",
        "delete": "Delete",
        "keep": "Keep",
        "refresh": "Refresh",
        "browse": "Browse",
        "sec_short": "s",
        # Units
        "unit_min": "min",
        "unit_hour": "h",
        "unit_day": "d",
        # Corners
        "corner_top_left": "Top-left corner",
        "corner_top_right": "Top-right corner",
        "corner_bottom_left": "Bottom-left corner",
        "corner_bottom_right": "Bottom-right corner",
        # Tray
        "tray_started_msg": "Screenshot monitoring started:\n{watch_dir}",
        "tray_queue": "Deletion queue ({count})",
        "tray_open_folder": "Open screenshots folder",
        "tray_dnd": "Do Not Disturb (DND)",
        "tray_language": "Language",
        "tray_settings": "Settings…",
        "tray_exit": "Quit",
        "tray_dnd_on_suffix": " • Do Not Disturb (ON)",
        "tray_tooltip": "Screenly{dnd}\nFolder: {watch_dir}\nQueued for deletion: {count}",
        "tray_delete_err_title": "Could not delete screenshot",
        "tray_rename_err_title": "Could not rename file",
        "auto_suffix": "{label} (auto)",
        "dnd_suffix": "{label} (DND)",
        # Popup
        "popup_new_screenshot": "New screenshot",
        "popup_preview_tooltip": "Open screenshot",
        "popup_preview_unavailable": "Preview unavailable",
        "popup_ocr_btn": "Text",
        "popup_ocr_tooltip": "Extract text with offline OCR and copy to clipboard (Alt+C / C)",
        "popup_ocr_busy": "OCR…",
        "popup_ocr_copied": "Copied",
        "popup_ocr_copied_tip": "Copied {count} characters",
        "popup_ocr_empty": "No text",
        "popup_ocr_empty_tip": "No readable text found in this screenshot",
        "popup_ocr_error": "OCR error",
        "popup_ocr_error_tip": "Could not run OCR",
        "popup_pin_tooltip": "Pin screenshot on top of all windows (Alt+P / P)",
        "popup_batch_off": "+{count}",
        "popup_batch_on": "All ({total})",
        "popup_batch_tip": "Apply the next action to all queued screenshots ({total})",
        "popup_forever": "Forever",
        "popup_delete": "Delete",
        "popup_tip_preset": "Delete in {label}",
        "popup_tip_forever": "Keep forever with quick rename",
        "popup_tip_delete": "Move file to Trash",
        "popup_rename_hint": "File name to keep",
        "popup_rename_placeholder": "receipt_delivery",
        "popup_rename_save_tip": "Save with new name (Enter)",
        "popup_rename_skip": "Keep name",
        "popup_rename_skip_tip": "Keep original name (Esc)",
        "popup_status_rename": "Renaming · paused",
        "popup_status_ocr": "Recognizing text · paused",
        "popup_status_paused": "Paused · {sec:02d}s",
        "popup_status_auto": "Auto {label} · {sec:02d}s",
        "popup_status_batch": "Apply to all ({total}) · paused",
        # Pin window
        "pin_title": "Screenly — Pinned screenshot",
        "pin_copy": "Copy",
        "pin_copied": "Copied",
        "pin_reset_zoom": "Reset zoom 100%",
        "pin_opacity": "Opacity",
        "pin_close": "Close (Esc)",
        "pin_hint": "Wheel to zoom · Ctrl+Wheel for opacity · Double-click or Esc to close",
        # Queue dialog
        "queue_window_title": "Deletion Queue",
        "queue_title": "Deletion queue",
        "queue_subtitle": "{watch_dir}  ·  queued: {count}",
        "queue_subtitle_filtered": "{watch_dir}  ·  showing {shown} of {count}",
        "queue_search_placeholder": "Search by filename…",
        "queue_col_file": "Screenshot",
        "queue_col_ttl": "Timer",
        "queue_col_left": "Remaining",
        "queue_col_actions": "Actions",
        "queue_empty": "No screenshots queued for deletion\nNew captures appear here once a timer is assigned",
        "queue_empty_search": "No screenshots match your search",
        "queue_open_folder": "Open folder",
        "queue_cancel_all": "Keep all forever",
        "queue_keep_tip": "Remove from queue and keep forever",
        "queue_delete_tip": "Move file to Trash immediately",
        "queue_extend_1h": "+1h",
        "queue_extend_24h": "+24h",
        "queue_extend_1h_tip": "Extend timer by 1 hour",
        "queue_extend_24h_tip": "Extend timer by 24 hours",
        "queue_preview_empty": "Select a screenshot to preview",
        "queue_preview_pin": "Pin",
        "queue_preview_pin_tip": "Pin screenshot on top of all windows",
        "queue_preview_meta": "{dims} · {size}",
        "queue_delete_err_title": "Could not delete file",
        "queue_cancel_all_title": "Cancel all scheduled deletions?",
        "queue_cancel_all_msg": "Remove all {count} screenshot(s) from the queue and keep them forever?",
        "queue_missing_title": "File not found",
        "queue_missing_msg": "File no longer exists:\n{path}",
        # Settings dialog
        "settings_window_title": "Settings",
        "nav_general": "General",
        "nav_appearance": "Appearance",
        "nav_timers": "Timers",
        "nav_hotkeys": "Shortcuts",
        "sidebar_hint": "100% local",
        "footer_note": "Changes apply immediately",
        "general_title": "General",
        "general_subtitle": "Watched folder, language, startup, and focus mode",
        "card_folder": "Screenshots folder",
        "card_folder_desc": "Watches new PNG, JPG, WebP, and BMP files in the selected folder",
        "row_language": "Interface language",
        "row_language_desc": "Applies to all windows, popup card, and tray menu",
        "lang_system": "System",
        "lang_ru": "Русский",
        "lang_en": "English",
        "row_autostart": "Launch at system startup",
        "row_autostart_desc": "Start Screenly in the tray when signing in to Windows or macOS",
        "row_dnd": "Automatic Do Not Disturb",
        "row_dnd_desc": "Hide the popup during games, videos, or calls and assign the default timer silently",
        "appearance_title": "Appearance",
        "appearance_subtitle": "Theme, popup screen corner, and countdown behavior",
        "card_theme": "Theme",
        "theme_system": "System",
        "theme_dark": "Dark",
        "theme_light": "Light",
        "card_position": "Screen corner",
        "card_position_desc": "Choose the corner on the cursor's monitor where the card appears",
        "row_dismiss": "Auto-dismiss delay",
        "row_hover_pause": "Pause countdown on hover",
        "row_hover_pause_desc": "Hold the timer while your cursor is over the card",
        "timers_title": "Deletion timers",
        "timers_subtitle": "Configure both preset buttons and the default lifetime",
        "preset_0_title": "First button",
        "preset_0_desc": "Short lifetime for quick shares",
        "preset_1_title": "Second button",
        "preset_1_desc": "Longer lifetime for daily or weekly tasks",
        "default_ttl_title": "Default timer",
        "default_ttl_desc": "Assigned automatically on auto-dismiss or while Do Not Disturb is active",
        "default_btn_0": "First button · {label}",
        "default_btn_1": "Second button · {label}",
        "hotkeys_title": "Keyboard shortcuts",
        "hotkeys_subtitle": "Quick card actions and global queue shortcut",
        "row_hotkeys_enable": "Enable keyboard shortcuts",
        "row_hotkeys_enable_desc": "Global queue shortcut and hotkeys while the popup is visible",
        "row_global_queue": "Open deletion queue",
        "row_global_queue_desc": "Works from any app, e.g. Ctrl+Alt+S or Ctrl+Shift+Q",
        "card_hotkeys_map": "Shortcuts while popup is visible",
        "hk_col_global": "Global",
        "hk_col_focus": "Focused",
        "hk_col_action": "Action",
        "hk_preset_0": "Assign first button timer",
        "hk_preset_1": "Assign second button timer",
        "hk_forever": "Keep forever with quick rename",
        "hk_delete": "Move screenshot to Trash",
        "hk_ocr": "Extract and copy text (OCR)",
        "hk_pin": "Pin screenshot on top of windows",
        "hk_esc": "Dismiss and assign default timer",
        "browse_folder_title": "Select screenshots folder",
        "bad_hotkey_title": "Invalid shortcut",
        "bad_hotkey_msg": "Could not parse shortcut \"{hotkey}\".\nUse a format like Ctrl+Alt+S or Ctrl+Shift+Q.",
        "autostart_err_title": "Startup",
        "ocr_err_no_packs": "No Windows OCR language packs installed.",
        "ocr_err_open_image": "Could not open image file.",
        "ocr_err_unavailable": "OCR unavailable: install Tesseract or pyobjc-framework-Vision (macOS).",
        "ocr_err_tesseract": "Tesseract OCR failed",
        "ocr_err_missing_file": "Screenshot file not found.",
        "autostart_err_msg": "Could not update startup setting:\n{err}",
    },
}


def tr(key: str, lang: str = "ru", **kwargs: Any) -> str:
    """Translate a key into the resolved language with optional format arguments."""
    code = resolve_language(lang)
    table = _STRINGS.get(code, _STRINGS["ru"])
    template = table.get(key) or _STRINGS["ru"].get(key, key)
    if kwargs:
        return template.format(**kwargs)
    return template
