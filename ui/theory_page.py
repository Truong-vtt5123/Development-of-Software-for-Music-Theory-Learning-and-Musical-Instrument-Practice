from html import escape
import unicodedata

from PySide6.QtCore import QSignalBlocker, Qt, QTimer
from PySide6.QtWidgets import (
    QButtonGroup, QComboBox, QFrame, QHBoxLayout, QLabel, QLineEdit, QListWidget,
    QListWidgetItem, QProgressBar, QPushButton, QRadioButton, QScrollArea,
    QVBoxLayout, QWidget,
)

from core.curriculum import LESSONS, REFERENCES, UNITS
from core.song_library import NoteEvent, Song
from ui.sheet_music_widget import SheetMusicWidget
from ui.staff_widget import StaffWidget
from ui.theory_drill_dialog import TheoryDrillDialog


def search_text(value):
    folded = unicodedata.normalize('NFD', value.casefold().replace('đ', 'd'))
    return ''.join(letter for letter in folded if not unicodedata.combining(letter))


class TheoryPage(QWidget):
    SECONDS_PER_BEAT = .45

    def __init__(self, database, username='Student', play_note=None):
        super().__init__()
        self.database = database
        self.username = username
        self.play_note = play_note
        self.lessons = {lesson.id: lesson for lesson in LESSONS}
        self.lesson = None
        self.step = 0
        self.position = 0.
        self.timer = QTimer(self, singleShot=True)
        self.timer.timeout.connect(self.play_step)

        self.setObjectName('TheoryPage')
        self.setStyleSheet('''
            QWidget#TheoryPage, QWidget#lessonBody { background: #101827; }
            QLabel, QRadioButton { color: #e2e8f0; }
            QLineEdit, QComboBox, QListWidget {
                background: #172337; color: #f1f5f9; border: 1px solid #344760;
                border-radius: 6px; padding: 7px;
            }
            QListWidget::item { padding: 8px 4px; }
            QListWidget::item:selected { background: #254984; color: white; }
            QPushButton { color: #f1f5f9; background: #253752; border: 1px solid #496284;
                padding: 7px 10px; border-radius: 5px; }
            QPushButton:hover { background: #315787; }
            QPushButton:disabled { color: #94a3b8; border-color: #344760; }
            QPushButton#complete { background: #285ac6; }
            QPushButton#complete:disabled { background: #253752; }
            QProgressBar { color: white; background: #253752; border: 0; text-align: center; }
            QProgressBar::chunk { background: #315fb6; }
        ''')
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 14, 18, 14)
        header = QHBoxLayout()
        heading = self.label('Học nhạc lý', size=26)
        header.addWidget(heading, 1)
        self.progress_label = self.label('')
        header.addWidget(self.progress_label)
        drill = QPushButton('Luyện nhanh…')
        drill.clicked.connect(self.open_drill)
        header.addWidget(drill)
        root.addLayout(header)

        panels = QHBoxLayout()
        root.addLayout(panels, 1)
        contents = QVBoxLayout()
        panels.addLayout(contents, 1)
        self.search = QLineEdit(placeholderText='Tìm bài hoặc thuật ngữ…')
        self.search.textChanged.connect(self.refresh_list)
        contents.addWidget(self.search)
        self.unit = QComboBox()
        self.unit.addItem('Tất cả học phần', None)
        for index, title in enumerate(UNITS):
            self.unit.addItem(title, index)
        self.unit.currentIndexChanged.connect(self.refresh_list)
        contents.addWidget(self.unit)
        self.list = QListWidget()
        self.list.currentItemChanged.connect(self.select_item)
        self.list.setMinimumWidth(220)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        contents.addWidget(self.list, 1)
        self.progress = QProgressBar()
        self.progress.setRange(0, len(LESSONS))
        self.progress.setFormat('%v / %m bài')
        contents.addWidget(self.progress)

        self.scroll = QScrollArea(widgetResizable=True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        panels.addWidget(self.scroll, 3)
        body = QWidget(objectName='lessonBody')
        self.scroll.setWidget(body)
        page = QVBoxLayout(body)
        page.setContentsMargins(12, 3, 12, 12)

        self.title = self.label('', size=23)
        self.meta = self.label('')
        self.meta.setStyleSheet('color: #a5c9ff;')
        self.concept = self.label('')
        self.example = self.label('')
        self.practice = self.label('')
        page.addWidget(self.title)
        page.addWidget(self.meta)
        page.addWidget(self.concept)
        page.addWidget(self.example)
        media = QHBoxLayout()
        self.audio = QPushButton('Nghe ví dụ')
        self.audio.clicked.connect(self.toggle_example)
        self.show_notes = QPushButton('Xem sơ đồ cao độ')
        self.show_notes.setCheckable(True)
        self.show_notes.toggled.connect(self.show_example_notes)
        media.addWidget(self.audio)
        media.addWidget(self.show_notes)
        media.addStretch()
        page.addLayout(media)
        self.score = SheetMusicWidget()
        self.score.hide()
        page.addWidget(self.score)
        self.staff = StaffWidget('G4')
        self.staff.hide()
        page.addWidget(self.staff)
        page.addWidget(self.practice)

        self.quiz = QWidget()
        quiz_form = QVBoxLayout(self.quiz)
        quiz_form.setContentsMargins(0, 4, 0, 0)
        quiz_form.addWidget(self.label('Tự kiểm tra', size=17))
        self.question = self.label('')
        quiz_form.addWidget(self.question)
        self.answers = QButtonGroup(self)
        self.options = []
        for index in range(3):
            option = QRadioButton()
            self.answers.addButton(option, index)
            self.options.append(option)
            quiz_form.addWidget(option)
        self.check = QPushButton('Kiểm tra đáp án')
        self.check.setEnabled(False)
        self.answers.idClicked.connect(lambda _: self.check.setEnabled(True))
        self.check.clicked.connect(self.check_answer)
        quiz_form.addWidget(self.check)
        self.feedback = self.label('')
        quiz_form.addWidget(self.feedback)
        page.addWidget(self.quiz)

        navigation = QHBoxLayout()
        self.previous = QPushButton('← Bài trước')
        self.previous.clicked.connect(lambda: self.move_lesson(-1))
        self.next = QPushButton('Bài tiếp →')
        self.next.clicked.connect(lambda: self.move_lesson(1))
        self.complete = QPushButton('Đánh dấu đã học', objectName='complete')
        self.complete.clicked.connect(self.mark_completed)
        navigation.addWidget(self.previous)
        navigation.addStretch()
        navigation.addWidget(self.complete)
        navigation.addWidget(self.next)
        page.addLayout(navigation)

        sources = QLabel('Đọc thêm · ' + ' · '.join(
            f'<a style="color:#9cc7ff" href="{escape(url)}">{escape(title)}</a>'
            for title, url in REFERENCES
        ))
        sources.setWordWrap(True)
        sources.setOpenExternalLinks(True)
        page.addWidget(sources)
        page.addStretch()
        self.refresh_list()

    @staticmethod
    def label(text, size=None):
        label = QLabel(text)
        label.setTextFormat(Qt.TextFormat.PlainText)
        label.setWordWrap(True)
        if size:
            label.setStyleSheet(f'font-size: {size}px; font-weight: bold;')
        return label

    def refresh_list(self):
        current_id = self.lesson.id if self.lesson and self.sender() is not self.search else None
        completed = self.database.get_completed_lesson_ids(self.username)
        terms = search_text(self.search.text()).split()
        unit = self.unit.currentData()
        matches = []
        for lesson in LESSONS:
            if unit is not None and unit != lesson.unit:
                continue
            searchable = search_text(' '.join((lesson.title, lesson.concept, lesson.example, lesson.category)))
            if all(term in searchable for term in terms):
                matches.append(lesson)
        if terms:
            phrase = ' '.join(terms)
            matches.sort(key=lambda lesson: phrase not in search_text(lesson.title))
        row = 0
        with QSignalBlocker(self.list):
            self.list.clear()
            for lesson in matches:
                if lesson.id == current_id:
                    row = self.list.count()
                prefix = '✓  ' if lesson.id in completed else ''
                item = QListWidgetItem(prefix + lesson.title)
                item.setToolTip(lesson.title)
                item.setData(Qt.ItemDataRole.UserRole, lesson.id)
                self.list.addItem(item)
            self.list.setCurrentRow(row if self.list.count() else -1)
        self.select_item(self.list.currentItem())
        count = len(completed.intersection(self.lessons))
        self.progress.setValue(count)
        self.progress_label.setText(f'{count}/{len(LESSONS)} bài đã học')

    def select_item(self, item, _previous=None):
        new_lesson = self.lessons[item.data(Qt.ItemDataRole.UserRole)] if item else None
        if new_lesson != self.lesson or not new_lesson:
            self.lesson = new_lesson
            self.stop_example()
            self.show_lesson()
        self.update_navigation()

    def show_lesson(self):
        lesson = self.lesson
        self.title.setText(lesson.title if lesson else 'Không tìm thấy bài học')
        self.meta.setText(f'{lesson.category}  ·  {lesson.level}' if lesson else '')
        self.concept.setText(lesson.concept if lesson else 'Thử từ khóa khác hoặc chọn tất cả học phần.')
        self.example.setText('Ví dụ\n' + lesson.example if lesson else '')
        self.practice.setText('Thực hành\n' + lesson.practice if lesson else '')
        self.quiz.setVisible(lesson is not None)
        self.audio.setVisible(lesson is not None)
        self.audio.setEnabled(self.play_note is not None)
        self.show_notes.setVisible(lesson is not None)
        self.show_notes.setChecked(False)
        self.show_example_notes(False)
        self.feedback.clear()
        with QSignalBlocker(self.answers):
            self.answers.setExclusive(False)
            for index, button in enumerate(self.options):
                button.setChecked(False)
                if lesson:
                    button.setText(lesson.options[index])
            self.answers.setExclusive(True)
        self.check.setEnabled(False)
        if lesson:
            self.question.setText(lesson.question)
            self.score.set_song(self.example_song())
        self.scroll.verticalScrollBar().setValue(0)

    def example_song(self):
        events = []
        start = 0.
        for index, entry in enumerate(self.lesson.notes):
            duration = self.beat_duration(index)
            notes = (entry,) if isinstance(entry, int) else entry
            events.extend(NoteEvent(start, duration, midi) for midi in notes)
            start += duration
        return Song(self.lesson.title, events, bpm=60 / self.SECONDS_PER_BEAT)

    def beat_duration(self, index):
        beats = self.lesson.beats[index] if self.lesson.beats else 1
        return self.SECONDS_PER_BEAT * beats

    def show_example_notes(self, show):
        is_clef = self.lesson is not None and self.lesson.id == 2
        self.staff.setVisible(show and is_clef)
        self.score.setVisible(show and not is_clef)
        self.show_notes.setText('Ẩn minh họa' if show else 'Xem minh họa')

    def toggle_example(self):
        if self.timer.isActive():
            self.stop_example()
            return
        self.step = 0
        self.position = 0.
        self.audio.setText('Dừng ví dụ')
        self.play_step()

    def play_step(self):
        if not self.lesson or self.step >= len(self.lesson.notes):
            self.stop_example()
            return
        entry = self.lesson.notes[self.step]
        notes = (entry,) if isinstance(entry, int) else entry
        duration = self.beat_duration(self.step)
        for note in notes:
            self.play_note(note, duration * .85)
        self.score.set_position(self.position)
        self.position += duration
        self.step += 1
        self.timer.start(round(duration * 1000))

    def stop_example(self):
        self.timer.stop()
        self.score.set_position(0.)
        self.audio.setText('Nghe ví dụ')

    def hideEvent(self, event):
        self.stop_example()
        super().hideEvent(event)

    def check_answer(self):
        selected = self.answers.checkedId()
        if self.lesson is not None and selected >= 0:
            prefix = 'Đúng. ' if selected == self.lesson.correct else 'Chưa đúng. '
            self.feedback.setText(prefix + self.lesson.feedback)

    def update_navigation(self):
        row = self.list.currentRow()
        self.previous.setEnabled(row > 0)
        self.next.setEnabled(0 <= row < self.list.count() - 1)
        done = self.lesson is not None and self.database.is_lesson_completed(self.username, self.lesson.id)
        self.complete.setEnabled(self.lesson is not None and not done)
        self.complete.setText('✓ Đã học' if done else 'Đánh dấu đã học')

    def move_lesson(self, delta):
        self.list.setCurrentRow(self.list.currentRow() + delta)

    def mark_completed(self):
        if self.lesson is not None:
            self.database.complete_lesson(self.username, self.lesson.id)
            self.refresh_list()

    def open_drill(self):
        self.stop_example()
        dialog = TheoryDrillDialog(self)
        dialog.exec()
        dialog.deleteLater()
