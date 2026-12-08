"""Scrolling pitch/time score; MIDI timing, not engraved notation."""
from bisect import bisect_left
from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QPainter, QColor, QPen
from PySide6.QtWidgets import QWidget

class SheetMusicWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.events = []
        self.starts = []
        self.position = 0.0
        self.setMinimumHeight(150)
    def set_song(self, song):
        self.events = sorted(song.events, key=lambda e:e.start)
        self.starts = [e.start for e in self.events]
        self.max_duration = max((e.duration for e in self.events), default=0)
        self.set_position(0)
    def set_position(self, seconds):
        self.position = seconds
        self.update()
    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), QColor('#101827'))
        w,h = self.width(),self.height()
        left = 48
        cursor = left + (w-left)*.25
        scale = max(1,(w-left)/8)
        def y(n): return 12+(108-n)*(h-24)/87
        for n in range(24,109,12):
            yy=y(n)
            p.setPen(QColor('#334155')); p.drawLine(left,int(yy),w,int(yy))
            p.setPen(QColor('#94a3b8')); p.drawText(5,int(yy)+4,f'C{n//12-1}')
        begin=self.position-(cursor-left)/scale
        end=self.position+(w-cursor)/scale
        p.save(); p.setClipRect(QRectF(left,0,max(0,w-left),h))
        for e in self.events[bisect_left(self.starts,begin-self.max_duration):bisect_left(self.starts,end)]:
            if e.start+e.duration < begin: continue
            x=cursor+(e.start-self.position)*scale
            active=e.start<=self.position<e.start+e.duration
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor('#facc15' if active else '#64748b' if e.start<self.position else '#38bdf8'))
            p.drawRoundedRect(QRectF(x,y(e.midi)-2.5,max(3,e.duration*scale),5),2,2)
        p.setPen(QPen(QColor('#f8fafc'),2)); p.drawLine(int(cursor),0,int(cursor),h)
        p.restore()
