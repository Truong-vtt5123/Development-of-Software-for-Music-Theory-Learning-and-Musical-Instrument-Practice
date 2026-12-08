
import random
import time

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QMessageBox, QProgressBar
)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QApplication


class RhythmTrainerPage(QWidget):

    NOTE_TYPES = [
        ("𝅝", 4, "Nốt tròn"),
        ("𝅗𝅥", 2, "Nốt trắng"),
        ("♩", 1, "Nốt đen"),
        ("♪", 0.5, "Nốt móc đơn"),
    ]

    def __init__(self, database, username="Student"):
        super().__init__()

        self.database = database
        self.username = username

        self.total_questions = 10
        self.question_number = 0
        self.correct_answers = 0
        self.current_pattern = []
        self.current_total = 0
        self.start_time = None
        self.finished = False

        self.beat_timer = QTimer(self)
        self.beat_timer.timeout.connect(self.play_beat)
        self.beat_count = 0

        self.init_ui()
        self.start_training()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 25, 30, 25)
        layout.setSpacing(18)

        title = QLabel("Rhythm Trainer")
        title.setStyleSheet(
            "font-size: 28px; font-weight: bold; color: #f1f5f9;"
        )

        subtitle = QLabel(
            "Luyện khả năng nhận biết trường độ và tính số phách."
        )
        subtitle.setStyleSheet("color: #94a3b8; font-size: 14px;")

        layout.addWidget(title)
        layout.addWidget(subtitle)

        stats = QHBoxLayout()

        self.question_label = QLabel("Câu hỏi: 0/10")
        self.score_label = QLabel("Điểm: 0")

        for label in [self.question_label, self.score_label]:
            label.setStyleSheet(
                """
                background: #1e293b;
                color: white;
                padding: 14px;
                border-radius: 8px;
                font-size: 15px;
                font-weight: bold;
                """
            )
            stats.addWidget(label)

        layout.addLayout(stats)

        self.progress = QProgressBar()
        self.progress.setRange(0, self.total_questions)
        self.progress.setValue(0)
        layout.addWidget(self.progress)

        self.pattern_frame = QFrame()
        self.pattern_frame.setMinimumHeight(180)
        self.pattern_frame.setStyleSheet(
            "background: white; border-radius: 12px;"
        )

        self.pattern_layout = QHBoxLayout(self.pattern_frame)
        self.pattern_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout.addWidget(self.pattern_frame)

        self.instruction_label = QLabel(
            "Hãy tính tổng số phách của mẫu tiết tấu."
        )
        self.instruction_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.instruction_label.setStyleSheet(
            "font-size: 18px; color: #e2e8f0; font-weight: bold;"
        )
        layout.addWidget(self.instruction_label)

        self.answer_layout = QHBoxLayout()
        self.answer_buttons = []

        for value in [2, 3, 4, 5]:
            button = QPushButton(f"{value} phách")
            button.setMinimumHeight(55)
            button.setStyleSheet(self.button_style())
            button.clicked.connect(
                lambda checked=False, b=button: self.check_answer(b)
            )
            self.answer_buttons.append(button)
            self.answer_layout.addWidget(button)

        layout.addLayout(self.answer_layout)

        self.feedback_label = QLabel("")
        self.feedback_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.feedback_label.setStyleSheet(
            "font-size: 16px; font-weight: bold;"
        )
        layout.addWidget(self.feedback_label)

        controls = QHBoxLayout()

        self.play_button = QPushButton("▶ Phát nhịp")
        self.play_button.setMinimumHeight(45)
        self.play_button.clicked.connect(self.start_metronome)
        self.play_button.setStyleSheet(
            "background: #0f766e; color: white; border-radius: 8px;"
        )

        self.stop_button = QPushButton("■ Dừng")
        self.stop_button.setMinimumHeight(45)
        self.stop_button.clicked.connect(self.stop_metronome)
        self.stop_button.setStyleSheet(
            "background: #475569; color: white; border-radius: 8px;"
        )

        self.next_button = QPushButton("Câu tiếp theo")
        self.next_button.setMinimumHeight(45)
        self.next_button.clicked.connect(self.next_question)
        self.next_button.setEnabled(False)
        self.next_button.setStyleSheet(
            "background: #2563eb; color: white; border-radius: 8px;"
        )

        self.restart_button = QPushButton("Luyện lại")
        self.restart_button.setMinimumHeight(45)
        self.restart_button.clicked.connect(self.start_training)
        self.restart_button.setStyleSheet(
            "background: #334155; color: white; border-radius: 8px;"
        )

        controls.addWidget(self.play_button)
        controls.addWidget(self.stop_button)
        controls.addWidget(self.next_button)
        controls.addWidget(self.restart_button)

        layout.addLayout(controls)
        layout.addStretch()

    def button_style(self):
        return """
        QPushButton {
            background: #1e293b;
            color: white;
            border: 2px solid #334155;
            border-radius: 9px;
            font-size: 16px;
            font-weight: bold;
        }
        QPushButton:hover {
            background: #334155;
            border-color: #38bdf8;
        }
        QPushButton:disabled {
            background: #334155;
            color: #94a3b8;
        }
        """

    def start_training(self):
        self.stop_metronome()

        self.question_number = 0
        self.correct_answers = 0
        self.finished = False
        self.start_time = time.time()

        self.next_button.setEnabled(False)
        self.show_question()

    def show_question(self):
        self.stop_metronome()

        if self.question_number >= self.total_questions:
            self.finish_training()
            return

        self.question_number += 1

        # Chọn mẫu tiết tấu có tổng số phách nguyên từ 2 đến 5.
        valid_patterns = []

        for _ in range(100):
            pattern = random.choices(
                self.NOTE_TYPES,
                k=random.randint(2, 5)
            )
            total = sum(note[1] for note in pattern)

            if total in [2, 3, 4, 5]:
                valid_patterns.append((pattern, total))

        self.current_pattern, self.current_total = random.choice(
            valid_patterns
        )

        self.question_label.setText(
            f"Câu hỏi: {self.question_number}/{self.total_questions}"
        )
        self.score_label.setText(f"Điểm: {self.correct_answers}")
        self.progress.setValue(self.question_number - 1)

        self.clear_pattern()

        for symbol, duration, name in self.current_pattern:
            note_label = QLabel(symbol)
            note_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            note_label.setStyleSheet(
                "color: #111827; font-size: 48px; font-weight: bold;"
            )
            self.pattern_layout.addWidget(note_label)

        for button in self.answer_buttons:
            button.setEnabled(True)
            button.setStyleSheet(self.button_style())

        self.feedback_label.setText("")
        self.next_button.setEnabled(False)

    def clear_pattern(self):
        while self.pattern_layout.count():
            item = self.pattern_layout.takeAt(0)
            widget = item.widget()

            if widget:
                widget.deleteLater()

    def check_answer(self, button):
        if self.next_button.isEnabled():
            return

        try:
            selected = float(button.text().split()[0])
        except ValueError:
            return

        self.stop_metronome()

        for answer_button in self.answer_buttons:
            answer_button.setEnabled(False)

        if selected == self.current_total:
            self.correct_answers += 1
            self.feedback_label.setText("Chính xác! Bạn đã tính đúng.")
            self.feedback_label.setStyleSheet(
                "color: #22c55e; font-size: 16px; font-weight: bold;"
            )
            button.setStyleSheet(
                "background: #166534; color: white; border-radius: 9px;"
            )
        else:
            self.feedback_label.setText(
                f"Chưa chính xác! Tổng đúng là {self.current_total} phách."
            )
            self.feedback_label.setStyleSheet(
                "color: #f87171; font-size: 16px; font-weight: bold;"
            )
            button.setStyleSheet(
                "background: #991b1b; color: white; border-radius: 9px;"
            )

            for answer_button in self.answer_buttons:
                if answer_button.text().startswith(
                    str(self.current_total) + " "
                ):
                    answer_button.setStyleSheet(
                        "background: #166534; color: white; border-radius: 9px;"
                    )

        self.score_label.setText(f"Điểm: {self.correct_answers}")
        self.next_button.setEnabled(True)

    def next_question(self):
        if not self.finished:
            self.show_question()

    def start_metronome(self):
        self.beat_count = 0
        self.play_beat()
        self.beat_timer.start(600)

    def play_beat(self):
        self.beat_count += 1
        QApplication.beep()

        if self.beat_count >= 8:
            self.stop_metronome()

    def stop_metronome(self):
        self.beat_timer.stop()
        self.beat_count = 0

    def finish_training(self):
        self.finished = True
        self.stop_metronome()
        self.progress.setValue(self.total_questions)

        elapsed = int(time.time() - self.start_time)
        percentage = round(
            self.correct_answers / self.total_questions * 100
        )

        self.question_label.setText("Đã hoàn thành")
        self.feedback_label.setText(
            f"Kết quả: {self.correct_answers}/{self.total_questions} "
            f"({percentage}%)"
        )

        self.next_button.setEnabled(False)

        for button in self.answer_buttons:
            button.setEnabled(False)

        try:
            self.database.save_training_result(
                username=self.username,
                training_type="Rhythm Trainer",
                correct=self.correct_answers,
                total=self.total_questions,
                duration_seconds=elapsed
            )
        except Exception as error:
            QMessageBox.warning(
                self,
                "Lỗi lưu kết quả",
                f"Không thể lưu kết quả:\n{error}"
            )

        QMessageBox.information(
            self,
            "Hoàn thành luyện tiết tấu",
            f"Bạn đã hoàn thành Rhythm Trainer!\n\n"
            f"Số câu đúng: {self.correct_answers}/"
            f"{self.total_questions}\n"
            f"Tỷ lệ chính xác: {percentage}%\n"
            f"Thời gian: {elapsed} giây"
        )
