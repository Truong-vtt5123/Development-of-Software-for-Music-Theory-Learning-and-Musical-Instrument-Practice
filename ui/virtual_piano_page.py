"""88-key piano with sample playback, MIDI import and step-by-step learning."""
from ui.language import tr
from PySide6.QtCore import Qt, QTimer, QElapsedTimer, QRectF, Signal
from PySide6.QtGui import QColor, QPainter, QPen, QFont, QShortcut, QKeySequence, QLinearGradient
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QComboBox,
    QFrame, QScrollArea, QFileDialog, QMessageBox, QSlider, QCheckBox,
    QProgressBar, QSizePolicy
)

from ui.instrument_portrait import instrument_portrait
from ui.studio_rhythm import StudioRhythm
from ui.staff_notation_widget import ScoreView
from core.piano_engine import PianoEngine
from core.song_library import built_in_songs, load_midi
from core.piano_learning_engine import PianoLearningEngine


class PianoKeyboard(QWidget):
    FIRST_MIDI, LAST_MIDI = 21, 108
    WHITE_WIDTH, WHITE_HEIGHT = 39, 290
    BLACK_WIDTH, BLACK_HEIGHT = 24, 174
    WHITE_PITCHES = {0, 2, 4, 5, 7, 9, 11}
    KEYBOARD_MAP = {
        'A': 60, 'W': 61, 'S': 62, 'E': 63, 'D': 64,
        'F': 65, 'T': 66, 'G': 67, 'Y': 68, 'H': 69,
        'U': 70, 'J': 71, 'K': 72
    }

    def __init__(self, parent=None, pitch_range=None):
        super().__init__(parent)
        self.first_midi, self.last_midi = pitch_range or (self.FIRST_MIDI, self.LAST_MIDI)
        self.compact = pitch_range is not None
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setMouseTracking(True)
        self.white_keys, self.black_keys = [], []
        self.active_midi = set()
        self.guide_midi = set()
        self.show_labels = True
        self.mouse_midi = None
        self.hover_midi = None
        self.on_note_pressed = None
        self.on_note_released = None
        self._build_keys()

    def _build_keys(self):
        white_pos = {}
        for midi in range(self.first_midi, self.last_midi + 1):
            if midi % 12 in self.WHITE_PITCHES:
                x = len(self.white_keys) * self.WHITE_WIDTH
                white_pos[midi] = x
                self.white_keys.append((midi, x))
        for midi in range(self.first_midi, self.last_midi + 1):
            if midi % 12 not in self.WHITE_PITCHES:
                left = midi - 1
                if left in white_pos:
                    x = white_pos[left] + self.WHITE_WIDTH - self.BLACK_WIDTH / 2
                    self.black_keys.append((midi, x))
        # Keep the entire 88-key keyboard inside its parent at any window width.
        self.setFixedHeight(238)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def x_for_midi(self, midi):
        for note, x in self.white_keys + self.black_keys:
            if note == midi:
                return x
        return 0

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.fillRect(self.rect(), QColor('#111827'))

        # Scale ONLY the key geometry, not the note text: labels remain readable.
        scale_x = self.width() / (len(self.white_keys) * self.WHITE_WIDTH)
        scale_y = self.height() / self.WHITE_HEIGHT
        painter.save()
        painter.scale(scale_x, scale_y)

        # Satin-black keyboard frame and the narrow red felt strip.
        painter.fillRect(QRectF(0, 0, len(self.white_keys) * self.WHITE_WIDTH, 11), QColor('#0b1220'))
        painter.fillRect(QRectF(0, 10, len(self.white_keys) * self.WHITE_WIDTH, 4), QColor('#9f2433'))

        for midi, x in self.white_keys:
            rect = QRectF(x + .7, 14, self.WHITE_WIDTH - 1.4, self.WHITE_HEIGHT - 21)
            if midi in self.active_midi:
                upper, lower = '#a8e2ff', '#3b82f6'
            elif midi in self.guide_midi:
                upper, lower = '#fff3ad', '#f4bb38'
            elif midi == self.hover_midi:
                upper, lower = '#ffffff', '#dcecff'
            else:
                upper, lower = '#ffffff', '#e5eaf1'
            grad = QLinearGradient(rect.topLeft(), rect.bottomLeft())
            grad.setColorAt(0, QColor(upper))
            grad.setColorAt(.77, QColor(upper))
            grad.setColorAt(1, QColor(lower))
            painter.setBrush(grad)
            painter.setPen(QPen(QColor('#a5afbd'), .85))
            painter.drawRoundedRect(rect, 2.5, 2.5)
            painter.fillRect(QRectF(x + 3, 17, 2, self.WHITE_HEIGHT - 31), QColor(255, 255, 255, 75))

        # Black keys cast a soft shadow on the white keys.
        for midi, x in self.black_keys:
            shadow = QRectF(x + 1.5, 15, self.BLACK_WIDTH + 1, self.BLACK_HEIGHT + 5)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(0, 0, 0, 75))
            painter.drawRoundedRect(shadow, 3, 4)
            rect = QRectF(x, 13, self.BLACK_WIDTH, self.BLACK_HEIGHT)
            if midi in self.active_midi:
                upper, lower = '#3b82f6', '#0e3c9e'
            elif midi in self.guide_midi:
                upper, lower = '#fbbf24', '#a85d0b'
            elif midi == self.hover_midi:
                upper, lower = '#334155', '#0f172a'
            else:
                upper, lower = '#293447', '#080d16'
            grad = QLinearGradient(rect.topLeft(), rect.bottomLeft())
            grad.setColorAt(0, QColor(upper))
            grad.setColorAt(.72, QColor(lower))
            grad.setColorAt(1, QColor('#060a11') if midi not in self.active_midi and midi not in self.guide_midi else QColor(lower))
            painter.setBrush(grad)
            painter.setPen(QPen(QColor('#020617'), 1))
            painter.drawRoundedRect(rect, 3, 3)
            painter.setPen(QPen(QColor(255, 255, 255, 45), 1))
            painter.drawLine(int(x + 3), 18, int(x + 3), self.BLACK_HEIGHT - 4)
            painter.setPen(QPen(QColor(255, 255, 255, 45), 2))
            painter.drawLine(int(x + 4), self.BLACK_HEIGHT + 9, int(x + self.BLACK_WIDTH - 4), self.BLACK_HEIGHT + 9)
        painter.restore()

        # Only octave anchors are labelled by default; avoid 88 tiny labels.
        if self.show_labels:
            font = QFont('Segoe UI', 9)
            font.setBold(True)
            painter.setFont(font)
            for midi, x in self.white_keys:
                if not self.compact and midi % 12 != 0 and midi not in (21, 108):
                    continue
                name = PianoEngine.midi_to_note(midi)
                px = x * scale_x
                pw = self.WHITE_WIDTH * scale_x
                painter.setPen(QColor('#1d4ed8') if midi % 12 == 0 else QColor('#475569'))
                painter.drawText(QRectF(px, self.height() - 29, pw, 18),
                                 Qt.AlignmentFlag.AlignCenter, name)

        painter.end()

    def note_at(self, x, y):
        if not (0 <= x < self.width() and 0 <= y < self.height()):
            return None
        x = x * (len(self.white_keys) * self.WHITE_WIDTH) / max(1, self.width())
        y = y * self.WHITE_HEIGHT / max(1, self.height())
        if y < self.BLACK_HEIGHT:
            for midi, pos in self.black_keys:
                if pos <= x < pos + self.BLACK_WIDTH:
                    return midi
        idx = int(x // self.WHITE_WIDTH)
        return self.white_keys[idx][0] if 0 <= idx < len(self.white_keys) else None

    def press(self, midi):
        self.active_midi.add(midi)
        self.update()
        if self.on_note_pressed:
            self.on_note_pressed(midi)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            midi = self.note_at(event.position().x(), event.position().y())
            if midi is not None:
                self.mouse_midi = midi
                self.press(midi)

    def mouseMoveEvent(self, event):
        midi = self.note_at(event.position().x(), event.position().y())
        if midi != self.hover_midi:
            self.hover_midi = midi
            if midi is not None:
                self.setToolTip(PianoEngine.midi_to_note(midi))
            self.update()
        if not event.buttons() & Qt.MouseButton.LeftButton:
            return
        if midi == self.mouse_midi:
            return
        if self.mouse_midi is not None:
            self.active_midi.discard(self.mouse_midi)
            if self.on_note_released is not None:
                self.on_note_released(self.mouse_midi)
        self.mouse_midi = midi
        if midi is not None:
            self.press(midi)
        self.update()

    def leaveEvent(self, event):
        self.hover_midi = None
        self.update()
        super().leaveEvent(event)

    def mouseReleaseEvent(self, event):
        if self.mouse_midi is not None:
            self.active_midi.discard(self.mouse_midi)
            if self.on_note_released is not None:
                self.on_note_released(self.mouse_midi)
            self.mouse_midi = None
            self.update()


class VirtualPianoPage(QWidget):
    performed_note = Signal(int)
    def __init__(self, database, username='Student'):
        super().__init__()
        self.database, self.username = database, username
        self.engine = PianoEngine()
        self.songs = built_in_songs()
        self.song = self.songs[0]
        self.learning = PianoLearningEngine()
        self.mode = 'idle'
        self.demo_position = 0.0
        self.demo_index = 0
        self.demo_active = {}
        self.demo_clock = QElapsedTimer()
        self.practice_clock = QElapsedTimer()
        self._saved = False
        self.timer = QTimer(self)
        self.timer.setInterval(20)
        self.timer.timeout.connect(self._demo_tick)
        self.shortcuts = []
        self._build_ui()
        self._setup_shortcuts()
        self._select_song(0)

    def _button(self, text, callback):
        btn = QPushButton(text)
        btn.clicked.connect(callback)
        btn.setMinimumHeight(36)
        return btn

    def _build_ui(self):
        self.setObjectName('PianoLearningPage')
        self.setStyleSheet('''
            QWidget#PianoLearningPage { background: #141922; }
            QLabel { color: #e2e8f0; }
            QPushButton { background: #303846; color: white; border: 0;
                border-radius: 7px; padding: 7px 11px; }
            QPushButton:hover { background: #475569; }
            QComboBox { background: #263345; color: white; padding: 8px;
                border: 1px solid #475569; border-radius: 6px; }
            QCheckBox { color: #e2e8f0; }
        ''')
        root = QVBoxLayout(self)
        root.setContentsMargins(14, 12, 14, 12)
        root.setSpacing(10)

        top = QHBoxLayout()
        title = QLabel(tr('Piano Studio · 88 phím'))
        title.setStyleSheet('font-size: 21px; font-weight: bold;')
        top.addWidget(title)
        top.addStretch()
        self.note_label = QLabel('---')
        self.note_label.setStyleSheet('color: #38bdf8; font-size: 24px; font-weight: bold;')
        top.addWidget(self.note_label)
        top.addWidget(instrument_portrait('piano', 'Piano'))
        root.addLayout(top)

        select_row = QHBoxLayout()
        select_row.addWidget(QLabel(tr('Bản nhạc:')))
        self.song_combo = QComboBox()
        for song in self.songs:
            self.song_combo.addItem(song.title)
        self.song_combo.currentIndexChanged.connect(self._select_song)
        select_row.addWidget(self.song_combo, 1)
        select_row.addWidget(self._button(tr('Nhập MIDI...'), self.import_midi))
        root.addLayout(select_row)

        sounds = QHBoxLayout()
        sounds.addWidget(QLabel(tr('Âm sắc Piano:')))
        self.sound_combo = QComboBox()
        self.sound_combo.addItem(tr('Mẫu piano Kawai đi kèm'), None)
        for path in self.engine.soundfonts():
            self.sound_combo.addItem(path.stem.replace('_', ' '), str(path))
            if path == getattr(self.engine, 'soundfont_path', None):
                self.sound_combo.setCurrentIndex(self.sound_combo.count()-1)
        self.sound_combo.currentIndexChanged.connect(self._change_sound)
        sounds.addWidget(self.sound_combo, 1)
        root.addLayout(sounds)
        controls = QHBoxLayout()
        controls.addWidget(self._button('▶ Nghe mẫu', self.start_demo))
        controls.addWidget(self._button('🎓 Luyện từng nốt', self.start_practice))
        controls.addWidget(self._button('⏸ Tạm dừng', self.pause_demo))
        controls.addWidget(self._button('▶ Tiếp tục', self.resume_demo))
        controls.addWidget(self._button('■ Dừng', self.stop))
        controls.addWidget(QLabel(tr('Tốc độ:')))
        self.speed_slider = QSlider(Qt.Orientation.Horizontal)
        self.speed_slider.setRange(50, 150)
        self.speed_slider.setValue(100)
        self.speed_slider.setMaximumWidth(130)
        controls.addWidget(self.speed_slider)
        self.speed_label = QLabel('100%')
        self.speed_slider.valueChanged.connect(
            lambda n: self.speed_label.setText(f'{n}%'))
        controls.addWidget(self.speed_label)
        self.names_box = QCheckBox(tr('Tên nốt'))
        self.names_box.setChecked(True)
        self.names_box.toggled.connect(self._toggle_names)
        controls.addWidget(self.names_box)
        root.addLayout(controls)
        self.rhythm = StudioRhythm()
        root.addWidget(self.rhythm)

        self.status = QLabel(tr('Chọn bản nhạc rồi nhấn Nghe mẫu hoặc Luyện từng nốt.'))
        self.status.setStyleSheet('color: #fbbf24;')
        root.addWidget(self.status)
        self.next_notes = QLabel('')
        self.next_notes.setStyleSheet('color: #93c5fd; font-size: 14px;')
        root.addWidget(self.next_notes)
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        root.addWidget(self.progress)

        self.score = ScoreView()
        score_controls = QHBoxLayout()
        score_controls.addWidget(QLabel(tr('Hiển thị bản nhạc:')))
        self.score_mode = QComboBox()
        self.score_mode.addItems([tr('Khuông nhạc · khóa Sol / Fa'), tr('Piano Roll · cao độ / thời gian')])
        self.score_mode.currentIndexChanged.connect(self.score.set_mode)
        score_controls.addWidget(self.score_mode, 1)
        root.addLayout(score_controls)
        root.addWidget(self.score, 1)
        # All 88 keys visible in one frame: no horizontal scrollbar.
        self.piano = PianoKeyboard()
        self.piano.on_note_pressed = self._user_note
        root.addWidget(self.piano)
        shortcuts = QHBoxLayout()
        for key, midi in PianoKeyboard.KEYBOARD_MAP.items():
            note = self.engine.midi_to_note(midi)
            button = self._button(f'{key}  {note}', lambda checked=False, n=midi: self._shortcut_note(n))
            button.setToolTip(f'Chơi {note}')
            shortcuts.addWidget(button)
        root.addLayout(shortcuts)
        help_text = QLabel(tr('Vàng · Nốt cần đánh     Xanh · Phím đang phát'))
        help_text.setStyleSheet('color: #94a3b8; font-size: 12px;')
        root.addWidget(help_text)


    def _setup_shortcuts(self):
        for key, midi in PianoKeyboard.KEYBOARD_MAP.items():
            shortcut = QShortcut(QKeySequence(key), self)
            shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
            shortcut.activated.connect(lambda n=midi: self._shortcut_note(n))
            self.shortcuts.append(shortcut)

    def _shortcut_note(self, midi):
        self.piano.press(midi)
        QTimer.singleShot(140, lambda n=midi: self._release_highlight(n))

    def _release_highlight(self, midi):
        self.piano.active_midi.discard(midi)
        self.piano.update()

    def _toggle_names(self, enabled):
        self.piano.show_labels = enabled
        self.piano.update()

    def scroll_to_midi(self, midi):
        # Compatibility with existing calls: the keyboard never moves.
        pass

    def _select_song(self, index):
        if not 0 <= index < len(self.songs):
            return
        self.stop()
        self.song = self.songs[index]
        self.score.set_song(self.song)
        self.learning.load(self.song)
        self.status.setText(f'{self.song.title} · {len(self.song.events)} nốt · {self.song.source}')
        self._show_upcoming()

    def import_midi(self):
        path, _ = QFileDialog.getOpenFileName(
            self, 'Chọn bản nhạc MIDI', '', 'MIDI (*.mid *.midi)')
        if not path:
            return
        getattr(self, 'midi_importer', self._load_midi_path)(path)

    def _load_midi_path(self, path):
        try:
            song = load_midi(path)
        except Exception as exc:
            QMessageBox.warning(self, 'Không đọc được MIDI', str(exc))
            return
        self.songs.append(song)
        self.song_combo.addItem(f'{song.title} (MIDI)')
        self.song_combo.setCurrentIndex(len(self.songs) - 1)

    def _show_upcoming(self):
        if self.mode == 'practice':
            if not self.learning.finished:
                self.score.set_position(self.learning.groups[self.learning.index][0])
            groups = self.learning.groups[self.learning.index:self.learning.index + 6]
            parts = ['+'.join(PianoEngine.midi_to_note(n) for n in sorted(group))
                     for _, group in groups]
            self.next_notes.setText('Tiếp theo: ' + ('  →  '.join(parts) if parts else 'Hoàn thành!'))
            self.piano.guide_midi = set(self.learning.expected)
        else:
            self.next_notes.setText('Bài: ' + self.song.title)
            self.piano.guide_midi.clear()
        self.piano.update()

    def _user_note(self, midi, velocity=85, external=False, monitor=True):
        if not external:
            self.performed_note.emit(midi)
        note = PianoEngine.midi_to_note(midi)
        self.note_label.setText(note)
        if monitor:
            self.engine.play_note(note, velocity=velocity)
        if self.mode != 'practice':
            return
        result = self.learning.input_note(midi)
        if not result.correct:
            self.status.setText(f'Chưa đúng: {note}. Hãy đánh {", ".join(PianoEngine.midi_to_note(n) for n in result.expected)}')
        else:
            self.status.setText(f'Đúng: {note} ✓')
        self.progress.setValue(int(self.learning.index / max(1, len(self.learning.groups)) * 100))
        if result.finished:
            self._finish_practice()
        else:
            self._show_upcoming()

    def start_demo(self):
        self.stop()
        if not self.song.events:
            return
        self.mode = 'demo'
        self.demo_index = 0
        self.demo_active = {}
        self.demo_position = 0.0
        self.demo_clock.start()
        self.timer.start()
        self.status.setText('Đang chơi mẫu...')
        self._demo_tick()

    def _demo_tick(self):
        if self.mode != 'demo':
            return
        self.demo_position += self.demo_clock.restart() / 1000.0 * self.speed_slider.value() / 100.0
        elapsed = self.demo_position
        self.score.set_position(min(elapsed, self.song.duration))
        events = self.song.events
        # Advance all events whose scheduled onset has passed.
        while self.demo_index < len(events) and events[self.demo_index].start <= elapsed:
            e = events[self.demo_index]
            self.engine.play_midi(
                e.midi, duration=e.duration * 100 / self.speed_slider.value(),
                velocity=getattr(e, "velocity", 85) or 85
            )
            self.note_label.setText(PianoEngine.midi_to_note(e.midi))
            self.demo_active[e.midi] = max(self.demo_active.get(e.midi, 0), e.start + e.duration)
            self.demo_index += 1
        self.demo_active = {n: end for n, end in self.demo_active.items() if end > elapsed}
        self.piano.active_midi = set(self.demo_active)
        self.piano.update()
        self.progress.setValue(min(100, int(elapsed / max(.01, self.song.duration) * 100)))
        if self.demo_index >= len(events) and elapsed >= self.song.duration:
            self.timer.stop()
            self.mode = 'idle'
            self.piano.active_midi.clear()
            self.piano.update()
            self.status.setText(tr('Đã chơi mẫu xong. Chọn Luyện từng nốt để tập.'))

    def _change_sound(self, index):
        previous = getattr(self.engine, 'soundfont_path', None)
        self.stop()
        try:
            path = self.sound_combo.itemData(index)
            if path:
                self.engine.select_soundfont(path)
            else:
                if self.engine._synth is not None:
                    self.engine._synth.delete()
                    self.engine._synth = None
                self.engine.soundfont_path = None
                self.engine.sound_cache.clear()
        except Exception as exc:
            QMessageBox.warning(self, 'SoundFont', str(exc))
            self.sound_combo.blockSignals(True)
            self.sound_combo.setCurrentIndex(max(0, self.sound_combo.findData(str(previous))))
            self.sound_combo.blockSignals(False)

    def pause_demo(self):
        if self.mode != 'demo':
            return
        self._demo_tick()
        if self.mode != 'demo':
            return
        self.timer.stop()
        self.mode = 'paused'
        self.engine.stop_all()
        self.piano.active_midi.clear()
        self.piano.update()
        self.status.setText('Đã tạm dừng. Nhấn Tiếp tục để nghe tiếp.')

    def resume_demo(self):
        if self.mode != 'paused':
            return
        self.mode = 'demo'
        for midi, end in self.demo_active.items():
            remaining = end - self.demo_position
            if remaining > 0:
                self.engine.play_midi(midi, duration=remaining*100/self.speed_slider.value())
        self.demo_clock.start()
        self.timer.start()
        self.status.setText('Đang chơi mẫu...')

    def start_practice(self):
        self.stop()
        self.learning.load(self.song)
        self._saved = False
        self.mode = 'practice'
        self.practice_clock.start()
        self.progress.setValue(0)
        self.status.setText(tr('Hãy nhấn phím màu vàng để bắt đầu.'))
        self._show_upcoming()

    def _finish_practice(self):
        if self._saved:
            return
        self._saved = True
        seconds = max(1, self.practice_clock.elapsed() // 1000)
        accuracy = self.learning.accuracy
        self.mode = 'idle'
        self.piano.guide_midi.clear()
        self.piano.update()
        self.progress.setValue(100)
        self.status.setText(f'Hoàn thành! Đúng {self.learning.correct}, sai {self.learning.wrong}, chính xác {accuracy}%.')
        self.next_notes.setText('Hoàn thành bản nhạc!')
        if self.database is not None and hasattr(self.database, 'save_practice_session'):
            try:
                self.database.save_practice_session(self.username, 'Piano', seconds, accuracy)
            except Exception as exc:
                QMessageBox.warning(self, 'Không lưu được tiến độ', str(exc))

    def stop(self):
        self.timer.stop()
        self.mode = 'idle'
        self.demo_position = 0.0
        self.progress.setValue(0)
        self.score.set_position(0)
        self.demo_active = {}
        self.piano.active_midi.clear()
        self.piano.guide_midi.clear()
        self.piano.update()
        # Stops generated piano Sound objects; other shared Sound channels may also stop.
        self.engine.stop_all()

    def closeEvent(self, event):
        self.stop()
        self.engine.close()
        super().closeEvent(event)
