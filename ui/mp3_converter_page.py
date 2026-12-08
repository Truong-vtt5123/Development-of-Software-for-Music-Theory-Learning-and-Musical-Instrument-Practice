from pathlib import Path
import shutil
from ui.language import tr
from PySide6.QtCore import Signal
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QListWidget, QListWidgetItem, QFileDialog, QMessageBox)
from PySide6.QtCore import Qt
from ui.mp3_converter_dialog import MP3ConverterDialog

class MP3ConverterPage(QWidget):
    open_piano = Signal(str)
    open_guitar = Signal(str)
    def __init__(self, parent=None):
        super().__init__(parent)
        self.dialog = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        title = QLabel('AI MUSIC CONVERTER · MP3 → MIDI')
        title.setStyleSheet('font-size: 23px; font-weight: bold; color: #38bdf8;')
        layout.addWidget(title)
        layout.addWidget(QLabel('Chuyển đổi âm thanh thành MIDI, lưu và mở trong Virtual Piano.'))
        self.convert = QPushButton('Chọn âm thanh và chuyển đổi')
        self.convert.clicked.connect(self.start)
        layout.addWidget(self.convert)
        layout.addWidget(QLabel('Bản nhạc đã chuyển đổi'))
        self.library = QListWidget()
        layout.addWidget(self.library, 1)
        row = QHBoxLayout()
        for label, action in [(tr('Làm mới'), self.refresh), (tr('Mở trong Piano'), self.open_selected), (tr('Mở trong Guitar'), self.open_guitar_selected), (tr('Lưu MIDI...'), self.save_selected)]:
            button = QPushButton(label)
            button.clicked.connect(action)
            row.addWidget(button)
        layout.addLayout(row)
        self.refresh()
    def busy(self):
        return bool(self.dialog and self.dialog.worker and self.dialog.worker.isRunning())
    def start(self):
        self.dialog = MP3ConverterDialog(self)
        self.dialog.go.setText('Chuyển đổi sang MIDI')
        self.dialog.midi_ready.connect(self.converted)
        self.dialog.exec()
        self.dialog.deleteLater()
        self.dialog = None
    def converted(self, path):
        self.refresh(path)
    def refresh(self, selected=None):
        self.library.clear()
        folder = Path(__file__).resolve().parents[1] / 'assets' / 'converted_midi'
        for path in sorted(folder.glob('*.mid')):
            item = QListWidgetItem(path.name)
            item.setData(Qt.ItemDataRole.UserRole, str(path))
            self.library.addItem(item)
            if str(path) == selected:
                self.library.setCurrentItem(item)
        if self.library.count() and self.library.currentRow() < 0:
            self.library.setCurrentRow(0)
    def selected(self):
        item = self.library.currentItem()
        if item is None:
            QMessageBox.information(self, 'MIDI', 'Hãy chọn một bản MIDI đã chuyển đổi.')
            return None
        return item.data(Qt.ItemDataRole.UserRole)
    def open_selected(self):
        path = self.selected()
        if path:
            self.open_piano.emit(path)
    def open_guitar_selected(self):
        path = self.selected()
        if path:
            self.open_guitar.emit(path)
    def save_selected(self):
        path = self.selected()
        if not path:
            return
        target, _ = QFileDialog.getSaveFileName(self, 'Lưu MIDI', Path(path).name, 'MIDI (*.mid)')
        if target:
            if not target.lower().endswith('.mid'):
                target += '.mid'
            try:
                if Path(target).resolve() != Path(path).resolve():
                    shutil.copyfile(path, target)
            except OSError as exc:
                QMessageBox.warning(self, 'Không lưu được MIDI', str(exc))
