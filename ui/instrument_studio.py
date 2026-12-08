from io import BytesIO
from pathlib import Path
from time import monotonic

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QKeySequence, QPixmap, QShortcut
from PySide6.QtWidgets import (
    QComboBox, QFileDialog, QGridLayout, QHBoxLayout, QLabel, QMessageBox,
    QProgressBar, QPushButton, QScrollArea, QSlider, QSpinBox, QVBoxLayout, QWidget,
)

from ui.instrument_stage import InstrumentStage
from ui.language import tr

from config import IMAGES_DIR
from core.instrument_audio import InstrumentAudio
from core.instrument_catalog import BOWED, DRUMS, KEYS, MALLETS, WIND, adapt_song, exercises
from core.metronome_engine import MetronomeEngine
from core.piano_engine import PianoEngine
from core.piano_learning_engine import PianoLearningEngine
from core.song_library import built_in_songs, parse_midi
from ui.staff_notation_widget import ScoreView
from ui.studio_rhythm import StudioRhythm
from ui.virtual_piano_page import PianoKeyboard


class InstrumentSurface(QWidget):
    played = Signal(int)
    held = Signal(int)
    released = Signal(int)
    SHORTCUTS = 'ASDFGHJKLQWERTYUIOP'

    def __init__(self, instrument):
        super().__init__()
        self.buttons = {}
        self.keys = {}
        self.keyboard = None
        self.bindings = []
        self.sustained = instrument.group == KEYS
        self.selected = None
        self.stage = None
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        if instrument.group == KEYS:
            self.keyboard = PianoKeyboard(pitch_range=(instrument.low, instrument.high))
            self.keyboard.setFixedHeight(145)
            self.keyboard.on_note_pressed = self.held.emit
            self.keyboard.on_note_released = self.released.emit
            root.addWidget(self.keyboard)
        grid = QGridLayout()
        root.addLayout(grid)
        if instrument.strings:
            self.string_grid(grid, instrument)
        elif instrument.group == KEYS:
            for slot, (key, midi) in enumerate(PianoKeyboard.KEYBOARD_MAP.items()):
                self.add_note(grid, 0, slot, midi, key=key)
        elif instrument.group == MALLETS:
            for midi in instrument.notes:
                octave, pitch = divmod(midi - instrument.low + instrument.low % 12, 12)
                self.add_note(grid, octave * 2 + (0 if pitch in (1, 3, 6, 8, 10) else 1),
                              pitch, midi, key=self.key_for(midi - instrument.low))
        else:
            for slot, (midi, label) in enumerate(instrument.pads or tuple((n, '') for n in instrument.notes)):
                row, column = divmod(slot, 9)
                self.add_note(grid, row, column, midi, label, self.key_for(slot), instrument.group == DRUMS)

    def string_grid(self, grid, instrument):
        grid.addWidget(QLabel(tr('Dây')), 0, 0)
        grid.addWidget(QLabel('0'), 0, 1, alignment=Qt.AlignmentFlag.AlignCenter)
        for offset in range(1, 16):
            grid.addWidget(QLabel(str(offset)), 0, offset + 1, alignment=Qt.AlignmentFlag.AlignCenter)
        distinct = list(dict.fromkeys(instrument.strings))
        for row, open_note in enumerate(instrument.strings, 1):
            number = len(instrument.strings) + 1 - row
            grid.addWidget(QLabel(f'{number} · {PianoEngine.midi_to_note(open_note)}'), row, 0)
            last = 0 if instrument.voice == 'banjo' and row == 1 else min(instrument.high - open_note, 15)
            for offset in range(last + 1):
                midi = open_note + offset
                key = ''
                if offset == 0:
                    key = self.key_for(distinct.index(midi))
                self.add_note(grid, row, offset + 1, midi, key=key, compact=True)
        # Play a chromatic span with the keyboard, starting at the lowest string.
        for offset, key in enumerate(self.SHORTCUTS[len(distinct):], 1):
            midi = instrument.low + offset
            if midi <= instrument.high:
                self.bind(key, midi)
        shortcut_help = '   '.join(f'{key} · {PianoEngine.midi_to_note(midi)}' for key, midi in self.keys.items())
        label = QLabel(shortcut_help, wordWrap=True)
        grid.addWidget(label, len(instrument.strings) + 1, 0, 1, 17)

    def key_for(self, slot):
        return self.SHORTCUTS[slot:slot + 1]

    def bind(self, key, midi):
        if key and key not in self.keys:
            self.keys[key] = midi
            binding = QShortcut(QKeySequence(key), self)
            binding.setContext(Qt.ShortcutContext.WindowShortcut)
            binding.setAutoRepeat(False)
            binding.activated.connect(lambda n=midi: self.played.emit(n))
            self.bindings.append(binding)

    def add_note(self, grid, row, column, midi, label='', key='', rhythm=False, compact=False):
        name = PianoEngine.midi_to_note(midi)
        label = tr(label)
        parts = [label] if rhythm else [name, label]
        if key:
            parts.append(f'[{key}]')
        button = QPushButton(' '.join(filter(None, parts)))
        if compact:
            button.setProperty('stringPosition', True)
        if rhythm:
            button.setMinimumHeight(76)
            button.setProperty('drumPad', True)
        button.setToolTip(label or name)
        button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        if self.sustained:
            button.pressed.connect(lambda n=midi: self.held.emit(n))
            button.released.connect(lambda n=midi: self.released.emit(n))
        else:
            button.clicked.connect(lambda checked=False, n=midi: self.played.emit(n))
        self.buttons.setdefault(midi, []).append(button)
        grid.addWidget(button, row, column)
        self.bind(key, midi)

    def highlights(self, active, expected):
        if self.stage is not None:
            self.stage.highlights(active, expected, self.selected)
        if self.keyboard is not None:
            self.keyboard.active_midi = set(active)
            self.keyboard.guide_midi = set(expected)
            self.keyboard.update()
        for note, buttons in self.buttons.items():
            state = ('played' if note in active else 'selected' if note == self.selected
                     else 'target' if note in expected else '')
            for button in buttons:
                if button.property('noteState') != state:
                    button.setProperty('noteState', state)
                    button.style().unpolish(button)
                    button.style().polish(button)


