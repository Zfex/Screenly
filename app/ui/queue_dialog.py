"""Dialog window displaying all screenshots queued for scheduled deletion."""

from __future__ import annotations

import time
from pathlib import Path

from PyQt6.QtCore import QSize, Qt, QTimer, QUrl, pyqtSignal
from PyQt6.QtGui import QDesktopServices, QIcon, QPixmap
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.database import ScheduledItem, ScreenshotDatabase
from app.scheduler import CleanupEngine
from app.ui.styles import get_dialog_stylesheet


def format_remaining_time(seconds: float) -> str:
    """Format remaining seconds into a concise Russian countdown string."""
    total = int(max(0, round(seconds)))
    if total == 0:
        return "Удаляется..."
    hours, rem = divmod(total, 3600)
    minutes, secs = divmod(rem, 60)
    if hours > 0:
        return f"{hours} ч {minutes:02d} мин"
    if minutes > 0:
        return f"{minutes} мин {secs:02d} сек"
    return f"{secs} сек"


class QueueDialog(QDialog):
    """Shows all scheduled screenshots and lets the user cancel or delete immediately."""

    queue_changed = pyqtSignal()

    def __init__(
        self,
        db: ScreenshotDatabase,
        cleanup_engine: CleanupEngine,
        watch_dir_getter,
        app_icon: QIcon,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._db = db
        self._cleanup = cleanup_engine
        self._watch_dir_getter = watch_dir_getter
        self._items: list[ScheduledItem] = []

        self.setWindowTitle("Screenly — Очередь на удаление")
        self.setWindowIcon(app_icon)
        self.resize(780, 460)
        self.setMinimumSize(640, 360)
        self.apply_theme("dark")

        self._build_ui()

        # Refresh remaining countdowns every second while the dialog is visible
        self._tick_timer = QTimer(self)
        self._tick_timer.setInterval(1000)
        self._tick_timer.timeout.connect(self._update_countdown_column)

    def apply_theme(self, theme_setting: str) -> None:
        self.setStyleSheet(get_dialog_stylesheet(theme_setting))

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 18)
        root.setSpacing(14)

        # Header
        header = QHBoxLayout()
        title_box = QVBoxLayout()
        title_box.setSpacing(3)

        title = QLabel("Очередь на удаление")
        title.setObjectName("DialogTitle")
        self._subtitle = QLabel("")
        self._subtitle.setObjectName("DialogSubtitle")

        title_box.addWidget(title)
        title_box.addWidget(self._subtitle)
        header.addLayout(title_box, stretch=1)

        btn_refresh = QPushButton("Обновить")
        btn_refresh.clicked.connect(self.refresh_list)
        header.addWidget(btn_refresh)
        root.addLayout(header)

        # Table
        self._table = QTableWidget(0, 4, self)
        self._table.setHorizontalHeaderLabels(["Скриншот", "Таймер", "Осталось", "Действия"])
        self._table.setAlternatingRowColors(True)
        self._table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self._table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._table.verticalHeader().setVisible(False)
        self._table.setShowGrid(False)
        self._table.setIconSize(QSize(32, 32))

        hh = self._table.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        hh.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        hh.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        hh.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)

        root.addWidget(self._table, stretch=1)

        # Empty-state label
        self._empty_label = QLabel(
            "В очереди нет скриншотов на удаление.\n"
            "Сделайте новый снимок экрана — виджет появится в правом нижнем углу."
        )
        self._empty_label.setObjectName("EmptyState")
        self._empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root.addWidget(self._empty_label)

        # Footer controls
        footer = QHBoxLayout()
        footer.setSpacing(10)

        btn_open_folder = QPushButton("📂 Открыть папку")
        btn_open_folder.clicked.connect(self._open_watch_folder)
        footer.addWidget(btn_open_folder)

        self._btn_cancel_all = QPushButton("Оставить все навсегда")
        self._btn_cancel_all.clicked.connect(self._cancel_all)
        footer.addWidget(self._btn_cancel_all)

        footer.addStretch(1)

        btn_close = QPushButton("Закрыть")
        btn_close.clicked.connect(self.hide)
        footer.addWidget(btn_close)

        root.addLayout(footer)

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        self.refresh_list()
        self._tick_timer.start()

    def hideEvent(self, event) -> None:  # noqa: N802
        self._tick_timer.stop()
        super().hideEvent(event)

    def refresh_list(self) -> None:
        self._items = self._db.list_all()
        watch_dir = self._watch_dir_getter()
        self._subtitle.setText(f"Папка: {watch_dir}  •  Файлов в очереди: {len(self._items)}")

        has_items = len(self._items) > 0
        self._table.setVisible(has_items)
        self._empty_label.setVisible(not has_items)
        self._btn_cancel_all.setEnabled(has_items)

        self._table.setRowCount(len(self._items))
        now = time.time()

        for row_idx, item in enumerate(self._items):
            self._table.setRowHeight(row_idx, 46)

            # Column 0: Filename + mini thumbnail icon
            name_cell = QTableWidgetItem(item.file_name)
            name_cell.setToolTip(item.file_path)
            thumb = self._load_mini_icon(Path(item.file_path))
            if thumb is not None:
                name_cell.setIcon(thumb)
            self._table.setItem(row_idx, 0, name_cell)

            # Column 1: TTL label
            ttl_cell = QTableWidgetItem(item.ttl_label)
            ttl_cell.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self._table.setItem(row_idx, 1, ttl_cell)

            # Column 2: Remaining time
            rem_cell = QTableWidgetItem(format_remaining_time(item.remaining_seconds(now)))
            rem_cell.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self._table.setItem(row_idx, 2, rem_cell)

            # Column 3: Row action buttons
            actions_widget = QWidget()
            actions_layout = QHBoxLayout(actions_widget)
            actions_layout.setContentsMargins(4, 2, 4, 2)
            actions_layout.setSpacing(6)

            btn_open = QPushButton("Открыть")
            btn_open.setObjectName("RowOpenBtn")
            btn_open.clicked.connect(lambda _=False, p=item.file_path: self._open_file(p))

            btn_keep = QPushButton("Отменить")
            btn_keep.setObjectName("RowKeepBtn")
            btn_keep.setToolTip("Убрать из очереди и оставить файл навсегда")
            btn_keep.clicked.connect(lambda _=False, item_id=item.id: self._cancel_item(item_id))

            btn_del = QPushButton("В корзину")
            btn_del.setObjectName("RowDeleteBtn")
            btn_del.setToolTip("Немедленно переместить файл в корзину")
            btn_del.clicked.connect(lambda _=False, p=item.file_path: self._delete_now(p))

            actions_layout.addWidget(btn_open)
            actions_layout.addWidget(btn_keep)
            actions_layout.addWidget(btn_del)
            self._table.setCellWidget(row_idx, 3, actions_widget)

    def _update_countdown_column(self) -> None:
        now = time.time()
        for row_idx, item in enumerate(self._items):
            cell = self._table.item(row_idx, 2)
            if cell is not None:
                cell.setText(format_remaining_time(item.remaining_seconds(now)))

    def _cancel_item(self, item_id: int) -> None:
        if self._db.remove_by_id(item_id):
            self.refresh_list()
            self.queue_changed.emit()

    def _delete_now(self, file_path: str) -> None:
        ok, err = self._cleanup.trash_now(file_path)
        if not ok and err:
            QMessageBox.warning(self, "Не удалось удалить файл", f"{file_path}\n\n{err}")
        self.refresh_list()
        self.queue_changed.emit()

    def _cancel_all(self) -> None:
        if not self._items:
            return
        reply = QMessageBox.question(
            self,
            "Отменить удаление всех файлов?",
            f"Убрать из очереди все {len(self._items)} скриншот(ов) и сохранить их навсегда?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self._db.clear_all()
            self.refresh_list()
            self.queue_changed.emit()

    def _open_file(self, file_path: str) -> None:
        path = Path(file_path)
        if path.exists():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))
        else:
            QMessageBox.information(self, "Файл не найден", f"Файл уже отсутствует:\n{file_path}")
            self._db.remove_by_path(path)
            self.refresh_list()
            self.queue_changed.emit()

    def _open_watch_folder(self) -> None:
        folder = Path(self._watch_dir_getter())
        folder.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))

    @staticmethod
    def _load_mini_icon(path: Path) -> QIcon | None:
        if not path.exists():
            return None
        pix = QPixmap(str(path))
        if pix.isNull():
            return None
        scaled = pix.scaled(32, 32, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        return QIcon(scaled)
