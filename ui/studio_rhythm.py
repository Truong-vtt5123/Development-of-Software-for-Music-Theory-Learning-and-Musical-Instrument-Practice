from ui.language import tr
from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import QCheckBox, QHBoxLayout, QLabel, QPushButton, QSpinBox, QWidget

from core.guitar_engine import GuitarEngine
from core.guitar_tab_engine import BASS
from core.metronome_engine import MetronomeEngine
from core.piano_engine import PianoEngine


class StudioRhythm(QWidget):
    """A practice pulse and an optional repeating four-bar backing track."""

    PROGRESSION = (
        ('C', 36, (60, 64, 67)),
        ('Am', 33, (57, 60, 64)),
        ('F', 29, (57, 60, 65)),
        ('G', 31, (55, 59, 62)),
    )

    def __init__(self):
        super().__init__()
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 2, 0, 2)
        self.setStyleSheet("""
            QLabel, QCheckBox { color: #dce6f3; }
            QSpinBox { background: #29384d; color: white; padding: 4px; }
            QPushButton#rhythmPlay:checked { background: #1e695e; color: white; }
        """)
        row.addWidget(QLabel(tr('Nhịp luyện')))
        self.tempo = QSpinBox()
        self.tempo.setRange(30, 240)
        self.tempo.setValue(80)
        self.tempo.setSuffix(' BPM')
        row.addWidget(self.tempo)
        self.toggle = QPushButton(tr('Bật nhịp'), checkable=True, objectName='rhythmPlay')
        row.addWidget(self.toggle)
        self.backing = QCheckBox(tr('Đệm C · Am · F · G'))
        row.addWidget(self.backing)
        self.beat_label = QLabel('○  ○  ○  ○')
        self.beat_label.setMinimumWidth(100)
        row.addWidget(self.beat_label)
        row.addStretch()
        self.timer = QTimer(self, timerType=Qt.TimerType.PreciseTimer)
        self.timer.timeout.connect(self.play_beat)
        self.tempo.valueChanged.connect(self.change_tempo)
        self.toggle.toggled.connect(self.set_running)
        self.backing.toggled.connect(self.set_backing)
        self.beat = 0
        self.click = None
        self.bass = None
        self.keys = None
        self.change_tempo(self.tempo.value())

    def change_tempo(self, bpm):
        self.timer.setInterval(round(60000 / bpm))

    def set_running(self, running):
        self.toggle.setText(tr('Tắt nhịp') if running else tr('Bật nhịp'))
        if running:
            if self.click is None:
                self.click = MetronomeEngine()
            self.beat = 0
            self.play_beat()
            self.timer.start()
        else:
            self.timer.stop()
            self.set_backing(False)
            self.beat_label.setText('○  ○  ○  ○')

    def set_backing(self, active):
        if not active and self.bass is not None:
            self.bass.stop_all()
            self.keys.stop_all()

    def play_beat(self):
        measure, index = divmod(self.beat, 4)
        self.click.play_beat(strong=index == 0)
        label = '  '.join('●' if position == index else '○' for position in range(4))
        if self.backing.isChecked():
            if self.bass is None:
                self.bass = GuitarEngine()
                self.bass.set_profile((.75, .23, .66), 'bass', BASS)
                self.keys = PianoEngine()
            chord, root, notes = self.PROGRESSION[measure]
            label += f'   {chord}'
            if index in (0, 2):
                self.bass.play_midi(root if index == 0 else root + 7, velocity=45)
            if index in (1, 3):
                for note in notes:
                    self.keys.play_midi(note, velocity=31)
        self.beat_label.setText(label)
        self.beat = (self.beat + 1) % (4 * len(self.PROGRESSION))

    def stop(self):
        self.toggle.setChecked(False)

    def hideEvent(self, event):
        self.stop()
        super().hideEvent(event)
