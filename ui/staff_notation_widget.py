"""Approximate, time-synchronised grand staff; no external engraving dependency."""
from bisect import bisect_left
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QPainter, QColor, QPen, QFont
from PySide6.QtWidgets import QWidget, QStackedLayout
from ui.sheet_music_widget import SheetMusicWidget

class StaffNotationWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.events = []; self.starts = []; self.position = 0.; self.max_duration = 0.
        self.beat = .5; self.meter = (4,4)
        self.setMinimumHeight(200)

    def set_song(self, song):
        self.events = sorted(song.events, key=lambda e:e.start)
        self.starts = [e.start for e in self.events]
        self.max_duration = max((e.duration for e in self.events), default=0.)
        self.beat = 60 / max(1, getattr(song, 'bpm', 120))
        self.meter = getattr(song, 'meter', (4,4))
        self.set_position(0.)

    def set_position(self, seconds):
        self.position = seconds; self.update()

    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), QColor('#faf9f5'))
        w,h = self.width(),self.height(); left=82.; cursor=left+max(1,w-left)*.22
        step=min(6., max(3., (h-42)/36)); top=h*.29; bass=h*.68
        scale=max(1., (w-left)/max(4., self.beat*12))
        ink=QColor('#263244'); p.setPen(ink)
        for base in (top,bass):
            for k in range(5):
                yy=base+k*2*step; p.drawLine(QPointF(12,yy),QPointF(w,yy))
        p.setFont(QFont('Segoe UI Symbol', 27)); p.drawText(QPointF(15,top+7*step),'𝄞'); p.drawText(QPointF(15,bass+6*step),'𝄢')
        p.setFont(QFont('Segoe UI', 10))
        for base in (top,bass):
            p.drawText(QPointF(53,base+3*step),str(self.meter[0])); p.drawText(QPointF(53,base+7*step),str(self.meter[1]))
        begin=self.position-(cursor-left)/scale; end=self.position+(w-cursor)/scale
        p.save(); p.setClipRect(QRectF(left,0,max(0,w-left),h))
        bar=self.beat*self.meter[0]*4/self.meter[1]
        if bar>0:
            for k in range(max(0,int(begin/bar)),int(end/bar)+1):
                x=cursor+(k*bar-self.position)*scale; p.setPen(QColor('#cbd5e1')); p.drawLine(QPointF(x,top),QPointF(x,bass+8*step))
        # Diatonic staff positions, with sharps for chromatic pitches.
        degrees=[0,0,1,1,2,3,3,4,4,5,5,6]; sharp={1,3,6,8,10}
        for e in self.events[bisect_left(self.starts,begin-self.max_duration):bisect_left(self.starts,end)]:
            if e.start+e.duration<begin: continue
            x=cursor+(e.start-self.position)*scale
            octave=e.midi//12-1; pc=e.midi%12; d=octave*7+degrees[pc]
            base=top if e.midi>=60 else bass
            # E4 is treble bottom line; G2 is bass bottom line.
            bottom=30 if e.midi>=60 else 18
            offset=d-bottom; y=base+8*step-offset*step
            # Use octave indication for extreme pitches to keep notes visible.
            shift=0
            while offset>12: offset-=7; shift+=1
            while offset< -4: offset+=7; shift-=1
            y=base+8*step-offset*step
            active=e.start<=self.position<e.start+e.duration
            color=QColor('#0284c7' if active else '#94a3b8' if e.start<self.position else '#172033')
            p.setPen(QPen(color,1.2))
            for k in list(range(-2,offset-1,-2))+list(range(10,offset+1,2)):
                yy=base+8*step-k*step; p.drawLine(QPointF(x-8,yy),QPointF(x+8,yy))
            beats=e.duration/self.beat
            kind=min([.25,.5,1,2,4],key=lambda v:abs(v-beats))
            p.setBrush(Qt.BrushStyle.NoBrush if kind>=2 else color)
            p.drawEllipse(QRectF(x-5,y-3.5,10,7))
            if kind<4:
                stemx=x+4.5; tip=y-5*step; p.drawLine(QPointF(stemx,y),QPointF(stemx,tip))
                for flag in range(2 if kind==.25 else 1 if kind==.5 else 0):
                    yy=tip+flag*step; p.drawLine(QPointF(stemx,yy),QPointF(stemx+6,yy+2*step))
            p.setFont(QFont('Segoe UI',9))
            if pc in sharp: p.drawText(QPointF(x-16,y+4),'♯')
            if shift: p.drawText(QPointF(x-6,y-6*step),f'{shift:+d} oct')
        p.setPen(QPen(QColor('#0284c7'),1.5)); p.drawLine(QPointF(cursor,8),QPointF(cursor,h-8)); p.restore()
        p.end()

class ScoreView(QWidget):
    def __init__(self,parent=None):
        super().__init__(parent)
        self.staff=StaffNotationWidget(); self.roll=SheetMusicWidget()
        self.stack=QStackedLayout(self); self.stack.addWidget(self.staff); self.stack.addWidget(self.roll)
    def set_mode(self,index): self.stack.setCurrentIndex(index)
    def set_song(self,song):
        self.staff.set_song(song); self.roll.set_song(song)
    def set_position(self,seconds):
        self.staff.set_position(seconds); self.roll.set_position(seconds)
