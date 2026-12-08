from io import BytesIO
from pathlib import Path

import pygame
import pygame.midi
from PySide6.QtCore import QIODevice, QSaveFile, Qt, QTimer, Signal
from PySide6.QtMultimedia import QMediaDevices
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFileDialog, QGroupBox, QHBoxLayout, QLabel,
    QMessageBox, QPushButton, QVBoxLayout, QWidget,
)

from audio.wave_capture import WaveCapture
from core.performance_midi import PerformanceMidi, decode_input


def save_midi(recording, path):
    buffer = BytesIO()
    recording.build().save(file=buffer)
    data = buffer.getvalue()
    output = QSaveFile(path)
    if not output.open(QIODevice.OpenModeFlag.WriteOnly):
        raise OSError(output.errorString())
    if output.write(data) != len(data):
        output.cancelWriting()
        raise OSError(output.errorString())
    if not output.commit():
        raise OSError(output.errorString())


class PerformancePage(QWidget):
    midi_message = Signal(object)
    disconnected = Signal()
    recording_changed = Signal()

    def __init__(self):
        super().__init__()
        self.port = None
        self.recording = None
        self.recording_active = False
        self.capture = WaveCapture(self)
        self.capture.finished.connect(self.audio_finished)
        self.devices = QMediaDevices(self)
        self.devices.audioInputsChanged.connect(self.refresh_audio)
        self.timer = QTimer(self, interval=8)
        self.timer.timeout.connect(self.poll)

        root = QVBoxLayout(self)
        root.setContentsMargins(22, 22, 22, 22)
        root.setSpacing(16)
        root.addWidget(QLabel('Thiết bị và ghi âm', styleSheet='font-size: 23px; font-weight: bold;'))
        midi_box = QGroupBox('USB MIDI và bản thu MIDI')
        midi_layout = QVBoxLayout(midi_box)
        self.midi_devices = QComboBox()
        self.connect_button = QPushButton('Kết nối')
        self.connect_button.clicked.connect(self.toggle_port)
        self.refresh_button = QPushButton('Làm mới thiết bị')
        self.refresh_button.clicked.connect(self.refresh_midi)
        self.add_row(midi_layout, self.midi_devices, self.refresh_button, self.connect_button)
        self.monitor = QCheckBox('Nghe tiếng đàn ảo khi đánh MIDI')
        self.monitor.setChecked(True)
        midi_layout.addWidget(self.monitor)
        self.midi_status = self.label('Chọn thiết bị rồi nhấn Kết nối.')
        midi_layout.addWidget(self.midi_status)
        self.last_note = self.label('')
        midi_layout.addWidget(self.last_note)
        self.midi_start = QPushButton('Bắt đầu ghi MIDI')
        self.midi_stop = QPushButton('Dừng ghi MIDI')
        self.midi_save = QPushButton('Lưu .mid…')
        self.midi_start.clicked.connect(self.start_midi)
        self.midi_stop.clicked.connect(self.stop_midi)
        self.midi_save.clicked.connect(self.save_recording)
        self.add_row(midi_layout, self.midi_start, self.midi_stop, self.midi_save)
        self.record_status = self.label('Có thể chuyển sang Piano hoặc Guitar để thu nốt đàn ảo.')
        midi_layout.addWidget(self.record_status)
        root.addWidget(midi_box)

        audio_box = QGroupBox('Micrô hoặc đầu vào âm thanh')
        audio_layout = QVBoxLayout(audio_box)
        self.audio_devices = QComboBox()
        self.audio_start = QPushButton('Chọn tệp và bắt đầu ghi WAV…')
        self.audio_stop = QPushButton('Dừng và lưu WAV')
        self.audio_start.clicked.connect(self.start_audio)
        self.audio_stop.clicked.connect(lambda: self.capture.stop())
        self.add_row(audio_layout, self.audio_devices, self.audio_start, self.audio_stop)
        self.audio_status = self.label('Chọn đầu vào Windows. Âm thanh được ghi vào tệp trên máy.')
        audio_layout.addWidget(self.audio_status)
        root.addWidget(audio_box)
        root.addStretch()
        self.setStyleSheet('''
            QLabel, QCheckBox, QGroupBox { color: #e2e8f0; }
            QPushButton, QComboBox { color: #f8fafc; background: #263548;
                border: 1px solid #475569; padding: 7px; border-radius: 4px; }
            QPushButton:disabled, QComboBox:disabled { color: #94a3b8; }
        ''')
        self.update_controls()
        self.refresh_midi()
        self.refresh_audio()

    @staticmethod
    def add_row(layout, *widgets):
        row = QHBoxLayout()
        for widget in widgets:
            row.addWidget(widget, 1 if isinstance(widget, QComboBox) else 0)
        layout.addLayout(row)

    @staticmethod
    def label(text):
        label = QLabel(text)
        label.setTextFormat(Qt.TextFormat.PlainText)
        label.setWordWrap(True)
        return label

    def refresh_midi(self):
        if self.port is not None:
            return
        self.midi_devices.clear()
        try:
            if pygame.midi.get_init():
                pygame.midi.quit()
            pygame.midi.init()
            for index in range(pygame.midi.get_count()):
                info = pygame.midi.get_device_info(index)
                if info and info[2]:
                    name = info[1].decode('utf-8', errors='replace')
                    self.midi_devices.addItem(f'{name} [{index}]', index)
            self.midi_status.setText(
                'Chọn cổng MIDI vào rồi nhấn Kết nối.' if self.midi_devices.count()
                else 'Chưa thấy cổng MIDI vào. Kiểm tra cáp/driver rồi nhấn Làm mới thiết bị.'
            )
        except (pygame.midi.MidiException, pygame.error, RuntimeError) as exc:
            self.midi_status.setText(f'Không đọc được thiết bị MIDI. {exc}')
        self.update_controls()

    def toggle_port(self):
        if self.port is not None:
            self.disconnect_port()
            return
        index = self.midi_devices.currentData()
        if index is None:
            return
        try:
            self.port = pygame.midi.Input(index)
        except (pygame.midi.MidiException, pygame.error, RuntimeError) as exc:
            self.midi_status.setText(f'Không mở được cổng MIDI. {exc}')
            return
        self.timer.start()
        self.midi_status.setText(f'Đã kết nối {self.midi_devices.currentText()}')
        self.update_controls()

    def disconnect_port(self, message='Đã ngắt kết nối MIDI.'):
        self.timer.stop()
        port, self.port = self.port, None
        if port is not None:
            try:
                port.close()
            except (pygame.midi.MidiException, pygame.error, RuntimeError):
                pass
            if self.recording_active:
                self.recording.release_input()
            self.disconnected.emit()
        self.midi_status.setText(message)
        self.last_note.clear()
        self.update_controls()

    def poll(self):
        try:
            if not self.port.poll():
                return
            packets = self.port.read(256)
        except (pygame.midi.MidiException, pygame.error, RuntimeError) as exc:
            self.disconnect_port(f'Mất kết nối MIDI. {exc}')
            return
        polled_at = pygame.midi.time()
        for data, received_at in packets:
            message = decode_input(data)
            if message is not None:
                if self.recording_active:
                    self.recording.add(message, offset=-max(0, polled_at - received_at) / 1000)
                self.midi_message.emit(message)
                if message.type == 'note_on':
                    self.last_note.setText(
                        f'Nốt MIDI {message.note} · kênh {message.channel + 1} · lực nhấn {message.velocity}'
                    )

    def start_midi(self):
        if self.recording is not None and not self.confirm_discard():
            return
        self.recording = PerformanceMidi()
        self.recording_active = True
        self.record_status.setText('● Đang ghi MIDI. Nhấn Dừng ghi MIDI để kết thúc.')
        self.update_controls()

    def stop_midi(self):
        self.recording.release_input()
        self.recording_active = False
        if self.recording.events:
            self.record_status.setText('Đã dừng. Nhấn Lưu .mid để chọn nơi lưu.')
        else:
            self.recording = None
            self.record_status.setText('Chưa nhận được sự kiện MIDI trong lần ghi này.')
        self.update_controls()

    def virtual_note(self, note):
        if self.recording_active:
            self.recording.virtual_note(note)

    def save_recording(self):
        path, _ = QFileDialog.getSaveFileName(self, 'Lưu bản thu MIDI', 'ban-thu.mid', 'MIDI (*.mid)')
        if not path:
            return
        if Path(path).suffix.lower() not in ('.mid', '.midi'):
            path += '.mid'
        try:
            save_midi(self.recording, path)
        except OSError as exc:
            self.record_status.setText(f'Lỗi lưu MIDI. {exc}')
            return
        self.recording = None
        self.record_status.setText(f'Đã lưu {path}')
        self.update_controls()

    def confirm_discard(self):
        return QMessageBox.question(
            self, 'Bản thu chưa lưu', 'Bỏ bản thu MIDI hiện tại?',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        ) == QMessageBox.StandardButton.Yes

    def refresh_audio(self):
        selected = self.audio_devices.currentData()
        inputs = self.devices.audioInputs()
        default = self.devices.defaultAudioInput().id()
        preferred = selected.id() if selected is not None else default
        self.audio_devices.clear()
        for device in inputs:
            self.audio_devices.addItem(device.description(), device)
            if device.id() == preferred:
                self.audio_devices.setCurrentIndex(self.audio_devices.count() - 1)
        if not inputs and self.capture.source is None:
            self.audio_status.setText('Windows chưa báo có micrô hoặc đầu vào âm thanh.')
        self.update_controls()

    def start_audio(self):
        device = self.audio_devices.currentData()
        if device is None:
            return
        path, _ = QFileDialog.getSaveFileName(self, 'Lưu bản thu âm thanh', 'ban-thu.wav', 'WAV (*.wav)')
        if not path:
            return
        if Path(path).suffix.lower() != '.wav':
            path += '.wav'
        try:
            self.capture.start(device, path)
        except (RuntimeError, OSError) as exc:
            self.audio_finished('', str(exc))
            return
        self.audio_status.setText(f'● Đang ghi từ {device.description()}. Nhấn Dừng và lưu WAV.')
        self.update_controls()

    def audio_finished(self, path, error):
        self.audio_status.setText(f'Không lưu được WAV. {error}' if error else f'Đã lưu {path}')
        self.update_controls()

    def update_controls(self):
        connected = self.port is not None
        self.connect_button.setText('Ngắt kết nối' if connected else 'Kết nối')
        self.connect_button.setEnabled(connected or self.midi_devices.count() > 0)
        self.midi_devices.setEnabled(not connected)
        self.refresh_button.setEnabled(not connected)
        self.midi_start.setEnabled(not self.recording_active)
        self.midi_stop.setEnabled(self.recording_active)
        self.midi_save.setEnabled(self.recording is not None and not self.recording_active)
        capturing = self.capture.source is not None
        self.audio_devices.setEnabled(not capturing)
        self.audio_start.setEnabled(not capturing and self.audio_devices.count() > 0)
        self.audio_stop.setEnabled(capturing)
        self.recording_changed.emit()

    def can_close(self):
        if self.recording_active or self.capture.source is not None:
            QMessageBox.information(self, 'Đang ghi', 'Hãy dừng ghi trước khi thoát.')
            return False
        return self.recording is None or self.confirm_discard()

    def shutdown(self):
        self.disconnect_port()
        if pygame.midi.get_init():
            pygame.midi.quit()
