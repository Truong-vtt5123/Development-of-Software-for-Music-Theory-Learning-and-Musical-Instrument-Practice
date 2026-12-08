
import os

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QSlider, QComboBox,
    QFileDialog, QMessageBox, QSpinBox, QProgressBar
)
from PySide6.QtCore import Qt, QTimer

from core.metronome_engine import MetronomeEngine
from core.music_player_engine import MusicPlayerEngine


class MusicPlayerPage(QWidget):

    TIME_SIGNATURES = {
        "2/4": 2,
        "3/4": 3,
        "4/4": 4,
        "6/8": 6
    }

    def __init__(self, database, username="Student"):
        super().__init__()

        self.database = database
        self.username = username

        self.metronome = MetronomeEngine()
        self.player = MusicPlayerEngine()

        self.current_beat = 0
        self.is_metronome_running = False
        self.is_player_paused = False

        self.init_ui()

        self.metronome_timer = QTimer(self)
        self.metronome_timer.timeout.connect(self.tick)

        self.player_status_timer = QTimer(self)
        self.player_status_timer.timeout.connect(
            self.update_player_status
        )
        self.player_status_timer.start(500)

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(30, 25, 30, 25)
        main_layout.setSpacing(18)

        title = QLabel("Music Player & Metronome")
        title.setStyleSheet(
            "font-size: 27px; font-weight: bold; color: #f1f5f9;"
        )

        subtitle = QLabel(
            "Phát nhạc và luyện tập theo nhịp độ tùy chỉnh."
        )
        subtitle.setStyleSheet("color: #94a3b8;")

        main_layout.addWidget(title)
        main_layout.addWidget(subtitle)

        # ================= METRONOME =================

        metronome_frame = QFrame()
        metronome_frame.setStyleSheet(
            "background: #1e293b; border-radius: 12px;"
        )

        metronome_layout = QVBoxLayout(metronome_frame)
        metronome_layout.setContentsMargins(22, 20, 22, 20)
        metronome_layout.setSpacing(15)

        metronome_title = QLabel("METRONOME")
        metronome_title.setStyleSheet(
            "color: #38bdf8; font-size: 18px; font-weight: bold;"
        )
        metronome_layout.addWidget(metronome_title)

        settings_layout = QHBoxLayout()

        bpm_title = QLabel("Tempo (BPM)")
        bpm_title.setStyleSheet("color: white;")

        self.bpm_spin = QSpinBox()
        self.bpm_spin.setRange(40, 240)
        self.bpm_spin.setValue(100)
        self.bpm_spin.setSuffix(" BPM")
        self.bpm_spin.valueChanged.connect(self.update_bpm)

        self.signature_combo = QComboBox()
        self.signature_combo.addItems(
            self.TIME_SIGNATURES.keys()
        )
        self.signature_combo.currentTextChanged.connect(
            self.reset_beat
        )

        settings_layout.addWidget(bpm_title)
        settings_layout.addWidget(self.bpm_spin)
        settings_layout.addSpacing(20)

        signature_label = QLabel("Time Signature")
        signature_label.setStyleSheet("color: white;")

        settings_layout.addWidget(signature_label)
        settings_layout.addWidget(self.signature_combo)
        settings_layout.addStretch()

        metronome_layout.addLayout(settings_layout)

        # Hiển thị BPM lớn.
        self.bpm_display = QLabel("100 BPM")
        self.bpm_display.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.bpm_display.setStyleSheet(
            """
            color: #38bdf8;
            font-size: 38px;
            font-weight: bold;
            padding: 8px;
            """
        )
        metronome_layout.addWidget(self.bpm_display)

        # Thanh điều chỉnh BPM.
        self.bpm_slider = QSlider(Qt.Orientation.Horizontal)
        self.bpm_slider.setRange(40, 240)
        self.bpm_slider.setValue(100)
        self.bpm_slider.valueChanged.connect(
            self.bpm_spin.setValue
        )
        self.bpm_spin.valueChanged.connect(
            self.bpm_slider.setValue
        )

        self.bpm_slider.setStyleSheet(
            """
            QSlider::groove:horizontal {
                height: 7px;
                background: #334155;
                border-radius: 3px;
            }
            QSlider::handle:horizontal {
                background: #38bdf8;
                width: 18px;
                margin: -6px 0;
                border-radius: 9px;
            }
            """
        )

        metronome_layout.addWidget(self.bpm_slider)

        # Đèn báo từng phách.
        self.beat_layout = QHBoxLayout()
        self.beat_lights = []

        for index in range(6):
            light = QLabel(str(index + 1))
            light.setAlignment(Qt.AlignmentFlag.AlignCenter)
            light.setMinimumSize(42, 42)
            light.setStyleSheet(
                """
                background: #334155;
                color: #94a3b8;
                border-radius: 21px;
                font-size: 16px;
                font-weight: bold;
                """
            )

            self.beat_lights.append(light)
            self.beat_layout.addWidget(light)

        self.beat_layout.addStretch()
        metronome_layout.addLayout(self.beat_layout)

        self.beat_status = QLabel("Đang dừng")
        self.beat_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.beat_status.setStyleSheet(
            "color: #94a3b8; font-size: 14px;"
        )

        metronome_layout.addWidget(self.beat_status)

        # Các nút điều khiển.
        metronome_controls = QHBoxLayout()

        self.start_metronome_button = QPushButton("▶ Bắt đầu")
        self.start_metronome_button.clicked.connect(
            self.start_metronome
        )

        self.pause_metronome_button = QPushButton("Ⅱ Tạm dừng")
        self.pause_metronome_button.clicked.connect(
            self.pause_metronome
        )
        self.pause_metronome_button.setEnabled(False)

        self.stop_metronome_button = QPushButton("■ Dừng")
        self.stop_metronome_button.clicked.connect(
            self.stop_metronome
        )

        for button in [
            self.start_metronome_button,
            self.pause_metronome_button,
            self.stop_metronome_button
        ]:
            button.setMinimumHeight(42)
            button.setStyleSheet(
                """
                QPushButton {
                    background: #2563eb;
                    color: white;
                    border: none;
                    border-radius: 7px;
                    padding: 8px 15px;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background: #1d4ed8;
                }
                QPushButton:disabled {
                    background: #475569;
                    color: #94a3b8;
                }
                """
            )

            metronome_controls.addWidget(button)

        metronome_layout.addLayout(metronome_controls)
        main_layout.addWidget(metronome_frame)

        # ================= MUSIC PLAYER =================

        player_frame = QFrame()
        player_frame.setStyleSheet(
            "background: #1e293b; border-radius: 12px;"
        )

        player_layout = QVBoxLayout(player_frame)
        player_layout.setContentsMargins(22, 20, 22, 20)
        player_layout.setSpacing(14)

        player_title = QLabel("MUSIC PLAYER")
        player_title.setStyleSheet(
            "color: #38bdf8; font-size: 18px; font-weight: bold;"
        )

        player_layout.addWidget(player_title)

        self.file_label = QLabel("Chưa chọn file nhạc")
        self.file_label.setWordWrap(True)
        self.file_label.setStyleSheet(
            "color: #f8fafc; font-size: 14px; padding: 8px;"
        )

        player_layout.addWidget(self.file_label)

        self.player_status = QLabel("Trạng thái: Chưa phát")
        self.player_status.setStyleSheet(
            "color: #94a3b8; font-size: 13px;"
        )

        player_layout.addWidget(self.player_status)

        file_button = QPushButton("📂 Chọn file nhạc")
        file_button.setMinimumHeight(42)
        file_button.clicked.connect(self.open_music_file)
        file_button.setStyleSheet(
            """
            QPushButton {
                background: #0f766e;
                color: white;
                border: none;
                border-radius: 7px;
                padding: 8px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: #115e59;
            }
            """
        )

        player_layout.addWidget(file_button)

        player_controls = QHBoxLayout()

        self.play_button = QPushButton("▶ Phát")
        self.play_button.clicked.connect(self.play_music)

        self.pause_button = QPushButton("Ⅱ Tạm dừng")
        self.pause_button.clicked.connect(self.pause_music)

        self.stop_button = QPushButton("■ Dừng")
        self.stop_button.clicked.connect(self.stop_music)

        for button in [
            self.play_button,
            self.pause_button,
            self.stop_button
        ]:
            button.setMinimumHeight(42)
            button.setStyleSheet(
                """
                QPushButton {
                    background: #334155;
                    color: white;
                    border: none;
                    border-radius: 7px;
                    padding: 8px;
                }
                QPushButton:hover {
                    background: #475569;
                }
                """
            )

            player_controls.addWidget(button)

        player_layout.addLayout(player_controls)

        volume_layout = QHBoxLayout()

        volume_label = QLabel("Âm lượng")
        volume_label.setStyleSheet("color: white;")

        self.volume_slider = QSlider(Qt.Orientation.Horizontal)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(70)
        self.volume_slider.valueChanged.connect(
            self.change_volume
        )

        self.volume_value = QLabel("70%")
        self.volume_value.setStyleSheet("color: #38bdf8;")

        volume_layout.addWidget(volume_label)
        volume_layout.addWidget(self.volume_slider)
        volume_layout.addWidget(self.volume_value)

        player_layout.addLayout(volume_layout)

        main_layout.addWidget(player_frame)
        main_layout.addStretch()

        self.change_volume(70)

    # ================= METRONOME METHODS =================

    def update_bpm(self, value):
        self.bpm_display.setText(f"{value} BPM")

        if self.is_metronome_running:
            interval = round(60000 / value)
            self.metronome_timer.setInterval(interval)

    def reset_beat(self):
        self.current_beat = 0
        self.update_beat_lights()

    def start_metronome(self):
        self.current_beat = 0
        self.is_metronome_running = True

        interval = round(
            60000 / self.bpm_spin.value()
        )

        self.metronome_timer.start(interval)

        self.start_metronome_button.setEnabled(False)
        self.pause_metronome_button.setEnabled(True)

        self.beat_status.setText("Đang chạy")

        self.tick()

    def tick(self):
        if not self.is_metronome_running:
            return

        beats_per_bar = self.TIME_SIGNATURES[
            self.signature_combo.currentText()
        ]

        self.current_beat = (
            self.current_beat % beats_per_bar
        ) + 1

        self.metronome.play_beat(
            strong=(self.current_beat == 1)
        )

        self.update_beat_lights()

    def update_beat_lights(self):
        beats_per_bar = self.TIME_SIGNATURES[
            self.signature_combo.currentText()
        ]

        for index, light in enumerate(self.beat_lights):
            if index >= beats_per_bar:
                light.hide()
                continue

            light.show()

            if index + 1 == self.current_beat:
                color = (
                    "#f97316"
                    if index == 0
                    else "#0ea5e9"
                )

                light.setStyleSheet(
                    f"""
                    background: {color};
                    color: white;
                    border-radius: 21px;
                    font-size: 16px;
                    font-weight: bold;
                    """
                )
            else:
                light.setStyleSheet(
                    """
                    background: #334155;
                    color: #94a3b8;
                    border-radius: 21px;
                    font-size: 16px;
                    font-weight: bold;
                    """
                )

    def pause_metronome(self):
        if not self.is_metronome_running:
            return

        self.metronome_timer.stop()
        self.metronome.stop()

        self.is_metronome_running = False

        self.start_metronome_button.setEnabled(True)
        self.pause_metronome_button.setEnabled(False)

        self.beat_status.setText("Đã tạm dừng")

    def stop_metronome(self):
        self.metronome_timer.stop()
        self.metronome.stop()

        self.is_metronome_running = False
        self.current_beat = 0

        self.start_metronome_button.setEnabled(True)
        self.pause_metronome_button.setEnabled(False)

        self.beat_status.setText("Đang dừng")
        self.update_beat_lights()

    # ================= MUSIC PLAYER METHODS =================

    def open_music_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Chọn file nhạc",
            "",
            "Audio Files (*.mp3 *.wav *.ogg)"
        )

        if not file_path:
            return

        try:
            self.player.load(file_path)

            self.file_label.setText(
                os.path.basename(file_path)
            )

            self.player_status.setText(
                "Trạng thái: Đã tải file"
            )

            self.is_player_paused = False

        except Exception as error:
            QMessageBox.critical(
                self,
                "Lỗi mở file nhạc",
                str(error)
            )

    def play_music(self):
        if not self.player.current_file:
            QMessageBox.warning(
                self,
                "Chưa có file nhạc",
                "Vui lòng chọn file nhạc trước."
            )
            return

        try:
            self.player.play()
            self.is_player_paused = False

            self.player_status.setText("Trạng thái: Đang phát")

        except Exception as error:
            QMessageBox.critical(
                self,
                "Lỗi phát nhạc",
                str(error)
            )

    def pause_music(self):
        if not self.player.current_file:
            return

        self.player.pause()
        self.is_player_paused = True

        self.player_status.setText("Trạng thái: Đã tạm dừng")

    def stop_music(self):
        self.player.stop()
        self.is_player_paused = False

        self.player_status.setText("Trạng thái: Đã dừng")

    def change_volume(self, value):
        self.player.set_volume(value / 100)
        self.volume_value.setText(f"{value}%")

    def update_player_status(self):
        if not self.player.current_file:
            return

        if self.is_player_paused:
            return

        if not self.player.is_playing():
            self.player_status.setText(
                "Trạng thái: Đã kết thúc hoặc đang dừng"
            )

    def close_engines(self):
        self.metronome_timer.stop()
        self.player_status_timer.stop()

        self.metronome.stop()
        self.player.stop()

        self.player.close()
