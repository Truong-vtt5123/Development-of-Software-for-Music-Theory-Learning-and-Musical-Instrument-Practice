from PySide6.QtWidgets import QComboBox, QDialog, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from core.theory_drills import DrillSession, build_exercises


class TheoryDrillDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle('Luyện nhanh nhạc lý')
        self.setMinimumWidth(470)
        self.session = None
        self.question = None
        self.answered = 0
        self.correct = 0

        root = QVBoxLayout(self)
        controls = QHBoxLayout()
        self.category = QComboBox()
        self.category.addItems(build_exercises())
        start = QPushButton('Bắt đầu lại')
        start.clicked.connect(self.start)
        controls.addWidget(self.category, 1)
        controls.addWidget(start)
        root.addLayout(controls)
        self.score = QLabel()
        self.prompt = QLabel(wordWrap=True)
        self.feedback = QLabel(wordWrap=True)
        root.addWidget(self.score)
        root.addWidget(self.prompt)
        self.choices = []
        for i in range(3):
            option = QPushButton()
            option.clicked.connect(lambda _, index=i: self.choose(index))
            self.choices.append(option)
            root.addWidget(option)
        root.addWidget(self.feedback)
        self.continue_button = QPushButton('Câu tiếp theo')
        self.continue_button.clicked.connect(self.advance)
        root.addWidget(self.continue_button)
        self.category.currentTextChanged.connect(self.start)
        self.start()

    def start(self):
        self.session = DrillSession(self.category.currentText())
        self.correct = 0
        self.answered = 0
        self.advance()

    def advance(self):
        self.question = self.session.next_question()
        self.continue_button.setEnabled(False)
        if self.question is None:
            self.prompt.setText('Đã hoàn thành lượt luyện.')
            self.feedback.clear()
            for button in self.choices:
                button.hide()
            return
        self.prompt.setText(self.question.prompt)
        self.feedback.clear()
        for button, choice in zip(self.choices, self.question.choices):
            button.setText(choice)
            button.setEnabled(True)
            button.show()
        self.update_score()

    def choose(self, index):
        right = self.question.choices[index] == self.question.answer
        self.correct += int(right)
        self.answered += 1
        self.feedback.setText(('Đúng. ' if right else 'Chưa đúng. ') + self.question.explanation)
        for button in self.choices:
            button.setEnabled(False)
        self.continue_button.setEnabled(True)
        self.update_score()

    def update_score(self):
        self.score.setText(f'Đúng {self.correct}/{self.answered} câu đã trả lời · {self.session.total} câu trong lượt')
