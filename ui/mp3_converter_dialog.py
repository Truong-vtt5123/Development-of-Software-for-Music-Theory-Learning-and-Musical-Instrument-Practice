from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import QDialog, QVBoxLayout, QLabel, QPushButton, QComboBox, QFileDialog, QCheckBox, QProgressBar, QMessageBox
from core.mp3_to_midi import convert_audio

class ConvertWorker(QThread):
    ready = Signal(str)
    failed = Signal(str)
    def __init__(self, path, mode, simple, parent=None):
        super().__init__(parent)
        self.args = path, mode, simple
    def run(self):
        try:
            self.ready.emit(convert_audio(*self.args))
        except Exception as exc:
            self.failed.emit(str(exc))

class MP3ConverterDialog(QDialog):
    midi_ready = Signal(str)
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle('AI chuyển âm thanh sang MIDI')
        self.resize(520, 240)
        self.worker = None
        self.path = ''
        layout = QVBoxLayout(self)
        self.file_label = QLabel('Chưa chọn file')
        layout.addWidget(self.file_label)
        self.pick = QPushButton('Chọn MP3 / WAV / FLAC')
        self.pick.clicked.connect(self.choose)
        layout.addWidget(self.pick)
        self.mode = QComboBox()
        for label, value in [('Piano độc tấu / phân tích trực tiếp','piano'),('Bài hát: tách nhạc đệm','backing'),('Bài hát: lấy giai điệu giọng hát','vocals')]:
            self.mode.addItem(label,value)
        layout.addWidget(self.mode)
        self.simple = QCheckBox('Đơn giản hóa: ưu tiên nốt cao (gần đúng)')
        layout.addWidget(self.simple)
        self.progress = QProgressBar()
        self.progress.hide()
        layout.addWidget(self.progress)
        self.go = QPushButton('Chuyển đổi và đưa vào Piano')
        self.go.clicked.connect(self.start_conversion)
        layout.addWidget(self.go)
    def choose(self):
        path,_ = QFileDialog.getOpenFileName(self,'Chọn âm thanh','','Audio (*.mp3 *.wav *.flac *.ogg)')
        if path:
            self.path = path
            self.file_label.setText(path)
    def start_conversion(self):
        if not self.path:
            QMessageBox.warning(self,'Thiếu file','Hãy chọn file âm thanh.')
            return
        for w in (self.pick,self.mode,self.simple,self.go): w.setEnabled(False)
        self.progress.setRange(0,0)
        self.progress.show()
        self.worker = ConvertWorker(self.path,self.mode.currentData(),self.simple.isChecked(),self)
        self.worker.ready.connect(self.success)
        self.worker.failed.connect(self.failure)
        self.worker.finished.connect(self.finished_conversion)
        self.worker.start()
    def success(self,path):
        self.midi_ready.emit(path)
        self.file_label.setText('Đã lưu: '+path)
    def failure(self,message):
        QMessageBox.warning(self,'Chuyển đổi thất bại',message)
    def finished_conversion(self):
        self.progress.hide()
        for w in (self.pick,self.mode,self.simple,self.go): w.setEnabled(True)
    def reject(self):
        if self.worker and self.worker.isRunning():
            return
        super().reject()
    def closeEvent(self,event):
        if self.worker and self.worker.isRunning(): event.ignore()
        else: super().closeEvent(event)
