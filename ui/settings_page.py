from PySide6.QtWidgets import QComboBox, QLabel, QPushButton, QVBoxLayout, QWidget

from ui.language import language, preferences, tr


class SettingsPage(QWidget):
    def __init__(self, restart):
        super().__init__()
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        self.setStyleSheet("""
            QLabel { color: #e3edf9; }
            QPushButton, QComboBox { padding: 8px; color: white; background: #294461; }
        """)
        root.addWidget(QLabel(tr('Cài đặt'), styleSheet='font-size: 23px; font-weight: 700;'))
        root.addWidget(QLabel(tr('Ngôn ngữ giao diện')))
        self.languages = QComboBox()
        self.languages.addItem('Tiếng Việt', 'vi')
        self.languages.addItem('English', 'en')
        self.languages.setCurrentIndex(self.languages.findData(language()))
        root.addWidget(self.languages)
        apply = QPushButton(tr('Áp dụng và mở lại'))
        apply.clicked.connect(lambda: restart(self.languages.currentData()))
        root.addWidget(apply)
        root.addStretch()
