from PySide6.QtWidgets import QWidget
from PySide6.QtGui import (
    QPainter,
    QPen,
    QBrush,
    QColor,
    QFont
)
from PySide6.QtCore import Qt


class StaffWidget(QWidget):

    # Diatonic position relative to E4
    NOTE_POSITIONS = {
        "C4": -2,
        "D4": -1,
        "E4": 0,
        "F4": 1,
        "G4": 2,
        "A4": 3,
        "B4": 4,
        "C5": 5,
        "D5": 6,
        "E5": 7,
        "F5": 8,
        "G5": 9,
        "A5": 10
    }

    def __init__(self, note="C4", parent=None):
        super().__init__(parent)

        self.note = note

        self.setMinimumHeight(210)
        self.setMaximumHeight(230)

        self.setStyleSheet("""
            background-color: #202431;
            border-radius: 12px;
        """)

    def set_note(self, note):

        if note in self.NOTE_POSITIONS:
            self.note = note
            self.update()

    def paintEvent(self, event):

        painter = QPainter(self)

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        painter.fillRect(
            self.rect(),
            QColor("#202431")
        )

        width = self.width()

        center_x = width // 2

        top_y = 48
        spacing = 18
        bottom_y = top_y + spacing * 4

        # Staff lines
        pen = QPen(QColor("#AAB1C0"), 1.5)

        painter.setPen(pen)

        for i in range(5):

            y = top_y + i * spacing

            painter.drawLine(
                75,
                y,
                width - 45,
                y
            )

        # Treble clef
        painter.setPen(QColor("#A99BFF"))

        painter.setFont(
            QFont("Segoe UI Symbol", 58)
        )

        painter.drawText(
            82,
            top_y + 86,
            "𝄞"
        )

        # Note position
        position = self.NOTE_POSITIONS[self.note]

        note_y = bottom_y - position * (spacing // 2)

        # Ledger lines
        painter.setPen(
            QPen(QColor("#AAB1C0"), 1.5)
        )

        if position < 0:

            for p in range(-2, position - 1, -2):

                ledger_y = bottom_y - p * (spacing // 2)

                painter.drawLine(
                    center_x - 22,
                    ledger_y,
                    center_x + 22,
                    ledger_y
                )

        if position > 8:

            for p in range(10, position + 1, 2):

                ledger_y = bottom_y - p * (spacing // 2)

                painter.drawLine(
                    center_x - 22,
                    ledger_y,
                    center_x + 22,
                    ledger_y
                )

        # Note head
        painter.setPen(Qt.PenStyle.NoPen)

        painter.setBrush(
            QBrush(QColor("#A99BFF"))
        )

        painter.save()

        painter.translate(center_x, note_y)
        painter.rotate(-20)

        painter.drawEllipse(
            -11,
            -7,
            22,
            14
        )

        painter.restore()

        # Stem
        if position <= 3:

            painter.setPen(
                QPen(QColor("#A99BFF"), 2.5)
            )

            painter.drawLine(
                center_x + 9,
                note_y,
                center_x + 9,
                note_y - 48
            )

        else:

            painter.setPen(
                QPen(QColor("#A99BFF"), 2.5)
            )

            painter.drawLine(
                center_x - 9,
                note_y,
                center_x - 9,
                note_y + 48
            )

        # Note name
        painter.setPen(QColor("#FFFFFF"))

        painter.setFont(
            QFont("Segoe UI", 13, QFont.Weight.Bold)
        )

        painter.drawText(
            0,
            185,
            width,
            25,
            Qt.AlignmentFlag.AlignCenter,
            self.note
        )

        painter.end()