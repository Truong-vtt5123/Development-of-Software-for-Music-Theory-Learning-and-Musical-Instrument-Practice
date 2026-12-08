
import random
import time

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QMessageBox, QProgressBar
)
from PySide6.QtCore import Qt

from ui.staff_widget import StaffWidget


class NoteTrainerPage(QWidget):
    NOTES = [
        "C4", "D4", "E4", "F4", "G4",
        "A4", "B4", "C5", "D5", "E5",
        "F5", "G5", "A5"
    ]

    def __init__(self, database, username="Student"):
        super().__init__()

        self.database = database
        self.username = username

        self.total_questions = 10
        self.question_number = 0
        self.correct_answers = 0
        self.current_note = None
        self.start_time = None
        self.finished = False

        self.init_ui()
        self.start_training()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(30, 25, 30, 25)
        main_layout.setSpacing(18)

        title = QLabel("Note Trainer")
        title.setStyleSheet(
            "font-size: 28px; font-weight: bold; color: #f1f5f9;"
        )

        subtitle = QLabel(
            "Luyện khả năng nhận biết và đọc tên các nốt nhạc."
        )
        subtitle.setStyleSheet("color: #94a3b8; font-size: 14px;")

        main_layout.addWidget(title)
        main_layout.addWidget(subtitle)

        stats_layout = QHBoxLayout()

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
            stats_layout.addWidget(label)

        main_layout.addLayout(stats_layout)

        self.progress = QProgressBar()
        self.progress.setRange(0, self.total_questions)
        self.progress.setValue(0)
        self.progress.setStyleSheet(
            """
            QProgressBar {
                background: #1e293b;
                border: none;
                border-radius: 5px;
                height: 12px;
                text-align: center;
            }
            QProgressBar::chunk {
                background: #38bdf8;
                border-radius: 5px;
            }
            """
        )
        main_layout.addWidget(self.progress)

        self.staff = StaffWidget()
        self.staff.setMinimumHeight(230)

        staff_frame = QFrame()
        staff_frame.setStyleSheet(
            "background: #ffffff; border-radius: 12px;"
        )

        staff_layout = QVBoxLayout(staff_frame)
        staff_layout.addWidget(self.staff)

        main_layout.addWidget(staff_frame)

        question = QLabel("Nốt nhạc trên khuông là nốt nào?")
        question.setAlignment(Qt.AlignmentFlag.AlignCenter)
        question.setStyleSheet(
            "font-size: 18px; color: #e2e8f0; font-weight: bold;"
        )
        main_layout.addWidget(question)

        self.answers_layout = QHBoxLayout()
        self.answer_buttons = []

        for _ in range(4):
            button = QPushButton()
            button.setMinimumHeight(55)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setStyleSheet(self.button_style())
            button.clicked.connect(
                lambda checked=False, b=button: self.check_answer(b)
            )

            self.answer_buttons.append(button)
            self.answers_layout.addWidget(button)

        main_layout.addLayout(self.answers_layout)

        self.feedback_label = QLabel("")
        self.feedback_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.feedback_label.setStyleSheet(
            "font-size: 16px; font-weight: bold;"
        )
        main_layout.addWidget(self.feedback_label)

        bottom_layout = QHBoxLayout()

        self.next_button = QPushButton("Câu tiếp theo")
        self.next_button.setMinimumHeight(45)
        self.next_button.setStyleSheet(
            """
            QPushButton {
                background: #2563eb;
                color: white;
                border: none;
                border-radius: 8px;
                font-size: 15px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: #1d4ed8;
            }
            QPushButton:disabled {
                background: #475569;
            }
            """
        )
        self.next_button.clicked.connect(self.next_question)
        self.next_button.setEnabled(False)

        self.restart_button = QPushButton("Luyện lại")
        self.restart_button.setMinimumHeight(45)
        self.restart_button.setStyleSheet(
            """
            QPushButton {
                background: #334155;
                color: white;
                border: none;
                border-radius: 8px;
                font-size: 15px;
            }
            QPushButton:hover {
                background: #475569;
            }
            """
        )
        self.restart_button.clicked.connect(self.start_training)

        bottom_layout.addWidget(self.next_button)
        bottom_layout.addWidget(self.restart_button)

        main_layout.addLayout(bottom_layout)
        main_layout.addStretch()

    def button_style(self):
        return """
        QPushButton {
            background: #1e293b;
            color: #f8fafc;
            border: 2px solid #334155;
            border-radius: 9px;
            font-size: 18px;
            font-weight: bold;
        }
        QPushButton:hover {
            background: #334155;
            border: 2px solid #38bdf8;
        }
        QPushButton:disabled {
            background: #334155;
            color: #94a3b8;
        }
        """

    def start_training(self):
        self.question_number = 0
        self.correct_answers = 0
        self.finished = False
        self.start_time = time.time()

        self.next_button.setEnabled(False)
        self.show_question()

    def show_question(self):
        if self.question_number >= self.total_questions:
            self.finish_training()
            return

        self.question_number += 1
        self.current_note = random.choice(self.NOTES)

        self.question_label.setText(
            f"Câu hỏi: {self.question_number}/{self.total_questions}"
        )
        self.score_label.setText(f"Điểm: {self.correct_answers}")
        self.progress.setValue(self.question_number - 1)

        self.staff.set_note(self.current_note)

        wrong_answers = [
            note for note in self.NOTES
            if note != self.current_note
        ]

        choices = random.sample(wrong_answers, 3)
        choices.append(self.current_note)
        random.shuffle(choices)

        for button, answer in zip(self.answer_buttons, choices):
            button.setText(answer)
            button.setEnabled(True)
            button.setStyleSheet(self.button_style())

        self.feedback_label.setText("")
        self.next_button.setEnabled(False)

    def check_answer(self, button):
        if not self.current_note or self.next_button.isEnabled():
            return

        selected = button.text()

        for answer_button in self.answer_buttons:
            answer_button.setEnabled(False)

        if selected == self.current_note:
            self.correct_answers += 1
            self.feedback_label.setText("Chính xác! Bạn đã chọn đúng.")
            self.feedback_label.setStyleSheet(
                "color: #22c55e; font-size: 16px; font-weight: bold;"
            )
            button.setStyleSheet(
                "background: #166534; color: white; border-radius: 9px;"
            )
        else:
            self.feedback_label.setText(
                f"Chưa chính xác! Đáp án đúng là {self.current_note}."
            )
            self.feedback_label.setStyleSheet(
                "color: #f87171; font-size: 16px; font-weight: bold;"
            )

            button.setStyleSheet(
                "background: #991b1b; color: white; border-radius: 9px;"
            )

            for answer_button in self.answer_buttons:
                if answer_button.text() == self.current_note:
                    answer_button.setStyleSheet(
                        "background: #166534; color: white; border-radius: 9px;"
                    )

        self.score_label.setText(f"Điểm: {self.correct_answers}")
        self.next_button.setEnabled(True)

    def next_question(self):
        if self.finished:
            return

        self.show_question()

    def finish_training(self):
        self.finished = True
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
                training_type="Note Trainer",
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
            "Hoàn thành luyện tập",
            f"Bạn đã hoàn thành Note Trainer!\n\n"
            f"Số câu đúng: {self.correct_answers}/"
            f"{self.total_questions}\n"
            f"Tỷ lệ chính xác: {percentage}%\n"
            f"Thời gian: {elapsed} giây"
        )
