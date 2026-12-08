from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QLabel
from config import IMAGES_DIR


def instrument_portrait(voice, name):
    portrait = QLabel()
    portrait.setAccessibleName(name)
    portrait.setToolTip(name)
    portrait.setPixmap(QPixmap(str(Path(IMAGES_DIR) / 'instruments' / (voice + '.webp'))).scaled(
        104, 104, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
    return portrait
