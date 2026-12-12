"""Dialog window displaying scheduled screenshots with search, quick extend, and live preview."""

from __future__ import annotations

import time
from pathlib import Path

from PyQt6.QtCore import QPoint, QRectF, QSize, Qt, QTimer, QUrl, pyqtSignal
from PyQt6.QtGui import (
    QColor,
    QDesktopServices,
    QFont,
    QFontMetrics,
    QIcon,
    QImageReader,
    QPainter,
    QPainterPath,
    QPixmap,
)
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.database import ScheduledItem, ScreenshotDatabase
from app.i18n import format_remaining_time_i18n, resolve_language, tr
from app.scheduler import CleanupEngine
from app.ui.icons import create_ui_icon
from app.ui.styles import get_dialog_stylesheet, get_theme_tokens, resolve_theme


def format_remaining_time(seconds: float, lang: str = "ru") -> str:
    """Format remaining seconds into a concise localized countdown string."""
    return format_remaining_time_i18n(seconds, lang)


def _format_file_size(num_bytes: int, lang: str) -> str:
    code = resolve_language(lang)
    if num_bytes < 1024:
        return f"{num_bytes} B" if code == "en" else f"{num_bytes} Б"
    kb = num_bytes / 1024.0
    if kb < 1024.0:
        return f"{kb:.0f} KB" if code == "en" else f"{kb:.0f} КБ"
    mb = kb / 1024.0
    return f"{mb:.1f} MB" if code == "en" else f"{mb:.1f} МБ"


