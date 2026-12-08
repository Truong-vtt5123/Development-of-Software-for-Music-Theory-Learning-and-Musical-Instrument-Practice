from time import monotonic
from bisect import bisect_right
from ui.language import tr
from PySide6.QtCore import Qt,QTimer,QPointF,QRectF,Signal
from PySide6.QtGui import QPainter,QColor,QPen,QKeySequence,QShortcut
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QComboBox,QFileDialog,QMessageBox,QProgressBar,QStackedWidget,QButtonGroup,QCheckBox)
from core.guitar_engine import GuitarEngine
from core.guitar_tab_engine import BASS,OPEN,adapt,event_positions,fingering,positions
from core.song_library import built_in_songs,load_midi
from core.piano_learning_engine import PianoLearningEngine
from ui.staff_notation_widget import StaffNotationWidget
from ui.sheet_music_widget import SheetMusicWidget
from ui.studio_rhythm import StudioRhythm
from ui.guitar_stage import GuitarStage, GUITAR_STYLES

class TabWidget(QWidget):
    def __init__(self):
        super().__init__(); self.setMinimumHeight(190); self.groups=[]; self.position=0
    def set_song(self,song,tuning=OPEN):
        self.tuning = tuning
        groups=[]
        for e in song.events:
            if groups and e.start-groups[-1][0]<=.03: groups[-1][1].append(e.midi)
            else: groups.append((e.start,[e.midi]))
        self.groups=[(t,fingering(ns, tuning)) for t,ns in groups]; self.times=[t for t,_ in self.groups]; self.set_position(0)
    def set_position(self,t): self.position=t; self.update()
    def paintEvent(self,event):
        p=QPainter(self); p.fillRect(self.rect(),QColor('#faf9f5')); h=(self.height()-40)/(len(self.tuning)-1); cursor=80; scale=max(65,(self.width()-80)/7)
        for i,s in enumerate('GDAE' if self.tuning == BASS else 'eBGDAE'):
            y=20+i*h; p.setPen(QColor('#64748b')); p.drawLine(QPointF(30,y),QPointF(self.width(),y)); p.drawText(QPointF(8,y+4),s)
        if self.groups:
            lo=bisect_right(self.times,self.position-2); hi=bisect_right(self.times,self.position+self.width()/scale)
            for t,points in self.groups[lo:hi]:
                x=cursor+(t-self.position)*scale
                if x<30: continue
                for s,f in points:
                    y=20+(s-1)*h; p.fillRect(QRectF(x-10,y-9,20,18),QColor('#faf9f5')); p.setPen(QColor('#0284c7' if abs(t-self.position)<.08 else '#172033')); p.drawText(QRectF(x-10,y-9,20,18),Qt.AlignmentFlag.AlignCenter,str(f))
        p.setPen(QPen(QColor('#0284c7'),2)); p.drawLine(QPointF(cursor,0),QPointF(cursor,self.height())); p.end()

