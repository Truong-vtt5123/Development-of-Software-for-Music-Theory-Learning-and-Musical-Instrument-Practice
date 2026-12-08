
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QPushButton, QLabel, QStackedWidget, QFrame, QMessageBox, QScrollArea
)
from PySide6.QtCore import Qt, QSignalBlocker, Signal

from ui.language import preferences, tr
from ui.settings_page import SettingsPage
from ui.instrument_studio import InstrumentStudio
from ui.mp3_converter_page import MP3ConverterPage
from ui.dashboard import DashboardPage
from ui.theory_page import TheoryPage
from ui.note_trainer_page import NoteTrainerPage
from ui.rhythm_trainer_page import RhythmTrainerPage
from ui.virtual_piano_page import VirtualPianoPage
from ui.virtual_guitar_page import VirtualGuitarPage
from ui.music_player_page import MusicPlayerPage
from core.instrument_catalog import INSTRUMENTS
from core.guitar_tab_engine import adapt, fingering, positions
from core.song_library import built_in_songs
from core.user_song_library import UserSongLibrary
from ui.performance_page import PerformancePage
from ui.song_library_page import SongLibraryPage


class MainWindow(QMainWindow):
    reload_requested = Signal()

    def __init__(self, database):
        super().__init__()

        self.database = database
        self.username = "Student"
        self.menu_buttons = {}
        self.user_library = UserSongLibrary(database.connection)
        self.built_in = built_in_songs()
        self.external_notes = {}

        self.setWindowTitle("Music Learning Studio")
        self.resize(1350, 850)
        self.setMinimumSize(1100, 700)

        self.init_ui()

    def init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)

        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        sidebar = QFrame()
        sidebar.setFixedWidth(245)
        sidebar.setStyleSheet("background: #0f172a;")

        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(15, 25, 15, 20)
        sidebar_layout.setSpacing(10)

        logo = QLabel("MUSIC LEARNING")
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo.setStyleSheet(
            """
            color: #38bdf8;
            font-size: 19px;
            font-weight: bold;
            padding: 15px 0;
            """
        )
        sidebar_layout.addWidget(logo)

        user_label = QLabel(f"Xin chào, {self.username}")
        user_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        user_label.setStyleSheet(
            "color: #cbd5e1; padding: 10px;"
        )
        sidebar_layout.addWidget(user_label)

        self.menu_scroll = QScrollArea(widgetResizable=True)
        self.menu_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.menu_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.menu_scroll.setStyleSheet("""
            QScrollBar:vertical { background: #0f172a; width: 8px; }
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: #0f172a; }
            QScrollBar::handle:vertical { background: #475569; border-radius: 4px; min-height: 28px; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
        """)
        menu = QWidget()
        menu_layout = QVBoxLayout(menu)
        menu_layout.setContentsMargins(0, 0, 3, 0)
        menu_layout.setSpacing(5)
        self.menu_scroll.setWidget(menu)
        pinned = QVBoxLayout()
        pinned.setSpacing(5)
        sidebar_layout.addLayout(pinned)
        sidebar_layout.addWidget(self.menu_scroll, 1)

        self.stack = QStackedWidget()
        self.stack.setStyleSheet("background: #111827;")

        self.dashboard_page = DashboardPage(self.database)

        self.note_page = NoteTrainerPage(
            self.database,
            username=self.username
        )

        self.rhythm_page = RhythmTrainerPage(
            self.database,
            username=self.username
        )

        self.piano_page = VirtualPianoPage(
            self.database,
            username=self.username
        )
        self.theory_page = TheoryPage(
            self.database,
            username=self.username,
            play_note=self.piano_page.engine.play_midi,
        )

        self.guitar_page = VirtualGuitarPage(
            self.database,
            username=self.username
        )

        self.bass_page = VirtualGuitarPage(self.database, username=self.username, bass_only=True)
        self.music_player_page = MusicPlayerPage(
            self.database,
            username=self.username
        )

        self.converter_page = MP3ConverterPage()
        self.converter_page.open_piano.connect(self.open_converted_midi)
        self.converter_page.open_guitar.connect(self.open_guitar_midi)
        self.piano_page.midi_importer = self.open_converted_midi
        self.guitar_page.midi_importer = self.open_guitar_midi
        self.bass_page.midi_importer = lambda path: self.import_song(path, 10)
        self.library_page = SongLibraryPage(self.user_library, self.open_library_song, self.refresh_library)
        self.instrument_pages = [
            InstrumentStudio(self.database, self.username, self.user_library, profile)
            for profile in INSTRUMENTS
        ]
        self.performance_page = PerformancePage()
        self.performance_page.midi_message.connect(self.on_midi_message)
        self.performance_page.disconnected.connect(self.clear_external_notes)
        self.piano_page.performed_note.connect(self.performance_page.virtual_note)
        self.guitar_page.performed_note.connect(self.performance_page.virtual_note)
        self.bass_page.performed_note.connect(self.performance_page.virtual_note)
        for page in self.instrument_pages:
            page.changed_library.connect(self.refresh_library)
            page.performed_note.connect(self.performance_page.virtual_note)
        self.recording_indicator = QLabel()
        self.recording_indicator.setStyleSheet('color: #b91c1c; font-weight: bold;')
        self.statusBar().addPermanentWidget(self.recording_indicator)
        self.performance_page.recording_changed.connect(self.update_recording_indicator)
        self.refresh_library()

        pages = [
            self.dashboard_page,
            self.theory_page,
            self.note_page,
            self.rhythm_page,
            self.piano_page,
            self.guitar_page,
            self.music_player_page,
            self.converter_page,
            self.library_page,
            self.performance_page,
            self.bass_page,
            *self.instrument_pages,
            SettingsPage(self.change_language),
        ]

        for page in pages:
            self.stack.addWidget(page)

        by_name = {page.instrument.name: self.stack.indexOf(page) for page in self.instrument_pages}
        featured = ('Organ điện tử', 'Violin')
        menu_items = [
            ("⌂  Dashboard", 0),
            ("🎹  Piano Studio", 4),
            ("🎸  Guitar Studio", 5),
            ("♫  Bass Studio", 10),
            *((f"♫  {name}", by_name[name]) for name in featured),
            ("⚙  Cài đặt", self.stack.count() - 1),
            ("♫  Học nhạc lý", 1),
            ("♪  Note Trainer", 2),
            ("♬  Rhythm Trainer", 3),
            ("▶  Music Player", 6),
            ("♫  MP3 to MIDI", 7),
            ("♫  Thư viện bài hát", 8),
            ("●  Thiết bị và ghi âm", 9),
            *((f"♫  {name}", index) for name, index in by_name.items() if name not in featured),
        ]
        self.pinned_pages = {0, 4, 5, 10, self.stack.count() - 1, *(by_name[name] for name in featured)}
        for title, index in menu_items:
            layout = pinned if index in self.pinned_pages else menu_layout
            self.add_menu_button(layout, title, index)
        menu_layout.addStretch()

        version = QLabel(
            "Music Learning Studio\nVersion 1.0"
        )
        version.setAlignment(Qt.AlignmentFlag.AlignCenter)
        version.setStyleSheet(
            "color: #64748b; font-size: 11px; padding: 10px;"
        )

        sidebar_layout.addWidget(version)

        main_layout.addWidget(sidebar)
        main_layout.addWidget(self.stack, 1)

        self.show_page(0)

    def change_language(self, locale):
        if locale == preferences().value('language', 'vi'):
            return
        if self.close():
            preferences().setValue('language', locale)
            preferences().sync()
            self.reload_requested.emit()

    def add_menu_button(self, layout, text, index):
        icon, separator, title = text.partition('  ')
        button = QPushButton(icon + separator + tr(title))
        button.setMinimumHeight(39)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setCheckable(True)

        button.setStyleSheet(
            """
            QPushButton {
                background: transparent;
                color: #cbd5e1;
                border: none;
                border-radius: 8px;
                text-align: left;
                padding-left: 15px;
                font-size: 14px;
            }

            QPushButton:hover {
                background: #1e293b;
                color: white;
            }

            QPushButton:checked {
                background: #2563eb;
                color: white;
                font-weight: bold;
            }
            """
        )

        button.clicked.connect(
            lambda checked=False, i=index: self.show_page(i)
        )

        layout.addWidget(button)
        self.menu_buttons[index] = button

    def show_page(self, index):
        if not 0 <= index < self.stack.count():
            return

        if index != self.stack.currentIndex():
            self.clear_external_notes()
            if self.stack.currentIndex() == 4:
                self.piano_page.stop()
            elif self.stack.currentIndex() in (5, 10):
                self.stack.currentWidget().stop()
        self.stack.setCurrentIndex(index)

        for i, button in self.menu_buttons.items():
            button.setChecked(i == index)
        if index not in self.pinned_pages:
            self.menu_scroll.ensureWidgetVisible(self.menu_buttons[index], 0, 8)

        if index == 0 and hasattr(self.dashboard_page, "load_data"):
            self.dashboard_page.load_data()

        if index == 4:
            self.piano_page.setFocus()
            self.piano_page.piano.setFocus()

    def open_converted_midi(self, path):
        self.import_song(path, 4)

    def open_guitar_midi(self, path):
        self.import_song(path, 5)

    def import_song(self, path, page):
        try:
            validate = None
            if page in (5, 10):
                tuning = self.stack.widget(page).tuning
                validate = lambda song: adapt(song, tuning)
            song_id = self.user_library.add(path, validate)
            self.refresh_library(song_id)
            self.open_library_song(page, song_id)
        except Exception as exc:
            QMessageBox.warning(self, 'Không nhập được MIDI', str(exc))

    def refresh_library(self, selected=None):
        songs = self.user_library.songs()
        self.library_page.refresh(songs, selected)
        piano = [(None, song) for song in self.built_in] + list(songs.items())
        self.replace_songs(self.piano_page, self.piano_page.song_combo, piano, self.piano_page._select_song)
        self.refresh_guitar_songs(songs)
        bass = [(None, song) for song in self.built_in] + list(songs.items())
        self.replace_songs(self.bass_page, self.bass_page.song_box, bass, self.bass_page.select_song)
        for page in self.instrument_pages:
            page.update_library(songs)

    def refresh_guitar_songs(self, songs=None):
        if songs is None:
            songs = self.user_library.songs()
        page = self.guitar_page
        entries = [(None, song) for song in self.built_in]
        entries.extend((song_id, song) for song_id, song in songs.items()
                       if any(positions(event.midi) for event in song.events))
        self.replace_songs(page, page.song_box, entries, page.select_song)

    @staticmethod
    def replace_songs(page, combo, entries, select_song):
        old_index, old_id = combo.currentIndex(), combo.currentData()
        with QSignalBlocker(combo):
            combo.clear()
            page.songs = [song for _, song in entries]
            for song_id, song in entries:
                combo.addItem(song.title, song_id)
            index = combo.findData(old_id) if old_id is not None else max(0, old_index)
            combo.setCurrentIndex(max(0, index))
        select_song(combo.currentIndex())

    def open_library_song(self, page, song_id):
        if page == 4:
            combo = self.piano_page.song_combo
        else:
            combo = self.stack.widget(page).song_box
        index = combo.findData(song_id)
        if index < 0:
            QMessageBox.information(self, 'Guitar', 'Bài này không có nốt trong phạm vi Guitar E2–D6.')
            return
        combo.setCurrentIndex(index)
        if page in (5, 10):
            self.stack.widget(page).learn_button.setChecked(True)
        self.show_page(page)

    def on_midi_message(self, message):
        if message.type not in ('note_on', 'note_off'):
            return
        key = (message.channel, message.note)
        current = self.stack.currentIndex()
        page = self.stack.currentWidget()
        if message.type == 'note_off':
            self.external_notes.pop(key, None)
            if message.note not in self.external_notes.values() and current == 4:
                self.piano_page._release_highlight(message.note)
        else:
            self.external_notes[key] = message.note
            monitor = self.performance_page.monitor.isChecked()
            if current == 4 and 21 <= message.note <= 108:
                self.piano_page.piano.active_midi.add(message.note)
                self.piano_page.piano.update()
                self.piano_page._user_note(message.note, message.velocity, external=True, monitor=monitor)
            elif isinstance(page, VirtualGuitarPage):
                page.play_input(message.note, message.velocity, monitor)
            elif isinstance(page, InstrumentStudio):
                page.play_input(message.note, message.velocity, external=True, monitor=monitor)
            elif monitor:
                self.piano_page.engine.play_midi(message.note, velocity=message.velocity)
        if isinstance(page, VirtualGuitarPage) and page.mode not in ('demo', 'paused'):
            page.board.active = fingering(self.external_notes.values(), page.tuning)
            page.board.update()

    def clear_external_notes(self):
        for note in set(self.external_notes.values()):
            self.piano_page._release_highlight(note)
        page = self.stack.currentWidget()
        if self.external_notes and isinstance(page, VirtualGuitarPage) and page.mode != 'demo':
            page.board.active.clear()
            page.board.update()
        self.external_notes.clear()

    def update_recording_indicator(self):
        active = []
        if self.performance_page.recording_active:
            active.append('MIDI')
        if self.performance_page.capture.source is not None:
            active.append('WAV')
        self.recording_indicator.setText('● Đang ghi ' + ' + '.join(active) if active else '')

    def closeEvent(self, event):
        if self.converter_page.busy() or not self.performance_page.can_close():
            event.ignore()
            return
        # Dừng các module âm thanh trước khi đóng mixer.
        self.performance_page.shutdown()
        self.piano_page.stop()
        self.guitar_page.stop()
        self.music_player_page.close_engines()
        for page in self.instrument_pages:
            page.shutdown()
        self.bass_page.stop()
        self.bass_page.engine.close()
        self.guitar_page.engine.close()
        self.piano_page.engine.close()

        event.accept()
