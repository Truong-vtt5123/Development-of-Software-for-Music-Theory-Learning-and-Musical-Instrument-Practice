from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QWidget

from config import IMAGES_DIR
from core.instrument_catalog import DRUMS, MALLETS, WIND
from core.piano_engine import PianoEngine
from ui.language import tr


class InstrumentStage(QWidget):
    played = Signal(int)
    bow_moved = Signal(int)
    gesture_ended = Signal()

    # Positions in the source illustrations, from the upper left.
    DRUM_HITS = {
        36: (.53, .73), 38: (.73, .55), 42: (.87, .30),
        46: (.86, .42), 45: (.47, .40), 49: (.21, .15),
    }
    CAJON_HITS = {36: (.48, .63), 38: (.52, .33), 42: (.34, .30)}
    # A subset of notes is reachable at the visible keys on the illustration.
    WIND_RAILS = {
        'recorder': ((.53, .34), (.53, .77)),
        'flute': ((.34, .66), (.77, .22)),
        'clarinet': ((.51, .30), (.50, .79)),
        'sax': ((.49, .28), (.44, .71)),
        'trumpet': ((.27, .61), (.68, .61)),
        'oboe': ((.55, .35), (.55, .80)),
        'trombone': ((.35, .73), (.78, .31)),
        'harmonica': ((.23, .73), (.74, .45)),
    }
    WIDTH, HEIGHT = 920, 340

    def __init__(self, instrument):
        super().__init__()
        self.instrument = instrument
        self.photo = QPixmap(str(Path(IMAGES_DIR) / 'instruments' / f'{instrument.voice}.webp'))
        self.active, self.expected = set(), set()
        self.selected = None
        self.targets = []
        self.drag_start = None
        self.last_hit = None
        self.setMinimumHeight(210)
        self.setMouseTracking(True)
        self.setAccessibleName(tr(instrument.name))
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def highlights(self, active, expected, selected):
        states = (set(active), set(expected), selected)
        if states != (self.active, self.expected, self.selected):
            self.active, self.expected, self.selected = states
            self.update()

    def geometry_scale(self):
        scale = min(self.width() / self.WIDTH, self.height() / self.HEIGHT)
        return scale, QPointF((self.width() - self.WIDTH * scale) / 2, (self.height() - self.HEIGHT * scale) / 2)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        painter.fillRect(self.rect(), QColor('#141f30'))
        scale, origin = self.geometry_scale()
        painter.translate(origin)
        painter.scale(scale, scale)
        self.targets.clear()
        instrument = self.instrument
        if instrument.group == DRUMS:
            self.draw_drums(painter)
        else:
            painter.drawPixmap(QRectF(10, 10, 320, 320), self.photo, QRectF(self.photo.rect()))
            if instrument.strings:
                self.draw_open_strings(painter)
                self.draw_strings(painter)
            else:
                if instrument.group == WIND:
                    self.draw_wind_rail(painter)
                self.draw_notes(painter)

    def draw_drums(self, painter):
        image = QRectF(310, 9, 322, 322)
        painter.drawPixmap(image, self.photo, QRectF(self.photo.rect()))
        hits = self.DRUM_HITS if self.instrument.voice == 'drum' else self.CAJON_HITS
        for note, label in self.instrument.pads:
            x, y = hits[note]
            center = QPointF(image.left() + x * image.width(), image.top() + y * image.height())
            self.hit(painter, QRectF(center.x() - 23, center.y() - 17, 46, 34),
                     note, str(list(hits).index(note) + 1))
        painter.setFont(QFont('Segoe UI', 11))
        for index, (note, label) in enumerate(self.instrument.pads, 1):
            rect = QRectF(658, 25 + (index - 1) * 47, 200, 35)
            self.hit(painter, rect, note, f'{index}   {tr(label)}')

    def draw_open_strings(self, painter):
        painter.setFont(QFont('Segoe UI', 9))
        for index, midi in enumerate(self.instrument.strings):
            self.hit(painter, QRectF(15, 48 + 43 * index, 50, 32),
                     midi, PianoEngine.midi_to_note(midi))

    def draw_wind_rail(self, painter):
        start, end = self.WIND_RAILS[self.instrument.voice]
        notes = self.instrument.notes
        indexes = (0, (len(notes) - 1) // 4, (len(notes) - 1) // 2,
                   3 * (len(notes) - 1) // 4, len(notes) - 1)
        painter.setFont(QFont('Segoe UI', 8))
        for index, offset in enumerate(indexes):
            weight = index / (len(indexes) - 1)
            x = 10 + 320 * (start[0] + (end[0] - start[0]) * weight)
            y = 10 + 320 * (start[1] + (end[1] - start[1]) * weight)
            midi = notes[offset]
            self.hit(painter, QRectF(x - 15, y - 12, 30, 24), midi, PianoEngine.midi_to_note(midi))

    def draw_strings(self, painter):
        instrument = self.instrument
        top = (self.HEIGHT - len(instrument.strings) * 48) / 2
        neck = QRectF(363, top, 545, len(instrument.strings) * 48)
        painter.setPen(QPen(QColor('#866b52'), 2))
        painter.setBrush(QColor('#392d29'))
        painter.drawRoundedRect(neck, 12, 12)
        painter.setFont(QFont('Segoe UI', 9))
        for row, open_note in enumerate(instrument.strings):
            y = top + row * 48 + 24
            painter.setPen(QPen(QColor('#c0a790'), 2))
            painter.drawLine(QPointF(neck.left(), y), QPointF(neck.right(), y))
            max_offset = min(instrument.high - open_note, 15)
            if instrument.voice == 'banjo' and row == 0:
                max_offset = 0
            for offset in range(max_offset + 1):
                midi = open_note + offset
                rect = QRectF(367 + offset * 33.6, y - 15, 32, 30)
                self.hit(painter, rect, midi, PianoEngine.midi_to_note(midi), transparent=True)

    def draw_notes(self, painter):
        instrument = self.instrument
        notes = instrument.notes
        columns = 9 if instrument.group == WIND else 8
        rows = (len(notes) + columns - 1) // columns
        top = (self.HEIGHT - 64 * rows) / 2
        painter.setFont(QFont('Segoe UI', 9))
        labels = dict(instrument.pads)
        for index, midi in enumerate(notes):
            row, col = divmod(index, columns)
            if instrument.group == MALLETS:
                bar_height = 53 - col * 3
            else:
                bar_height = 49
            rect = QRectF(357 + col * 60, top + row * 64, 55, bar_height)
            label = PianoEngine.midi_to_note(midi)
            if labels.get(midi):
                label += '\n' + tr(labels[midi])
            self.hit(painter, rect, midi, label)

    def hit(self, painter, rect, midi, label, transparent=False):
        self.targets.append((rect, midi))
        border, fill, ink = '#536d84', '#2a4159', '#edf3fa'
        if midi in self.active:
            border, fill, ink = '#8de6d5', '#75daca', '#13202e'
        elif midi in self.expected:
            border, fill, ink = '#ffe5a6', '#f4ca78', '#231b10'
        elif midi == self.selected:
            border, fill = '#8de6d5', '#285765'
        elif transparent:
            border, fill = '#836454', '#3f3029'
        painter.setPen(QPen(QColor(border), 1))
        painter.setBrush(QColor(fill))
        painter.drawRoundedRect(rect, 6, 6)
        painter.setPen(QColor(ink))
        painter.drawText(rect.adjusted(1, 0, -1, 0), Qt.AlignmentFlag.AlignCenter, label)

    def note_at(self, position):
        scale, origin = self.geometry_scale()
        point = (position - origin) / scale
        return next((midi for rect, midi in reversed(self.targets) if rect.contains(point)), None)

    def mousePressEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            return
        note = self.note_at(event.position())
        if note is not None:
            self.last_hit = note
            self.played.emit(note)
        else:
            self.drag_start = event.position()

    def mouseMoveEvent(self, event):
        if not event.buttons() & Qt.MouseButton.LeftButton:
            return
        if self.instrument.strings and self.selected is not None:
            if self.drag_start is None:
                self.drag_start = event.position()
            elif (event.position() - self.drag_start).manhattanLength() >= 6:
                self.bow_moved.emit(0)
                self.drag_start = event.position()
        elif self.instrument.group == MALLETS:
            note = self.note_at(event.position())
            if note is not None and note != self.last_hit:
                self.last_hit = note
                self.played.emit(note)

    def mouseReleaseEvent(self, event):
        self.last_hit = None
        self.drag_start = None
        self.gesture_ended.emit()