class _QueuePreviewCanvas(QLabel):
    """Darkroom-framed preview canvas for the selected screenshot in QueueDialog."""

    clicked = pyqtSignal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._pixmap: QPixmap | None = None
        self._is_light = False
        self._empty_text = tr("queue_preview_empty", "ru")
        self.setFixedSize(240, 176)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def set_theme(self, resolved_theme: str) -> None:
        self._is_light = resolved_theme == "light"
        self.update()

    def set_empty_text(self, text: str) -> None:
        self._empty_text = text
        self.update()

    def set_image(self, path: Path | None) -> tuple[int, int] | None:
        if path is None or not path.exists():
            self._pixmap = None
            self.update()
            return None
        reader = QImageReader(str(path))
        reader.setAutoTransform(True)
        image = reader.read()
        if image.isNull():
            self._pixmap = None
            self.update()
            return None
        self._pixmap = QPixmap.fromImage(image)
        self.update()
        return self._pixmap.width(), self._pixmap.height()

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton and self._pixmap is not None:
            self.clicked.emit()
        super().mousePressEvent(event)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        rect = QRectF(self.rect())
        clip = QPainterPath()
        clip.addRoundedRect(rect, 8, 8)
        painter.setClipPath(clip)

        mat = QColor("#F4F4F5") if self._is_light else QColor("#0F0F10")
        painter.fillRect(rect, mat)

        if self._pixmap is not None and not self._pixmap.isNull():
            dpr = self.devicePixelRatioF()
            scaled = self._pixmap.scaled(
                int(self.width() * dpr),
                int(self.height() * dpr),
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
            painter.drawText(
                rect.adjusted(12, 12, -12, -12),
                Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap,
                self._empty_text,
            )

        painter.setClipping(False)
        hairline = QColor(23, 23, 23, 22) if self._is_light else QColor(237, 237, 237, 20)
        painter.setPen(hairline)
        painter.drawRoundedRect(rect.adjusted(0.5, 0.5, -0.5, -0.5), 8, 8)
        painter.end()


class QueueDialog(QDialog):
    """Shows scheduled screenshots with search, +1h/+24h extend, and live preview panel."""

    queue_changed = pyqtSignal()
    pin_requested = pyqtSignal(str)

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
        self._all_items: list[ScheduledItem] = []
        self._visible_items: list[ScheduledItem] = []
        self._selected_item_id: int | None = None
        self._theme_setting = "dark"
        self._language = "system"

        self.setWindowIcon(app_icon)
        self.resize(1040, 540)
        self.setMinimumSize(860, 440)

        self._build_ui()
        self.apply_theme("dark")
        self.apply_language("system")

        # Refresh remaining countdowns every second while the dialog is visible
        self._tick_timer = QTimer(self)
        self._tick_timer.setInterval(1000)
        self._tick_timer.timeout.connect(self._update_countdown_column)

    def apply_theme(self, theme_setting: str) -> None:
        self._theme_setting = theme_setting
        resolved = resolve_theme(theme_setting)
        self.setStyleSheet(get_dialog_stylesheet(theme_setting))
        self._preview_canvas.set_theme(resolved)

        tokens = get_theme_tokens(theme_setting)
        muted = tokens["text_muted"]
        self._btn_refresh.setIcon(create_ui_icon("refresh", muted, 16))
        self._btn_open_folder.setIcon(create_ui_icon("folder", muted, 16))
        self._btn_preview_pin.setIcon(create_ui_icon("pin", muted, 16))
        self._search_action.setIcon(create_ui_icon("search", muted, 14))

    def apply_language(self, language: str) -> None:
        self._language = language
        self.setWindowTitle(tr("queue_window_title", language))
        self._title_label.setText(tr("queue_title", language))
        self._search_edit.setPlaceholderText(tr("queue_search_placeholder", language))
        self._btn_refresh.setText(tr("refresh", language))
        self._btn_open_folder.setText(tr("queue_open_folder", language))
        self._btn_cancel_all.setText(tr("queue_cancel_all", language))
        self._btn_close.setText(tr("close", language))
        self._btn_preview_open.setText(tr("open", language))
        self._btn_preview_pin.setText(tr("queue_preview_pin", language))
        self._btn_preview_pin.setToolTip(tr("queue_preview_pin_tip", language))
        self._preview_canvas.set_empty_text(tr("queue_preview_empty", language))

        self._table.setHorizontalHeaderLabels(
            [
                tr("queue_col_file", language),
                tr("queue_col_left", language),
                tr("queue_col_actions", language),
            ]
        )
        rem_header = self._table.horizontalHeaderItem(1)
        if rem_header is not None:
            rem_header.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        if self.isVisible():
            self.refresh_list()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(16)

        # Header with Search + Refresh
        header = QHBoxLayout()
        header.setSpacing(12)
        title_box = QVBoxLayout()
        title_box.setSpacing(4)

        self._title_label = QLabel("")
        self._title_label.setObjectName("DialogTitle")
        self._subtitle = QLabel("")
        self._subtitle.setObjectName("DialogSubtitle")

        title_box.addWidget(self._title_label)
        title_box.addWidget(self._subtitle)
        header.addLayout(title_box, stretch=1)

        self._search_edit = QLineEdit(self)
        self._search_edit.setObjectName("QueueSearch")
        self._search_edit.setFixedWidth(224)
        self._search_edit.setClearButtonEnabled(True)
        self._search_action = self._search_edit.addAction(
            create_ui_icon("search", "#85858B", 14),
            QLineEdit.ActionPosition.LeadingPosition,
        )
        self._search_edit.textChanged.connect(self._apply_filter_and_render)
        header.addWidget(self._search_edit, alignment=Qt.AlignmentFlag.AlignVCenter)

        self._btn_refresh = QPushButton("")
        self._btn_refresh.setIconSize(QSize(16, 16))
        self._btn_refresh.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_refresh.clicked.connect(self.refresh_list)
        header.addWidget(self._btn_refresh, alignment=Qt.AlignmentFlag.AlignVCenter)
        root.addLayout(header)

        # Body split: Table (left) + Preview panel (right)
        body = QHBoxLayout()
        body.setSpacing(16)

        left_col = QVBoxLayout()
        left_col.setSpacing(0)

        self._table = QTableWidget(0, 3, self)
        self._table.setAlternatingRowColors(True)
        self._table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self._table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._table.verticalHeader().setVisible(False)
        self._table.setShowGrid(False)
        self._table.setIconSize(QSize(32, 32))
        self._table.itemSelectionChanged.connect(self._on_selection_changed)

        hh = self._table.horizontalHeader()
        hh.setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        hh.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        hh.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        hh.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        self._table.setColumnWidth(2, 304)

        left_col.addWidget(self._table, stretch=1)

        self._empty_label = QLabel("")
        self._empty_label.setObjectName("EmptyState")
        self._empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        left_col.addWidget(self._empty_label)

        body.addLayout(left_col, stretch=1)

        # Right: Darkroom Preview Panel (272px fixed width)
        self._preview_panel = QFrame(self)
        self._preview_panel.setObjectName("PreviewPanel")
        self._preview_panel.setFixedWidth(272)
        pv_layout = QVBoxLayout(self._preview_panel)
        pv_layout.setContentsMargins(16, 16, 16, 16)
        pv_layout.setSpacing(12)

        self._preview_canvas = _QueuePreviewCanvas(self._preview_panel)
        self._preview_canvas.clicked.connect(self._open_selected_file)
        pv_layout.addWidget(self._preview_canvas, alignment=Qt.AlignmentFlag.AlignCenter)

        meta_col = QVBoxLayout()
        meta_col.setSpacing(4)
        self._preview_title = QLabel("")
        self._preview_title.setObjectName("PreviewTitle")
        self._preview_meta = QLabel("")
        self._preview_meta.setObjectName("PreviewMeta")
        self._preview_ttl = QLabel("")
        self._preview_ttl.setObjectName("PreviewMeta")
        meta_col.addWidget(self._preview_title)
        meta_col.addWidget(self._preview_meta)
        meta_col.addWidget(self._preview_ttl)
        pv_layout.addLayout(meta_col)

        pv_layout.addStretch(1)

        pv_actions = QHBoxLayout()
        pv_actions.setSpacing(8)
        self._btn_preview_open = QPushButton("")
        self._btn_preview_open.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_preview_open.clicked.connect(self._open_selected_file)

        self._btn_preview_pin = QPushButton("")
        self._btn_preview_pin.setIconSize(QSize(16, 16))
        self._btn_preview_pin.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_preview_pin.clicked.connect(self._pin_selected_file)

        pv_actions.addWidget(self._btn_preview_open, stretch=1)
        pv_actions.addWidget(self._btn_preview_pin, stretch=1)
        pv_layout.addLayout(pv_actions)

        body.addWidget(self._preview_panel)
        root.addLayout(body, stretch=1)

        # Footer controls
        footer = QHBoxLayout()
        footer.setSpacing(8)

        self._btn_open_folder = QPushButton("")
        self._btn_open_folder.setIconSize(QSize(16, 16))
        self._btn_open_folder.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_open_folder.clicked.connect(self._open_watch_folder)
        footer.addWidget(self._btn_open_folder)

        self._btn_cancel_all = QPushButton("")
        self._btn_cancel_all.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_cancel_all.clicked.connect(self._cancel_all)
        footer.addWidget(self._btn_cancel_all)

        footer.addStretch(1)

        self._btn_close = QPushButton("")
        self._btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_close.clicked.connect(self.hide)
        footer.addWidget(self._btn_close)

        root.addLayout(footer)

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        self.setFocus()
        self.refresh_list()
        self._tick_timer.start()

    def hideEvent(self, event) -> None:  # noqa: N802
        self._tick_timer.stop()
        super().hideEvent(event)

    def refresh_list(self) -> None:
        self._all_items = self._db.list_all()
        self._apply_filter_and_render()

    def _apply_filter_and_render(self) -> None:
        lang = self._language
        query = self._search_edit.text().strip().lower()
        if query:
            self._visible_items = [
                it for it in self._all_items if query in it.file_name.lower() or query in it.ttl_label.lower()
            ]
        else:
            self._visible_items = list(self._all_items)

        watch_dir = self._watch_dir_getter()
        if query:
            self._subtitle.setText(
                tr(
                    "queue_subtitle_filtered",
                    lang,
                    watch_dir=watch_dir,
                    shown=len(self._visible_items),
                    count=len(self._all_items),
                )
            )
        else:
            self._subtitle.setText(tr("queue_subtitle", lang, watch_dir=watch_dir, count=len(self._all_items)))

        has_visible = len(self._visible_items) > 0
        self._table.setVisible(has_visible)
        self._empty_label.setVisible(not has_visible)
        self._empty_label.setText(tr("queue_empty_search" if query and self._all_items else "queue_empty", lang))
        self._btn_cancel_all.setEnabled(len(self._all_items) > 0)

        self._table.blockSignals(True)
        self._table.setRowCount(0)
        self._table.setRowCount(len(self._visible_items))
        now = time.time()

        mono_font = QFont("Cascadia Mono")
        mono_font.setStyleHint(QFont.StyleHint.Monospace)
        mono_font.setPixelSize(12)

        ext_1h_text = tr("queue_extend_1h", lang)
        ext_24h_text = tr("queue_extend_24h", lang)
        ext_1h_tip = tr("queue_extend_1h_tip", lang)
        ext_24h_tip = tr("queue_extend_24h_tip", lang)
        keep_text = tr("keep", lang)
        keep_tip = tr("queue_keep_tip", lang)
        del_text = tr("delete", lang)
        del_tip = tr("queue_delete_tip", lang)

        selected_row = -1
        for row_idx, item in enumerate(self._visible_items):
            self._table.setRowHeight(row_idx, 48)
            if item.id == self._selected_item_id:
                selected_row = row_idx

            # Column 0: Filename + rounded mini thumbnail
            name_cell = QTableWidgetItem(item.file_name)
            name_cell.setToolTip(item.file_path)
            thumb = self._load_mini_icon(Path(item.file_path))
            if thumb is not None:
                name_cell.setIcon(thumb)
            self._table.setItem(row_idx, 0, name_cell)

            # Column 1: Remaining time (right-aligned monospace tabular figures)
            rem_cell = QTableWidgetItem(format_remaining_time(item.remaining_seconds(now), lang))
            rem_cell.setFont(mono_font)
            rem_cell.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self._table.setItem(row_idx, 1, rem_cell)

            # Column 2: Quick extend (+1h, +24h) + Keep + Delete
            actions_widget = QWidget()
            actions_layout = QHBoxLayout(actions_widget)
            actions_layout.setContentsMargins(8, 4, 8, 4)
            actions_layout.setSpacing(6)

            btn_ext1 = QPushButton(ext_1h_text)
            btn_ext1.setObjectName("RowExtendBtn")
            btn_ext1.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_ext1.setToolTip(ext_1h_tip)
            btn_ext1.clicked.connect(lambda _=False, item_id=item.id: self._extend_item(item_id, 3600))

            btn_ext24 = QPushButton(ext_24h_text)
            btn_ext24.setObjectName("RowExtendBtn")
            btn_ext24.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_ext24.setToolTip(ext_24h_tip)
            btn_ext24.clicked.connect(lambda _=False, item_id=item.id: self._extend_item(item_id, 86400))

            btn_keep = QPushButton(keep_text)
            btn_keep.setObjectName("RowKeepBtn")
            btn_keep.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_keep.setToolTip(keep_tip)
            btn_keep.clicked.connect(lambda _=False, item_id=item.id: self._cancel_item(item_id))

            btn_del = QPushButton(del_text)
            btn_del.setObjectName("RowDeleteBtn")
            btn_del.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_del.setToolTip(del_tip)
            btn_del.clicked.connect(lambda _=False, p=item.file_path: self._delete_now(p))

            actions_layout.addWidget(btn_ext1)
            actions_layout.addWidget(btn_ext24)
            actions_layout.addWidget(btn_keep)
            actions_layout.addWidget(btn_del)
            self._table.setCellWidget(row_idx, 2, actions_widget)

        if has_visible:
            target_row = selected_row if selected_row >= 0 else 0
            self._table.selectRow(target_row)
            self._selected_item_id = self._visible_items[target_row].id
        else:
            self._selected_item_id = None
        self._table.blockSignals(False)

        self._update_preview_panel()

    def _selected_item(self) -> ScheduledItem | None:
        row = self._table.currentRow()
        if 0 <= row < len(self._visible_items):
            return self._visible_items[row]
        if self._selected_item_id is not None:
            for item in self._visible_items:
                if item.id == self._selected_item_id:
                    return item
        return None

    def _on_selection_changed(self) -> None:
        item = self._selected_item()
        self._selected_item_id = item.id if item is not None else None
        self._update_preview_panel()

    def _update_preview_panel(self) -> None:
        item = self._selected_item()
        if item is None:
            self._preview_canvas.set_image(None)
            self._preview_title.setText("")
            self._preview_meta.setText("")
            self._preview_ttl.setText("")
            self._btn_preview_open.setEnabled(False)
            self._btn_preview_pin.setEnabled(False)
            return

        path = Path(item.file_path)
        dims = self._preview_canvas.set_image(path)
        metrics = QFontMetrics(self._preview_title.font())
        self._preview_title.setText(metrics.elidedText(item.file_name, Qt.TextElideMode.ElideMiddle, 236))
        self._preview_title.setToolTip(item.file_path)

        size_str = _format_file_size(path.stat().st_size, self._language) if path.exists() else "—"
        dims_str = f"{dims[0]}×{dims[1]}" if dims is not None else "—"
        self._preview_meta.setText(tr("queue_preview_meta", self._language, dims=dims_str, size=size_str))
        self._preview_ttl.setText(f"{tr('queue_col_ttl', self._language)}: {item.ttl_label}")

        exists = path.exists()
        self._btn_preview_open.setEnabled(exists)
        self._btn_preview_pin.setEnabled(exists)

    def _update_countdown_column(self) -> None:
        now = time.time()
        for row_idx, item in enumerate(self._visible_items):
            cell = self._table.item(row_idx, 1)
            if cell is not None:
                cell.setText(format_remaining_time(item.remaining_seconds(now), self._language))

    def _extend_item(self, item_id: int, delta_seconds: int) -> None:
        suffix = tr("queue_extend_1h" if delta_seconds == 3600 else "queue_extend_24h", self._language)
        existing = next((i for i in self._all_items if i.id == item_id), None)
        new_label = f"{existing.ttl_label} {suffix}" if existing is not None and suffix not in existing.ttl_label else None
        if self._db.extend_item(item_id, delta_seconds=delta_seconds, ttl_label=new_label) is not None:
            self._selected_item_id = item_id
            self.refresh_list()
            self.queue_changed.emit()

    def _cancel_item(self, item_id: int) -> None:
        if self._db.remove_by_id(item_id):
            self.refresh_list()
            self.queue_changed.emit()

    def _delete_now(self, file_path: str) -> None:
        ok, err = self._cleanup.trash_now(file_path)
        if not ok and err:
            QMessageBox.warning(
                self,
                tr("queue_delete_err_title", self._language),
                f"{file_path}\n\n{err}",
            )
        self.refresh_list()
        self.queue_changed.emit()

    def _cancel_all(self) -> None:
        if not self._all_items:
            return
        reply = QMessageBox.question(
            self,
            tr("queue_cancel_all_title", self._language),
            tr("queue_cancel_all_msg", self._language, count=len(self._all_items)),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self._db.clear_all()
            self.refresh_list()
            self.queue_changed.emit()

    def _open_selected_file(self) -> None:
        item = self._selected_item()
        if item is not None:
            self._open_file(item.file_path)

    def _pin_selected_file(self) -> None:
        item = self._selected_item()
        if item is not None and Path(item.file_path).exists():
            self.pin_requested.emit(item.file_path)

    def _open_file(self, file_path: str) -> None:
        path = Path(file_path)
        if path.exists():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))
        else:
            QMessageBox.information(
                self,
                tr("queue_missing_title", self._language),
                tr("queue_missing_msg", self._language, path=file_path),
            )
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
        target = QPixmap(32, 32)
        target.fill(Qt.GlobalColor.transparent)
        painter = QPainter(target)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        clip = QPainterPath()
        clip.addRoundedRect(QRectF(0, 0, 32, 32), 4, 4)
        painter.setClipPath(clip)

        scaled = pix.scaled(
            32,
            32,
            Qt.AspectRatioMode.KeepAspectRatioByExpanding,
            Qt.TransformationMode.SmoothTransformation,
        )
        x = (32 - scaled.width()) // 2
        y = (32 - scaled.height()) // 2
        painter.drawPixmap(x, y, scaled)
        painter.end()
        return QIcon(target)