class VirtualGuitarPage(QWidget):
    performed_note = Signal(int)
    CHORDS = {
        'C': (-1, 3, 2, 0, 1, 0), 'G': (3, 2, 0, 0, 0, 3),
        'Am': (-1, 0, 2, 2, 1, 0), 'Em': (0, 2, 2, 0, 0, 0),
        'D': (-1, -1, 0, 2, 3, 2), 'E': (0, 2, 2, 1, 0, 0),
        'F': (1, 3, 3, 2, 1, 1), 'Dm': (-1, -1, 0, 2, 3, 1),
    }

    def __init__(self, database=None, username=None, parent=None, *, bass_only=False):
        super().__init__(parent)
        self.engine = GuitarEngine()
        self.tuning = OPEN
        self.learning = PianoLearningEngine()
        self.mode = 'idle'
        self.position = 0.
        self.index = 0
        self.songs = built_in_songs()

        self.timer = QTimer(self, interval=20)
        self.timer.timeout.connect(self.tick)
        self.strum_timer = QTimer(self, interval=30)
        self.strum_timer.timeout.connect(self.strum_next)
        self.strum_queue = []
        self.play_flash = QTimer(self, interval=320, singleShot=True)
        self.play_flash.timeout.connect(self.clear_flash)
        self.setObjectName('GuitarStudio')
        self.setStyleSheet("""
            QWidget#GuitarStudio { background: #15171f; }
            QLabel { color: #dedce6; }
            QPushButton, QComboBox { color: #f1e9eb; background: #272834;
                border: 1px solid #4a4655; border-radius: 6px; padding: 7px 10px; }
            QPushButton:checked { color: #ffe0b1; background: #594253; border-color: #d19b8f; }
            QPushButton:hover { border-color: #e4af88; }
            QComboBox QAbstractItemView { color: #f1e9eb; background: #272834; }
            QProgressBar { color: #fff0d4; background: #2c2934; text-align: center; }
            QProgressBar::chunk { background: #885f75; }
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 12, 15, 12)

        header = QHBoxLayout()
        self.title = title = QLabel('Guitar Studio')
        title.setStyleSheet('font-size: 25px; font-weight: 700; color: #f5d4ad;')
        header.addWidget(title, 1)
        free = QPushButton(tr('Chơi tự do'), checkable=True, checked=True)
        self.learn_button = QPushButton(tr('Học bài hát'), checkable=True)
        modes = QButtonGroup(self)
        modes.addButton(free)
        modes.addButton(self.learn_button)
        self.learn_button.toggled.connect(self.set_learning_view)
        header.addWidget(free)
        header.addWidget(self.learn_button)
        layout.addLayout(header)

        styles = QHBoxLayout()
        self.models = QButtonGroup(self)
        model_indices = (4,) if bass_only else range(4)
        for index in model_indices:
            name = GUITAR_STYLES[index][0]
            button = QPushButton(tr(name), checkable=True)
            self.models.addButton(button, index)
            styles.addWidget(button)
        self.models.button(4 if bass_only else 0).setChecked(True)
        self.models.idClicked.connect(self.change_model)
        self.sound = QComboBox()
        self.sound.addItem(tr('Mẫu guitar đi kèm'), None)
        for path in self.engine.soundfonts():
            if 'guitar' not in path.stem.lower():
                continue
            for program, name in ((24, 'Nylon'), (25, 'Steel'), (26, 'Jazz'), (27, 'Điện sạch')):
                self.sound.addItem(f'{path.stem} · {name}', (path, program))
            if 'guitar' in path.stem.lower():
                self.sound.addItem(f'{path.stem} · preset 0', (path, 0))
        self.sound.currentIndexChanged.connect(self.change_sound)
        self.sound.setMaximumWidth(190)
        styles.addWidget(self.sound)
        layout.addLayout(styles)

        self.rhythm = StudioRhythm()
        layout.addWidget(self.rhythm)

        self.board = GuitarStage()
        self.board.played.connect(self.fret_string)
        self.board.plucked.connect(self.pluck_string)
        layout.addWidget(self.board, 1)

        self.free_panel = QWidget()
        free_layout = QVBoxLayout(self.free_panel)
        free_layout.setContentsMargins(0, 4, 0, 0)
        self.free_help = QLabel(tr('Chọn hợp âm hoặc bấm ngăn trên cần đàn. Bấm một dây, hoặc giữ chuột và kéo qua các dây trên thân đàn để gảy.'))
        self.free_help.setWordWrap(True)
        free_layout.addWidget(self.free_help)
        self.chord_controls = QWidget()
        chord_row = QHBoxLayout(self.chord_controls)
        chord_row.setContentsMargins(0, 0, 0, 0)
        self.chord_buttons = QButtonGroup(self)
        open_strings = QPushButton(tr('Dây buông'), checkable=True)
        open_strings.setChecked(True)
        self.chord_buttons.addButton(open_strings, len(self.CHORDS))
        chord_row.addWidget(open_strings)
        for index, (name, key) in enumerate(zip(self.CHORDS, 'ASDFQWER')):
            button = QPushButton(f'{name}  [{key}]', checkable=True)
            self.chord_buttons.addButton(button, index)
            chord_row.addWidget(button)
            self.bind_key(key, button.click)
        self.chord_buttons.idClicked.connect(self.choose_chord)
        self.auto_strum = QCheckBox(tr('Tự gảy hợp âm'))
        self.auto_strum.setStyleSheet('color: #e2e8f0;')
        chord_row.addWidget(self.auto_strum)
        free_layout.addWidget(self.chord_controls)
        strum_row = QHBoxLayout()
        self.attack = QComboBox()
        self.attack.addItems([tr('Quạt nhanh'), tr('Quạt đều'), tr('Rải dây')])
        self.attack.setCurrentIndex(1)
        self.direct = QCheckBox(tr('Bấm ngăn để phát'))
        self.direct.setStyleSheet('color: #e2e8f0;')
        strum_row.addWidget(self.direct)
        strum_row.addWidget(self.attack)
        for label, key, ascending in ((tr('Quạt xuống'), 'J', False), (tr('Quạt lên'), 'K', True)):
            button = QPushButton(f'{tr(label)} [{key}]')
            button.clicked.connect(lambda checked=False, up=ascending: self.play_chord(up))
            self.bind_key(key, button.click)
            strum_row.addWidget(button)
        self.next_chord = QPushButton('Hợp âm tiếp [Space]')
        self.next_chord.clicked.connect(self.advance_chord)
        self.bind_key('Space', self.advance_chord)
        strum_row.addWidget(self.next_chord)
        strum_row.addStretch()
        free_layout.addLayout(strum_row)
        layout.addWidget(self.free_panel)

        strings = QHBoxLayout()
        self.string_buttons = {}
        for string in range(6, 0, -1):
            key = str(string)
            button = QPushButton(tr(f'Dây {string}  [{key}]'))
            button.clicked.connect(lambda checked=False, s=string: self.pluck_string(s))
            shortcut = QShortcut(QKeySequence(key), self)
            shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
            shortcut.activated.connect(button.click)
            self.string_buttons[string] = (button, shortcut)
            strings.addWidget(button)
        layout.addLayout(strings)

        self.lesson_panel = QWidget()
        lesson_layout = QVBoxLayout(self.lesson_panel)
        lesson_layout.setContentsMargins(0, 3, 0, 0)
        songs_row = QHBoxLayout()
        self.song_box = QComboBox()
        self.song_box.addItems([song.title for song in self.songs])
        songs_row.addWidget(self.song_box, 1)
        imported = QPushButton(tr('Nhập MIDI'))
        imported.clicked.connect(self.import_midi)
        songs_row.addWidget(imported)
        self.view = QComboBox()
        self.view.addItems(['Guitar TAB', tr('Khuông nhạc'), 'Piano Roll'])
        songs_row.addWidget(self.view)
        self.speed = QComboBox()
        self.speed.addItems(['25%', '50%', '75%', '100%', '125%'])
        self.speed.setCurrentIndex(3)
        songs_row.addWidget(self.speed)
        lesson_layout.addLayout(songs_row)
        controls = QHBoxLayout()
        for label, callback in (
            (tr('Nghe mẫu'), self.demo), (tr('Luyện từng nốt'), self.practice),
            (tr('Tạm dừng'), self.pause), (tr('Tiếp tục'), self.resume), (tr('Dừng'), self.stop),
        ):
            button = QPushButton(label)
            button.clicked.connect(callback)
            controls.addWidget(button)
        lesson_layout.addLayout(controls)
        self.status = QLabel()
        self.status.setWordWrap(True)
        lesson_layout.addWidget(self.status)
        self.progress = QProgressBar()
        lesson_layout.addWidget(self.progress)
        self.score = QStackedWidget()
        self.views = [TabWidget(), StaffNotationWidget(), SheetMusicWidget()]
        for view in self.views:
            self.score.addWidget(view)
        self.view.currentIndexChanged.connect(self.score.setCurrentIndex)
        lesson_layout.addWidget(self.score)
        layout.addWidget(self.lesson_panel)

        self.song_box.currentIndexChanged.connect(self.select_song)
        self.select_song(0)
        self.set_learning_view(False)
        if bass_only:
            self.change_model(4)

    def bind_key(self, key, callback):
        shortcut = QShortcut(QKeySequence(key), self.free_panel)
        shortcut.setContext(Qt.ShortcutContext.WindowShortcut)
        shortcut.setAutoRepeat(False)
        shortcut.activated.connect(callback)

    def set_learning_view(self, enabled):
        self.rhythm.stop()
        self.stop()
        self.board.fretted.clear()
        self.free_panel.setVisible(not enabled)
        self.lesson_panel.setVisible(enabled)
        self.board.setMinimumHeight(150 if enabled else 235)
        if enabled:
            self.board.chord = set()
            self.board.chord_name = ''
            self.status.setText(self.song.title)
        else:
            self.select_chord(self.chord_buttons.checkedId())
        self.board.update()

    def change_model(self, index):
        old_tuning = self.tuning
        self.stop()
        self.board.set_style(index)
        self.sound.blockSignals(True)
        self.sound.setCurrentIndex(0)
        self.sound.blockSignals(False)
        bass = index == 4
        self.tuning = BASS if bass else OPEN
        bank = ('acoustic', 'nylon', 'clean', 'overdrive', 'bass')[index]
        self.engine.set_profile(GUITAR_STYLES[index][3:], bank, self.tuning)
        self.title.setText('Bass Studio' if bass else 'Guitar Studio')
        self.view.setItemText(0, 'Bass TAB' if bass else 'Guitar TAB')
        self.sound.setEnabled(not bass)
        self.chord_controls.setVisible(not bass)
        self.next_chord.setVisible(not bass)
        self.free_help.setText(
            tr('Bass E–A–D–G · Chọn ngăn rồi gảy từng dây trên thân đàn hoặc dùng các phím số.')
            if bass else tr('Chọn hợp âm hoặc bấm ngăn. Gảy từng dây hay kéo chuột qua các dây trên thân đàn.')
        )
        for string, (button, shortcut) in self.string_buttons.items():
            button.setVisible(string in self.tuning)
            shortcut.setEnabled(string in self.tuning)
        if old_tuning != self.tuning:
            self.select_song(self.song_box.currentIndex())
        self.select_chord(self.chord_buttons.checkedId() if not self.learn_button.isChecked() else -1)

    def choose_chord(self, index):
        self.select_chord(index)
        if self.tuning == OPEN and self.auto_strum.isChecked():
            self.play_chord()

    def advance_chord(self):
        if self.tuning != OPEN:
            return
        index = (self.chord_buttons.checkedId() + 1) % len(self.CHORDS)
        self.chord_buttons.button(index).click()

    def select_chord(self, index):
        self.board.fretted.clear()
        if self.tuning == BASS or index not in range(len(self.CHORDS)):
            self.board.chord_name = ''
            self.board.chord.clear()
            self.board.update()
            return
        name = tuple(self.CHORDS)[index]
        self.board.chord_name = name
        self.board.chord = {
            (string, fret) for string, fret in zip(range(6, 0, -1), self.CHORDS[name])
            if fret >= 0
        }
        self.board.update()

    def change_sound(self):
        self.stop(); data=self.sound.currentData()
        try:
            if data: self.engine.select_guitar(*data)
            else: self.engine.use_synthetic()
        except Exception as e: QMessageBox.warning(self,'SoundFont',str(e)); self.sound.blockSignals(True); self.sound.setCurrentIndex(0); self.sound.blockSignals(False); self.engine.use_synthetic()
    def select_song(self,i):
        if i<0:return
        self.stop()
        self.song = adapt(self.songs[i], self.tuning)
        self.learning.load(self.song)
        self.song_positions = event_positions(self.song.events, self.tuning)
        self.views[0].set_song(self.song, self.tuning)
        for view in self.views[1:]:
            view.set_song(self.song)
        self.status.setText(self.song.title)
        self.speed.setToolTip(f"Tempo gốc: {self.song.bpm:g} BPM")
    def import_midi(self):
        path,_=QFileDialog.getOpenFileName(self,tr('Nhập MIDI'),'','MIDI (*.mid *.midi)')
        if path:getattr(self, 'midi_importer', self._load_midi_path)(path)
    def _load_midi_path(self,path):
        try:
            original=load_midi(path); song=adapt(original, self.tuning); self.songs.append(original); self.song_box.addItem(song.title); self.song_box.setCurrentIndex(len(self.songs)-1)
            if len(song.events)!=len(original.events): self.status.setText(f'Đã bỏ {len(original.events)-len(song.events)} nốt ngoài phạm vi Guitar.')
        except Exception as e: QMessageBox.warning(self,'MIDI',str(e))
    def update_position(self):
        for v in self.views:v.set_position(self.position)
        self.progress.setValue(int(min(100,100*self.position/max(.01,getattr(getattr(self,'song',None),'duration',1)))))
        self.board.update()
    def stop(self):
        self.strum_timer.stop()
        self.strum_queue.clear()
        self.play_flash.stop()
        self.demo_pressed = {}
        self.board.vibration.clear()
        self.board.animation.stop()
        self.timer.stop(); self.engine.stop_all(); self.mode='idle'; self.position=0.; self.index=0; self.board.active=set(); self.board.target=set(); self.update_position()
    def demo(self): self.stop(); self.mode='demo'; self.last=monotonic(); self.timer.start()
    def pause(self):
        if self.mode=='demo': self.timer.stop(); self.engine.stop_all(); self.mode='paused'; self.status.setText('Đã tạm dừng')
    def resume(self):
        if self.mode!='paused':return
        self.mode='demo'; self.last=monotonic(); rate=self.rate()
        for string, (fret, end) in self.demo_pressed.items():
            if end > self.position:
                self.engine.play_string(string, fret, duration=(end-self.position)/rate)
                self.board.vibrate(string, fret)
        self.timer.start()
    def rate(self):return [ .25,.5,.75,1,1.25][self.speed.currentIndex()]
    def tick(self):
        now=monotonic(); rate=self.rate(); self.position+=(now-self.last)*rate; self.last=now; events=self.song.events
        while self.index<len(events) and events[self.index].start<=self.position:
            event = events[self.index]
            string, fret = self.song_positions[self.index]
            end = event.start + event.duration
            if end > self.position:
                self.engine.play_string(string, fret, duration=(end - self.position) / rate)
                self.board.vibrate(string, fret)
                self.demo_pressed[string] = (fret, end)
            self.index += 1
        self.demo_pressed = {
            string: (fret, end) for string, (fret, end) in self.demo_pressed.items()
            if end > self.position
        }
        self.board.active = {(string, fret) for string, (fret, _) in self.demo_pressed.items()}
        if self.board.active:
            self.status.setText('Nghe mẫu · ' + self.describe_positions(self.board.active))
        self.update_position()
        if self.position >= self.song.duration:
            self.timer.stop()
            self.mode = 'idle'
            self.status.setText('Hoàn thành nghe mẫu')
    def practice(self):
        self.stop()
        self.board.fretted.clear()
        self.learning.load(self.song)
        self.mode = 'practice'
        self.hint()
    def hint(self):
        if self.learning.finished:
            self.mode='idle'; self.board.target=set(); self.position=self.song.duration; self.status.setText(tr(f'Hoàn thành · Chính xác {self.learning.accuracy}%')); self.update_position(); return
        self.position = self.learning.groups[self.learning.index][0]
        self.board.target = {
            (string, fret) for string, fret in fingering(self.learning.expected, self.tuning)
            if self.tuning[string] + fret not in self.learning.pressed
        }
        self.status.setText('Gảy theo miếng gảy vàng · ' + self.describe_positions(self.board.target))
        self.update_position()

    def describe_positions(self, points):
        return ' • '.join(
            tr(f'Dây {string}, ngăn {fret} ({self.engine.midi_to_note(self.tuning[string] + fret)})')
            for string, fret in sorted(points, reverse=True)
        )
    def fret_string(self, string, fret):
        if self.mode == 'practice' or (self.mode == 'idle' and self.direct.isChecked()):
            self.play_position(string, fret)
        elif self.mode != 'demo':
            self.board.fretted[string] = fret
            self.board.update()

    def pluck_string(self, string):
        if string not in self.tuning:
            return
        if string in self.board.fretted:
            fret = self.board.fretted[string]
        elif self.mode == 'practice':
            fret = dict(self.board.target).get(string, 0)
        else:
            fret = dict(self.board.chord).get(string, -1 if self.board.chord_name else 0)
        if fret >= 0:
            self.play_position(string, fret)

    def play_position(self,s,f):
        if self.mode in ('demo', 'paused'):
            return
        midi = self.tuning[s] + f
        self.performed_note.emit(midi)
        active = {(string, fret) for string, fret in self.board.active if string != s}
        self.engine.play_string(s, f)
        self.play_input(midi, monitor=False, displayed=active | {(s, f)})
        self.board.vibrate(s, f)
        self.play_flash.start()

    def play_input(self, midi, velocity=85, monitor=True, displayed=None):
        if self.mode in ('demo', 'paused') or not positions(midi, self.tuning):
            return
        if monitor:
            self.engine.play_midi(midi, velocity=velocity)
        self.board.active = displayed if displayed is not None else fingering([midi], self.tuning)
        self.board.update()
        if self.mode=='practice':
            result=self.learning.input_note(midi)
            if result.completed:
                self.board.fretted.clear()
            self.hint()
            if not result.correct:self.status.setText('Chưa đúng · '+self.status.text())
    def clear_flash(self):
        if self.mode not in ('demo', 'paused'):
            self.board.active.clear()
            self.board.update()

    def play_chord(self, ascending=False):
        self.strum_timer.stop()
        self.board.active.clear()
        if self.mode == 'practice':
            chord_frets = dict(self.board.target)
        elif self.board.chord_name:
            chord_frets = dict(self.board.chord)
        else:
            chord_frets = dict.fromkeys(self.tuning, 0)
        frets = chord_frets | self.board.fretted
        self.strum_queue = sorted(frets.items(), reverse=not ascending)
        if not self.strum_queue:
            return
        self.strum_timer.setInterval((14, 30, 110)[self.attack.currentIndex()])
        self.strum_next()
        if self.strum_queue:
            self.strum_timer.start()

    def strum_next(self):
        string, fret = self.strum_queue.pop(0)
        self.play_position(string, fret)
        if not self.strum_queue:
            self.strum_timer.stop()
            self.play_flash.start()
