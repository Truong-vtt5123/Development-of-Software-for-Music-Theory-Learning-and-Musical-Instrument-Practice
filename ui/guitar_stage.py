from bisect import bisect_right
from math import sin

from PySide6.QtCore import QPointF, QRectF, QTimer, Qt, Signal
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget


GUITAR_STYLES = (
    ('Acoustic', '#f8cc82', '#ba702f', .48, .30, 1.00),
    ('Cổ điển', '#efac62', '#a9572c', .78, .22, .88),
    ('Single-coil', '#4698a7', '#163d52', .28, .54, .77),
    ('Humbucker', '#f3a340', '#8f242b', .30, .48, .58),
    ('Bass', '#c57672', '#44172a', .75, .23, .66),
)


class GuitarStage(QWidget):
    played = Signal(int, int)
    plucked = Signal(int)
    WIDTH, HEIGHT = 1000, 388
    NUT = 862
    FRETS = tuple(862 - 620 * (1 - 2 ** (-fret / 12)) for fret in range(23))
    STRING_TOP, STRING_GAP = 171, 10

    def __init__(self):
        super().__init__()
        self.setMinimumHeight(235)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.active = set()
        self.target = set()
        self.chord = set()
        self.chord_name = ''
        self.style_index = 0
        self.previous_point = None
        self.pressed_string = None
        self.fretted = {}
        self.vibration = {}
        self.animation = QTimer(self, interval=24)
        self.animation.timeout.connect(self.animate_strings)

    def set_style(self, index):
        self.style_index = index
        self.fretted.clear()
        self.update()

    def transform_values(self):
        scale = min(self.width() / self.WIDTH, self.height() / self.HEIGHT)
        return scale, (self.width() - self.WIDTH * scale) / 2, (self.height() - self.HEIGHT * scale) / 2

    @property
    def string_count(self):
        return 4 if self.style_index == 4 else 6

    def string_y(self, string):
        return 196 + ((self.string_count + 1) / 2 - string) * self.STRING_GAP

    @classmethod
    def fret_center(cls, fret):
        return (cls.FRETS[fret - 1] + cls.FRETS[fret]) / 2 if fret else cls.NUT + 13

    def stage_point(self, point):
        scale, left, top = self.transform_values()
        return QPointF((point.x() - left) / scale, (point.y() - top) / scale)

    def position_at(self, point):
        world = self.stage_point(point)
        x, y = world.x(), world.y()
        string = self.string_count - round((y - self.string_y(self.string_count)) / self.STRING_GAP)
        if not 1 <= string <= self.string_count or not 198 <= x <= self.NUT + 25:
            return None
        fret = 0
        if self.FRETS[-1] <= x < self.NUT:
            fret = len(self.FRETS) - bisect_right(self.FRETS[::-1], x)
        return string, fret

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            world = self.stage_point(event.position())
            self.previous_point = world
            position = self.position_at(event.position())
            self.pressed_string = None
            if position:
                if world.x() < self.FRETS[-1]:
                    self.pressed_string = position[0]
                    self.plucked.emit(position[0])
                else:
                    self.played.emit(*position)

    def mouseMoveEvent(self, event):
        if not event.buttons() & Qt.MouseButton.LeftButton or self.previous_point is None:
            return
        here = self.stage_point(event.position())
        start, self.previous_point = self.previous_point, here
        span = here.y() - start.y()
        if not span:
            return
        strings = range(self.string_count, 0, -1) if span > 0 else range(1, self.string_count + 1)
        for string in strings:
            progress = (self.string_y(string) - start.y()) / span
            if 0 < progress <= 1:
                x = start.x() + (here.x() - start.x()) * progress
                if 198 <= x < self.FRETS[-1] and string != self.pressed_string:
                    self.plucked.emit(string)
        if self.pressed_string is not None and abs(here.y() - self.string_y(self.pressed_string)) > self.STRING_GAP / 2:
            self.pressed_string = None

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.previous_point = None

    def vibrate(self, string, fret):
        self.vibration[string] = (fret, 12)
        if not self.animation.isActive():
            self.animation.start()
        self.update()

    def animate_strings(self):
        self.vibration = {
            string: (fret, frames - 1)
            for string, (fret, frames) in self.vibration.items() if frames > 1
        }
        self.update()
        if not self.vibration:
            self.animation.stop()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        backdrop = QLinearGradient(0, 0, self.width(), self.height())
        backdrop.setColorAt(0, QColor('#263042'))
        backdrop.setColorAt(1, QColor('#101823'))
        painter.fillRect(self.rect(), backdrop)
        scale, left, top = self.transform_values()
        painter.translate(left, top)
        painter.scale(scale, scale)
        self.draw_body(painter)
        self.draw_neck(painter)
        self.draw_strings(painter)
        self.draw_markers(painter)
        if self.chord_name:
            self.draw_chord(painter)
        painter.end()

    def draw_chord(self, painter):
        x, y = 726, 27
        first = max(1, max(fret for _, fret in self.chord) - 3)
        painter.setPen(QPen(QColor('#565366'), 1))
        painter.setBrush(QColor('#24232e'))
        painter.drawRoundedRect(QRectF(x - 12, y - 17, 130, 103), 9, 9)
        painter.setFont(QFont('Segoe UI', 11))
        painter.setPen(QColor('#f7d4a0'))
        painter.drawText(QPointF(x + 77, y + 29), self.chord_name)
        positions = dict(self.chord)
        for index in range(6):
            line = x + index * 12
            painter.setPen(QColor('#aca3ac'))
            painter.drawLine(QPointF(line, y + 10), QPointF(line, y + 66))
            fret = positions.get(6 - index, -1)
            if fret <= 0:
                painter.drawText(QPointF(line - 3, y + 6), 'o' if fret == 0 else 'x')
        for row in range(5):
            line = y + 10 + row * 14
            painter.drawLine(QPointF(x, line), QPointF(x + 60, line))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor('#eab981'))
        for string, fret in self.chord:
            if fret:
                painter.drawEllipse(QPointF(x + (6 - string) * 12, y + 17 + (fret - first) * 14), 4, 4)

    def body_path(self):
        body = QPainterPath(QPointF(455, 152))
        if self.style_index >= 2:
            body.cubicTo(479, 66, 452, 56, 394, 102)
            body.cubicTo(354, 142, 318, 92, 272, 54)
        else:
            body.cubicTo(456, 56, 390, 65, 337, 73)
            body.cubicTo(282, 85, 244, 49, 202, 34)
        body.cubicTo(82, -13, 22, 54, 20, 175)
        body.cubicTo(12, 320, 88, 399, 191, 371)
        body.cubicTo(262, 352, 285, 315, 336, 317)
        if self.style_index >= 2:
            body.cubicTo(390, 320, 455, 317, 431, 269)
            body.cubicTo(396, 235, 431, 239, 455, 231)
        else:
            body.cubicTo(426, 337, 457, 313, 455, 231)
        body.closeSubpath()
        return body

    def draw_body(self, painter):
        _, light, shade, *_ = GUITAR_STYLES[self.style_index]
        body = self.body_path()
        paint = QLinearGradient(55, 35, 377, 342)
        paint.setColorAt(0, QColor(light))
        paint.setColorAt(.42, QColor(light).lighter(112))
        paint.setColorAt(1, QColor(shade))
        painter.setPen(QPen(QColor('#704b38'), 6))
        painter.setBrush(paint)
        painter.drawPath(body)
        painter.save()
        painter.setClipPath(body)
        for y in range(18, 378, 2):
            grain = QPainterPath(QPointF(15, y))
            grain.cubicTo(150, y + 2 * sin(y), 320, y - 4 * sin(y / 9), 465, y)
            painter.setPen(QPen(QColor(70, 32, 21, 36 if y % 6 == 0 else 16), 1))
            painter.drawPath(grain)
        painter.restore()
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor(light).lighter(135), 1.6))
        painter.drawPath(body)
        if self.style_index < 2:
            hole = QPointF(345, 196)
            for radius, color in ((61, '#845731'), (57, '#ffe0a4'), (53, '#513420')):
                painter.setPen(QPen(QColor(color), 3))
                painter.drawEllipse(hole, radius, radius)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor('#271c18'))
            painter.drawEllipse(hole, 49, 49)
            if self.style_index == 0:
                guard = QPainterPath(QPointF(293, 225))
                guard.cubicTo(306, 262, 356, 265, 383, 231)
                guard.cubicTo(421, 291, 328, 321, 277, 291)
                guard.cubicTo(260, 276, 261, 238, 293, 225)
                painter.setBrush(QColor('#733931'))
                painter.drawPath(guard)
        else:
            for x in (278, 332, 376) if self.style_index == 2 else (295, 365):
                painter.setPen(QPen(QColor('#a88a68'), 2))
                painter.setBrush(QColor('#e0d3b8' if self.style_index == 2 else '#322f33'))
                painter.drawRoundedRect(QRectF(x, 155, 16 if self.style_index == 2 else 31, 82), 5, 5)
            painter.setBrush(QColor('#d7ba87'))
            painter.setPen(QPen(QColor('#4f3c35'), 2))
            for x, y in ((259, 271), (296, 287)):
                painter.drawEllipse(QPointF(x, y), 9, 9)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor('#3d2623'))
        painter.drawRoundedRect(QRectF(182, 151, 38, 90), 8, 8)
        painter.setPen(QPen(QColor('#f1d8a1'), 4))
        painter.drawLine(QPointF(209, 161), QPointF(209, 231))

    def draw_neck(self, painter):
        neck = QLinearGradient(0, 158, 0, 234)
        neck.setColorAt(0, QColor('#533a30'))
        neck.setColorAt(.45, QColor('#262023'))
        neck.setColorAt(1, QColor('#47342d'))
        painter.setPen(QPen(QColor('#c3a078'), 2))
        painter.setBrush(neck)
        painter.drawRoundedRect(QRectF(self.FRETS[-1] - 3, 158, self.NUT - self.FRETS[-1] + 7, 76), 5, 5)
        head = QPainterPath(QPointF(self.NUT, 160))
        head.cubicTo(893, 141, 900, 148, 976, 143)
        head.cubicTo(981, 164, 990, 173, 983, 194)
        head.cubicTo(988, 219, 976, 230, 975, 244)
        head.cubicTo(920, 245, 897, 246, self.NUT, 232)
        head.closeSubpath()
        painter.setBrush(QColor('#694032'))
        painter.drawPath(head)
        for fret, x in enumerate(self.FRETS):
            painter.setPen(QPen(QColor('#f7dfb4' if fret == 0 else '#a99a83'), 4 if fret == 0 else 1.35))
            painter.drawLine(QPointF(x, 159), QPointF(x, 233))
            if fret in (3, 5, 7, 9, 12, 15, 17, 19, 21):
                center = self.fret_center(fret)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor('#d5c0a0'))
                for y in (182, 210) if fret == 12 else (196,):
                    painter.drawEllipse(QPointF(center, y), 3.2, 3.2)
            if fret:
                font = QFont('Segoe UI')
                font.setPixelSize(10 if fret < 16 else 8)
                painter.setFont(font)
                painter.setPen(QColor('#bec0c9'))
                label_top = 124 if fret >= 16 and fret % 2 == 0 else 135
                painter.drawText(QRectF(self.fret_center(fret) - 10, label_top, 20, 20),
                                 Qt.AlignmentFlag.AlignCenter, str(fret))

    def draw_strings(self, painter):
        label_font = QFont('Segoe UI')
        label_font.setPixelSize(9)
        for string in range(1, self.string_count + 1):
            y = self.string_y(string)
            side = (self.string_count + 1) // 2
            pin_x = 896 + (string - 1) % side * 34
            pin_y = 224 if string <= side else 169
            knob_y = 254 if string <= side else 137
            painter.setPen(QPen(QColor('#b0967b'), 2))
            painter.drawLine(QPointF(pin_x, pin_y), QPointF(pin_x, knob_y))
            painter.setBrush(QColor('#ddd1bd'))
            painter.drawRoundedRect(QRectF(pin_x - 9, knob_y - 5, 18, 10), 4, 4)
            painter.setPen(QPen(QColor('#d0bb9d' if string > 3 else '#ddd8cc'), .8 + string * .19))
            if string in self.vibration:
                fret, frames = self.vibration[string]
                end = self.FRETS[fret]
                swing = (-1) ** frames * frames / 3
                path = QPainterPath(QPointF(201, y))
                path.cubicTo(310, y + swing, end - 40, y + swing, end, y)
                path.lineTo(self.NUT, y)
                painter.drawPath(path)
            else:
                painter.drawLine(QPointF(201, y), QPointF(self.NUT, y))
            painter.drawLine(QPointF(self.NUT, y), QPointF(pin_x, pin_y))
            painter.setBrush(QColor('#b7a890'))
            painter.drawEllipse(QPointF(pin_x, pin_y), 4, 4)
            painter.drawEllipse(QPointF(201, y), 2.3, 2.3)
            painter.setFont(label_font)
            painter.setPen(QColor('#fff1d7'))
            names = 'GDAE' if self.string_count == 4 else 'eBGDAE'
            painter.drawText(QRectF(self.NUT + 11, y - 5, 28, 10),
                             Qt.AlignmentFlag.AlignCenter, f'{string} {names[string - 1]}')

    def draw_markers(self, painter):
        for points, fill, outline in (
            (self.chord, '#594656', '#e9aabc'),
            (set(self.fretted.items()), '#7c4e8a', '#ffcfff'),
            (self.target, '#eeba70', '#ffe6af'),
            (self.active, '#59d9cc', '#d4fff2'),
        ):
            painter.setBrush(QColor(fill))
            painter.setPen(QPen(QColor(outline), 1.4))
            for string, fret in points:
                painter.drawEllipse(QPointF(self.fret_center(fret), self.string_y(string)), 5, 5)
        for points, color in ((self.target, '#ffd087'), (self.active, '#73ead8')):
            for string, fret in points:
                y = self.string_y(string)
                # A pick marker sits on the part of the string the mouse can pluck.
                painter.setPen(QPen(QColor('#241a23'), 1.2))
                painter.setBrush(QColor(color))
                pick = QPainterPath(QPointF(286, y - 4.5))
                pick.quadTo(301, y - 4.5, 303, y)
                pick.quadTo(301, y + 4.5, 286, y + 4.5)
                pick.closeSubpath()
                painter.drawPath(pick)
                painter.setPen(QColor('#241a23'))
                font = QFont('Segoe UI')
                font.setPixelSize(8)
                painter.setFont(font)
                painter.drawText(QRectF(286, y - 5, 13, 10), Qt.AlignmentFlag.AlignCenter, str(string))
                x = self.fret_center(fret)
                if fret:
                    painter.save()
                    painter.translate(x, y)
                    painter.rotate(-28)
                    painter.setBrush(QColor(color).lighter(125))
                    painter.drawRoundedRect(QRectF(-4, -5, 8, 11), 3.5, 3.5)
                    painter.restore()
                finger = self.suggested_finger(fret, points) if fret else 0
                painter.drawText(QRectF(x - 5, y - 5, 10, 10), Qt.AlignmentFlag.AlignCenter, str(finger))

    @staticmethod
    def suggested_finger(fret, points):
        first_fret = min(position for _, position in points if position)
        return min(4, fret - first_fret + 1)
