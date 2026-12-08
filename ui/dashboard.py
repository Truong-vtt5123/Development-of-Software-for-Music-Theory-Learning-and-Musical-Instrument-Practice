from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QFrame, QPushButton,
    QGridLayout, QTableWidget,
    QTableWidgetItem, QHeaderView
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont


class StatCard(QFrame):

    def __init__(self, title, value, subtitle, icon, color):
        super().__init__()

        self.setObjectName("statCard")
        self.setStyleSheet("""
            QFrame#statCard {
                background-color: #1C202B;
                border: 1px solid #292E3B;
                border-radius: 14px;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(12)

        top = QHBoxLayout()

        title_label = QLabel(title)
        title_label.setStyleSheet(
            "color: #9298A8; font-size: 13px;"
        )

        icon_label = QLabel(icon)
        icon_label.setStyleSheet(
            f"color: {color}; font-size: 23px;"
        )

        top.addWidget(title_label)
        top.addStretch()
        top.addWidget(icon_label)

        value_label = QLabel(str(value))
        value_label.setStyleSheet("""
            color: #FFFFFF;
            font-size: 30px;
            font-weight: bold;
        """)

        subtitle_label = QLabel(subtitle)
        subtitle_label.setStyleSheet(
            "color: #9298A8; font-size: 12px;"
        )

        layout.addLayout(top)
        layout.addWidget(value_label)
        layout.addWidget(subtitle_label)


class DashboardPage(QWidget):

    def __init__(self, database):
        super().__init__()

        self.database = database

        self.init_ui()

    def init_ui(self):

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(30, 25, 30, 25)
        main_layout.setSpacing(22)

        # Header
        header = QHBoxLayout()

        title = QLabel("Welcome back, Student!")
        title.setStyleSheet("""
            color: white;
            font-size: 27px;
            font-weight: bold;
        """)

        description = QLabel(
            "Continue your musical journey today."
        )

        description.setStyleSheet(
            "color: #9298A8; font-size: 13px;"
        )

        header_left = QVBoxLayout()
        header_left.addWidget(title)
        header_left.addWidget(description)

        header.addLayout(header_left)
        header.addStretch()

        main_layout.addLayout(header)

        # Statistics
        stats = self.database.get_dashboard_stats()

        stats_layout = QGridLayout()
        stats_layout.setSpacing(16)

        cards = [
            StatCard(
                "Total Lessons",
                stats["total_lessons"],
                "Available lessons",
                "♫",
                "#8B7CFF"
            ),

            StatCard(
                "Practice Time",
                f'{stats["practice_time"]} min',
                "Total learning time",
                "◷",
                "#35C9A5"
            ),

            StatCard(
                "Quiz Completed",
                stats["total_quizzes"],
                "Completed quizzes",
                "✓",
                "#F2B85B"
            ),

            StatCard(
                "Average Score",
                f'{stats["average_score"]}%',
                "Your average result",
                "★",
                "#F078A8"
            )
        ]

        for index, card in enumerate(cards):
            stats_layout.addWidget(
                card,
                0,
                index
            )

        main_layout.addLayout(stats_layout)

        # Quick access
        quick_title = QLabel("Quick Practice")

        quick_title.setStyleSheet("""
            color: white;
            font-size: 20px;
            font-weight: bold;
        """)

        main_layout.addWidget(quick_title)

        quick_layout = QHBoxLayout()
        quick_layout.setSpacing(15)

        quick_items = [
            ("♫", "Music Theory", "Learn music basics"),
            ("♪", "Note Trainer", "Practice reading notes"),
            ("⌁", "Piano Practice", "Play virtual piano"),
            ("◉", "Ear Training", "Improve your hearing")
        ]

        self.quick_buttons = []

        for icon, name, description in quick_items:

            button = QPushButton(
                f"{icon}\n\n{name}\n{description}"
            )

            button.setCursor(Qt.CursorShape.PointingHandCursor)

            button.setMinimumHeight(125)

            button.setStyleSheet("""
                QPushButton {
                    background-color: #1C202B;
                    border: 1px solid #292E3B;
                    border-radius: 12px;
                    color: white;
                    font-size: 14px;
                    text-align: left;
                    padding: 15px;
                }

                QPushButton:hover {
                    background-color: #29263F;
                    border: 1px solid #8B7CFF;
                }
            """)

            quick_layout.addWidget(button)
            self.quick_buttons.append(button)

        main_layout.addLayout(quick_layout)

        # Recent activities
        activity_title = QLabel("Recent Activities")

        activity_title.setStyleSheet("""
            color: white;
            font-size: 20px;
            font-weight: bold;
        """)

        main_layout.addWidget(activity_title)

        self.activity_table = QTableWidget()

        self.activity_table.setColumnCount(4)

        self.activity_table.setHorizontalHeaderLabels([
            "Activity",
            "Duration (min)",
            "Accuracy",
            "Date"
        ])

        self.activity_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        self.activity_table.verticalHeader().setVisible(False)

        self.activity_table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )

        self.activity_table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )

        self.activity_table.setStyleSheet("""
            QTableWidget {
                background-color: #1C202B;
                color: white;
                border: 1px solid #292E3B;
                border-radius: 10px;
                gridline-color: #292E3B;
            }

            QHeaderView::section {
                background-color: #252A37;
                color: #A9ADBD;
                padding: 12px;
                border: none;
                font-weight: bold;
            }

            QTableWidget::item {
                padding: 10px;
            }

            QTableWidget::item:selected {
                background-color: #383253;
            }
        """)

        self.load_activities()

        main_layout.addWidget(self.activity_table)

        main_layout.addStretch()

    def load_activities(self):

        activities = self.database.get_recent_activities()

        self.activity_table.setRowCount(len(activities))

        for row, activity in enumerate(activities):

            values = [
                activity["activity"],
                str(activity["duration"]),
                f'{activity["accuracy"]}%',
                activity["created_at"]
            ]

            for column, value in enumerate(values):

                item = QTableWidgetItem(value)

                item.setTextAlignment(
                    Qt.AlignmentFlag.AlignCenter
                )

                self.activity_table.setItem(
                    row,
                    column,
                    item
                )