# B-flat trumpet in the practice register, keyed by concert pitch.
TRUMPET_VALVES = {
    58: (), 59: (1, 2, 3), 60: (1, 3), 61: (2, 3), 62: (1, 2), 63: (1,),
    64: (2,), 65: (), 66: (2, 3), 67: (1, 2), 68: (1,), 69: (2,),
    70: (), 71: (1, 2), 72: (1,), 73: (2,), 74: (), 75: (1,),
    76: (2,), 77: (),
}


class InstrumentStudio(QWidget):
    performed_note = Signal(int)
    changed_library = Signal()

    def __init__(self, database, username, library, instrument):
        super().__init__()
        self.database, self.username, self.library = database, username, library
        self.engine = None
        self.learning = PianoLearningEngine()
        self.mode = 'idle'
        self.instrument = instrument
        self.surface = None
        self.available_songs = {}
        self.percussion_imports = []
        self.stock = built_in_songs()
        self.entries = []
        self.song = None
        self.active = {}
        self.held_notes = {}
        self.timer = QTimer(self, interval=20, timerType=Qt.TimerType.PreciseTimer)
        self.timer.timeout.connect(self.tick)
    def showEvent(self, event):
        if self.engine is None:
            self.engine = InstrumentAudio()
            self.engine.select_voice(self.instrument.voice)
            self.build_ui()
            self.configure_instrument()
        super().showEvent(event)

    def build_ui(self):
        self.setObjectName('InstrumentStudio')
        self.setStyleSheet("""
            #InstrumentStudio { background: #111a2a; }
            QLabel { color: #dfe7f4; }
            QPushButton, QComboBox, QSpinBox { color: #f3f5f9; background: #26384d;
                border: 1px solid #455e76; border-radius: 6px; padding: 6px 9px; }
            QPushButton:hover { border-color: #7edbd2; }
            QPushButton[stringPosition="true"] { padding: 5px 2px; font-size: 10pt; }
            QPushButton[drumPad="true"] { background: #374763; font-weight: 700; }
            QPushButton[noteState="target"] { background: #f6ca73; color: #192337; }
            QPushButton[noteState="selected"] { border: 2px solid #70d9cf; }
            QPushButton[noteState="played"] { background: #70d9cf; color: #10252e; }
            QComboBox QAbstractItemView { color: white; background: #26384d; }
            QProgressBar { background: #223249; border: 1px solid #3d5269; color: white; text-align: center; }
            QProgressBar::chunk { background: #238478; }
            QScrollArea { background: transparent; border: none; }
        """)
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 12, 16, 12)
        banner = QHBoxLayout()
        info = QVBoxLayout()
        title = QLabel(tr(self.instrument.name), styleSheet='font-size: 24px; font-weight: 700; color: #89ded2;')
        info.addWidget(title)
        self.tip = QLabel(wordWrap=True)
        info.addWidget(self.tip)
        banner.addLayout(info, 1)
        root.addLayout(banner)
        self.rhythm = StudioRhythm()
        root.addWidget(self.rhythm)

        song_row = QHBoxLayout()
        self.song_box = QComboBox()
        self.score_mode = QComboBox()
        self.score_mode.addItems([tr('Khuông nhạc'), tr('Piano roll')])
        self.score_mode.currentIndexChanged.connect(lambda index: self.score.set_mode(index))
        song_row.addWidget(QLabel(tr('Bài luyện')))
        song_row.addWidget(self.song_box, 1)
        imported = QPushButton(tr('Nhập MIDI'))
        imported.clicked.connect(self.import_midi)
        song_row.addWidget(imported)
        self.show_score = QPushButton(tr('Bản nhạc'), checkable=True)
        song_row.addWidget(self.show_score)
        song_row.addWidget(self.score_mode)
        root.addLayout(song_row)

        transport = QHBoxLayout()
        self.listen = QPushButton(tr('Nghe mẫu'))
        self.listen.clicked.connect(self.toggle_demo)
        transport.addWidget(self.listen)
        for label, callback in ((tr('Luyện từng bước'), self.practice), (tr('Dừng'), self.stop)):
            button = QPushButton(label)
            button.clicked.connect(callback)
            transport.addWidget(button)
        self.timed = QPushButton(tr('Gõ đúng nhịp'))
        self.timed.clicked.connect(self.practice_timed)
        transport.addWidget(self.timed)
        transport.addStretch()
        transport.addWidget(QLabel(tr('Tốc độ')))
        self.speed = QSpinBox()
        self.speed.setRange(30, 150)
        self.speed.setValue(100)
        self.speed.setSuffix(' %')
        transport.addWidget(self.speed)
        root.addLayout(transport)

        self.status = QLabel(wordWrap=True)
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        root.addWidget(self.status)
        root.addWidget(self.progress)
        self.score = ScoreView()
        root.addWidget(self.score)
        self.score.setMaximumHeight(225)
        self.score.hide()
        self.score_mode.hide()
        self.show_score.toggled.connect(self.score.setVisible)
        self.show_score.toggled.connect(self.score_mode.setVisible)
        self.stage_layout = QVBoxLayout()
        self.stage_layout.setContentsMargins(0, 0, 0, 0)
        root.addLayout(self.stage_layout, 1)

        self.technique_status = QLabel()
        self.valves = {}
        if self.instrument.group in (BOWED, WIND):
            row = QHBoxLayout()
            row.addWidget(self.technique_status, 1)
            if self.instrument.group == BOWED:
                row.addWidget(QLabel(tr('Kéo vĩ')))
                bow = QSlider(Qt.Orientation.Horizontal)
                bow.setRange(0, 100)
                bow.setValue(50)
                bow.setMinimumWidth(190)
                bow.sliderMoved.connect(self.move_bow)
                bow.sliderReleased.connect(self.release_gesture)
                row.addWidget(bow)
                self.bow_stop = QTimer(self, interval=190, singleShot=True)
                self.bow_stop.timeout.connect(self.release_gesture)
            else:
                if self.instrument.voice == 'trumpet':
                    for number in (1, 2, 3):
                        valve = QPushButton(tr('Van') + f' {number}', checkable=True)
                        self.valves[number] = valve
                        row.addWidget(valve)
                breath = QPushButton(tr('Hơi'))
                breath.pressed.connect(self.start_gesture)
                breath.released.connect(self.release_gesture)
                row.addWidget(breath)
            root.addLayout(row)
        self.scroll = QScrollArea(widgetResizable=True)
        self.scroll.setMinimumHeight(70)
        self.scroll.setMaximumHeight(233)
        self.scroll.hide()
        self.show_controls = QPushButton(tr('Phím tắt'), checkable=True)
        self.show_controls.toggled.connect(self.scroll.setVisible)
        transport.insertWidget(4, self.show_controls)
        root.addWidget(self.scroll)
        root.setStretchFactor(self.scroll, 1)
        self.song_box.currentIndexChanged.connect(self.select_song)

    def configure_instrument(self):
        instrument = self.instrument
        tips = tr(instrument.tip)
        if instrument.group in (BOWED, WIND):
            self.technique_status.setText(tr(('Chọn vị trí rồi kéo vĩ') if instrument.group == BOWED
                                             else tr('Chọn nốt rồi giữ nút hơi')))
        if instrument.group == BOWED:
            tips += ' ' + tr('Chọn nốt trên dây rồi giữ và kéo chuột để kéo vĩ.')
        self.tip.setText(tips)
        surface = InstrumentSurface(instrument)
        if instrument.group in (BOWED, WIND):
            surface.played.connect(self.select_position)
        else:
            surface.played.connect(self.play_input)
        surface.held.connect(self.hold_note)
        surface.released.connect(self.release_note)
        if instrument.group == KEYS:
            self.stage = QLabel()
            self.stage.setAlignment(Qt.AlignmentFlag.AlignCenter)
            image = QPixmap(str(Path(IMAGES_DIR) / 'instruments' / f'{instrument.voice}.webp'))
            self.stage.setPixmap(image.scaled(215, 215, Qt.AspectRatioMode.KeepAspectRatio,
                                               Qt.TransformationMode.SmoothTransformation))
            self.stage.setMinimumHeight(180)
            self.stage_layout.addWidget(self.stage, 1)
            self.stage_layout.addWidget(surface.keyboard)
            surface.keyboard.show()
        else:
            self.stage = InstrumentStage(instrument)
            self.stage_layout.addWidget(self.stage, 1)
            self.stage.played.connect(surface.played.emit)
            surface.stage = self.stage
            if instrument.group == BOWED:
                self.stage.bow_moved.connect(self.move_bow)
                self.stage.gesture_ended.connect(self.release_gesture)
        for shortcut in surface.bindings:
            shortcut.setParent(self)
        self.scroll.setWidget(surface)
        self.surface = surface
        percussion = instrument.group == DRUMS
        self.timed.setVisible(percussion)
        self.show_score.setVisible(not percussion)
        self.fill_songs()

    def fill_songs(self, selected_id=None):
        instrument = self.instrument
        percussion = instrument.group == DRUMS
        items = [(None, song) for song in exercises(instrument)]
        if percussion:
            for imported in self.percussion_imports:
                song = adapt_song(imported, instrument)
                if song.events:
                    items.append((None, song))
        else:
            items.extend((None, song) for song in self.stock)
            items.extend(self.available_songs.items())
        self.entries = items
        self.song_box.blockSignals(True)
        self.song_box.clear()
        for _, song in items:
            self.song_box.addItem(tr(song.title))
        index = next((i for i, (entry, _) in enumerate(items) if entry == selected_id), 0)
        self.song_box.setCurrentIndex(index)
        self.song_box.blockSignals(False)
        self.select_song(index)

    def update_library(self, songs):
        self.available_songs = songs
        if self.engine is None:
            return
        previous = self.song_box.currentIndex()
        selected_id = self.entries[previous][0] if 0 <= previous < len(self.entries) else None
        if selected_id is not None or self.instrument.group != DRUMS:
            self.fill_songs(selected_id)

    def select_song(self, index):
        if index < 0:
            return
        self.stop()
        raw = self.entries[index][1]
        self.song = adapt_song(raw, self.instrument)
        if self.instrument.group != DRUMS:
            self.score.set_song(self.song)
        self.status.setText(f'{tr(raw.title)} · {raw.bpm:g} BPM')

    def import_midi(self):
        name, _ = QFileDialog.getOpenFileName(self, tr('Nhập bài luyện MIDI'), '', 'MIDI (*.mid *.midi)')
        if not name:
            return
        path = Path(name)
        try:
            if self.instrument.group == DRUMS:
                if path.stat().st_size > 8 * 1024 * 1024:
                    raise ValueError('File MIDI vượt quá 8 MB.')
                song = parse_midi(BytesIO(path.read_bytes()), path.stem, percussion=True)
                if not adapt_song(song, self.instrument).events:
                    raise ValueError('Bản MIDI không có tiếng gõ tương ứng với bảng trống hiện tại.')
                self.percussion_imports.append(song)
                self.fill_songs()
                self.song_box.setCurrentIndex(len(self.entries) - 1)
            else:
                song_id = self.library.add(path)
                self.changed_library.emit()
                self.fill_songs(song_id)
        except (OSError, ValueError, RuntimeError, EOFError) as error:
            QMessageBox.warning(self, tr('Không nhập được MIDI'), str(error))

    def prepare(self, mode):
        self.stop()
        self.mode = mode
        self.last_tick = monotonic()
        self.position = 0.
        self.index = 0
        self.speed.setEnabled(mode != 'timed')
        self.rate = self.speed.value() / 100
        self.timer.start()

    def toggle_demo(self):
        if self.mode == 'demo':
            self.mode = 'paused'
            self.engine.stop_all()
            self.active.clear()
            self.surface.highlights((), ())
            self.listen.setText(tr('Tiếp tục'))
        elif self.mode == 'paused':
            self.mode = 'demo'
            self.last_tick = monotonic()
            self.listen.setText(tr('Tạm dừng'))
        else:
            self.prepare('demo')
            self.listen.setText(tr('Tạm dừng'))
            self.status.setText(tr('Đang nghe mẫu'))
            self.tick()

    def practice(self):
        self.prepare('practice')
        self.learning.load(self.song)
        self.practice_started = monotonic()
        self.show_target()

    def show_target(self):
        notes = [note for note in self.learning.expected if note not in self.learning.pressed]
        labels = dict(self.instrument.pads)
        names = ' · '.join(labels.get(note) or PianoEngine.midi_to_note(note) for note in notes)
        self.status.setText(tr('Nốt cần chơi · ' + names))
        if self.instrument.group != DRUMS:
            self.score.set_position(self.learning.groups[self.learning.index][0])
        self.surface.highlights(self.active, notes)

    def practice_timed(self):
        self.rhythm.stop()
        self.prepare('timed')
        self.beat_time = 60 / self.song.bpm
        self.position = -4 * self.beat_time
        self.next_beat = -4
        self.clicks = None
        self.pending = set()
        self.hits = 0
        self.errors = 0
        self.rhythm_window = min(.19, self.beat_time * .22 * self.rate)
        self.status.setText(tr('Chuẩn bị · nghe 4 nhịp đếm vào'))

    def tick(self):
        now = monotonic()
        if self.mode in ('demo', 'timed'):
            if self.mode == 'demo':
                self.rate = self.speed.value() / 100
            self.position += (now - self.last_tick) * self.rate
        self.last_tick = now
        self.active = {note: deadline for note, deadline in self.active.items() if deadline > now}
        if self.mode == 'demo':
            self.advance_demo(now)
        elif self.mode == 'timed':
            self.advance_rhythm()
        else:
            expected = set(self.learning.expected) - self.learning.pressed if self.mode == 'practice' else ()
            self.surface.highlights(self.active, expected)
            if self.mode in ('idle', 'paused') and not self.active:
                self.timer.stop()

    def advance_demo(self, now):
        self.score.set_position(self.position)
        while self.index < len(self.song.events) and self.song.events[self.index].start <= self.position:
            event = self.song.events[self.index]
            remaining = event.start + event.duration - self.position
            if remaining > 0:
                self.engine.play_midi(event.midi, duration=remaining / self.rate)
                self.active[event.midi] = now + remaining / self.rate
            self.index += 1
        self.show_progress()
        self.surface.highlights(self.active, ())
        if self.position >= self.song.duration:
            self.finish(tr('Đã nghe hết bài.'))

    def advance_rhythm(self):
        if self.clicks is None:
            self.clicks = MetronomeEngine()
        if self.position >= self.next_beat * self.beat_time:
            self.clicks.play_beat(strong=self.next_beat % 4 == 0)
            self.next_beat += 1
        events = self.song.events
        while self.index < len(events) and events[self.index].start <= self.position + self.rhythm_window:
            self.pending.add(self.index)
            self.index += 1
        expired = {i for i in self.pending if events[i].start < self.position - self.rhythm_window}
        self.pending.difference_update(expired)
        self.errors += len(expired)
        self.surface.highlights(self.active, {events[i].midi for i in self.pending})
        self.show_progress()
        if self.position >= max(self.song.duration, events[-1].start + self.rhythm_window):
            accuracy = self.hits / max(1, self.hits + self.errors) * 100
            self.save_practice(self.song.duration, accuracy)
            self.finish(tr(f'Đúng nhịp {self.hits}/{len(events)} · Chính xác {accuracy:.1f}%'))

    def select_position(self, midi):
        if self.mode in ('demo', 'paused'):
            return
        self.release_gesture()
        self.surface.selected = midi
        note = PianoEngine.midi_to_note(midi)
        valves = TRUMPET_VALVES.get(midi) if self.valves else None
        if valves is not None:
            written = PianoEngine.midi_to_note(midi + 2)
            fingering = ' + '.join(str(number) for number in valves) or tr('Van mở')
            note = f"{note} · {tr('Nốt viết')} {written} · {fingering}"
        else:
            pad = dict(self.instrument.pads).get(midi)
            if pad:
                note += ' · ' + tr(pad)
        self.technique_status.setText(note)
        self.surface.highlights(self.active, self.learning.expected if self.mode == 'practice' else ())

    def move_bow(self, position):
        if self.surface.selected is None:
            return
        self.start_gesture()
        self.bow_stop.start()

    def start_gesture(self):
        midi = self.surface.selected
        if midi is None or midi in self.held_notes:
            return
        if self.valves:
            selected = tuple(number for number, button in self.valves.items() if button.isChecked())
            if selected != TRUMPET_VALVES[midi]:
                self.status.setText(tr('Chỉnh van theo tổ hợp đang hiển thị rồi thử lại.'))
                return
        self.hold_note(midi)

    def release_gesture(self):
        if self.surface.selected is not None:
            self.release_note(self.surface.selected)

    def hold_note(self, midi):
        if self.mode in ('demo', 'paused'):
            return
        self.play_input(midi, monitor=False)
        played = self.engine.play_midi(midi, duration=4)
        if played is not None:
            self.held_notes[midi] = played
            self.active[midi] = monotonic() + 4
            self.timer.start()

    def release_note(self, midi):
        played = self.held_notes.pop(midi, None)
        if played is not None:
            channel, sound = played
            if channel.get_sound() == sound:
                channel.fadeout(75)
            self.active.pop(midi, None)

    def play_input(self, midi, velocity=85, external=False, monitor=True):
        if midi not in self.instrument.notes or self.mode in ('demo', 'paused'):
            return
        if monitor:
            self.engine.play_midi(midi, velocity=velocity)
        if not external and self.instrument.group != DRUMS:
            self.performed_note.emit(midi)
        self.active[midi] = monotonic() + .22
        if not self.timer.isActive():
            self.timer.start()
        if self.mode == 'practice':
            result = self.learning.input_note(midi)
            self.progress.setValue(round(100 * self.learning.index / len(self.learning.groups)))
            if result.finished:
                accuracy = self.learning.accuracy
                self.save_practice(monotonic() - self.practice_started, accuracy)
                self.finish(tr(f'Hoàn thành · Chính xác {accuracy:g}%'))
            else:
                self.show_target()
                if not result.correct:
                    self.status.setText('Chưa đúng · ' + self.status.text())
        elif self.mode == 'timed':
            if self.position < -self.rhythm_window:
                return
            events = self.song.events
            matches = [i for i in self.pending if events[i].midi == midi]
            if matches:
                nearest = min(matches, key=lambda i: abs(events[i].start - self.position))
                self.pending.remove(nearest)
                self.hits += 1
            else:
                self.errors += 1
            self.status.setText(tr(f'Đúng nhịp · {self.hits}   |   Sai hoặc bỏ lỡ · {self.errors}'))
        else:
            self.surface.highlights(self.active, ())
            self.status.setText(dict(self.instrument.pads).get(midi) or PianoEngine.midi_to_note(midi))

    def save_practice(self, seconds, accuracy):
        if self.database is not None:
            self.database.save_practice_session(self.username, self.instrument.name, max(1, round(seconds)), accuracy)

    def show_progress(self):
        self.progress.setValue(max(0, min(100, int(100 * self.position / max(.01, self.song.duration)))))

    def finish(self, text):
        self.stop()
        self.progress.setValue(100)
        self.status.setText(text)

    def stop(self):
        if self.engine is None:
            return
        self.timer.stop()
        self.engine.stop_all()
        self.mode = 'idle'
        self.active.clear()
        self.held_notes.clear()
        if self.surface is not None:
            self.surface.selected = None
        self.speed.setEnabled(True)
        self.listen.setText(tr('Nghe mẫu'))
        self.progress.setValue(0)
        self.score.set_position(0)
        if self.surface is not None:
            self.surface.highlights((), ())

    def shutdown(self):
        if self.engine is not None:
            self.stop()
            self.engine.close()

    def hideEvent(self, event):
        self.stop()
        super().hideEvent(event)
