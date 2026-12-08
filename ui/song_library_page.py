from ui.language import tr
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFileDialog, QHBoxLayout, QInputDialog, QLabel, QListWidget, QListWidgetItem,
    QMessageBox, QPushButton, QVBoxLayout, QWidget,
)


class SongLibraryPage(QWidget):
    def __init__(self, library, open_song, changed):
        super().__init__()
        self.library = library
        self.open_song = open_song
        self.changed = changed
        root = QVBoxLayout(self)
        root.setContentsMargins(22, 22, 22, 22)
        root.addWidget(QLabel(tr('Thư viện bài hát MIDI'), styleSheet='font-size: 23px; font-weight: bold;'))
        root.addWidget(QLabel('Bài nhập được lưu trong thư viện. Bài mẫu có sẵn trong Piano, Guitar và Bass.'))
        self.entries = QListWidget()
        root.addWidget(self.entries, 1)
        actions = QHBoxLayout()
        self.selection_buttons = []
        for title, callback in (
            (tr('Nhập MIDI…'), self.import_song), (tr('Đổi tên…'), self.rename_song),
            (tr('Xóa khỏi thư viện…'), self.remove_song),
            (tr('Mở bằng Piano'), lambda: self.open_selected(4)),
            ('Guitar', lambda: self.open_selected(5)),
            ('Bass', lambda: self.open_selected(10)),
        ):
            button = QPushButton(title)
            button.clicked.connect(callback)
            actions.addWidget(button)
            if callback != self.import_song:
                self.selection_buttons.append(button)
        self.entries.currentItemChanged.connect(self.update_actions)
        self.entries.itemDoubleClicked.connect(lambda _: self.open_selected(4))
        root.addLayout(actions)
        self.setStyleSheet('''
            QLabel { color: #e2e8f0; }
            QPushButton, QListWidget { color: #f8fafc; background: #263548;
                border: 1px solid #475569; padding: 7px; border-radius: 4px; }
            QPushButton:disabled { color: #94a3b8; }
            QListWidget::item { padding: 6px; }
            QListWidget::item:selected { background: #2563eb; }
        ''')
        self.update_actions()

    def selected_id(self):
        item = self.entries.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def update_actions(self):
        for button in self.selection_buttons:
            button.setEnabled(self.selected_id() is not None)

    def refresh(self, songs, selected=None):
        if selected is None:
            selected = self.selected_id()
        self.entries.clear()
        for song_id, song in songs.items():
            item = QListWidgetItem(f'{song.title} · {len(song.events)} nốt · {song.duration:.1f} giây')
            item.setData(Qt.ItemDataRole.UserRole, song_id)
            item.setData(Qt.ItemDataRole.UserRole + 1, song.title)
            self.entries.addItem(item)
            if song_id == selected:
                self.entries.setCurrentItem(item)
        self.update_actions()

    def import_song(self):
        path, _ = QFileDialog.getOpenFileName(self, tr('Nhập bài hát'), '', 'MIDI (*.mid *.midi)')
        if path:
            try:
                self.changed(self.library.add(path))
            except Exception as exc:
                QMessageBox.warning(self, 'Không nhập được bài hát', str(exc))

    def rename_song(self):
        item = self.entries.currentItem()
        if item is None:
            return
        song_id = self.selected_id()
        title, accepted = QInputDialog.getText(
            self, 'Đổi tên bài hát', 'Tên mới', text=item.data(Qt.ItemDataRole.UserRole + 1),
        )
        if accepted:
            try:
                self.library.rename(song_id, title)
                self.changed(song_id)
            except Exception as exc:
                QMessageBox.warning(self, 'Không đổi được tên', str(exc))

    def remove_song(self):
        song_id = self.selected_id()
        if song_id is None:
            return
        if QMessageBox.question(
            self, 'Xóa bài hát', 'Xóa bản sao trong thư viện?',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        ) == QMessageBox.StandardButton.Yes:
            try:
                self.library.remove(song_id)
                self.changed()
            except Exception as exc:
                QMessageBox.warning(self, 'Không xóa được bài hát', str(exc))

    def open_selected(self, page):
        song_id = self.selected_id()
        if song_id is not None:
            self.open_song(page, song_id)
