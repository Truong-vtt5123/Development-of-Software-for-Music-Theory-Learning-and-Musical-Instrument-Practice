import os

# Application information
APP_NAME = "Music Learning Studio"
APP_VERSION = "1.0.0"

# Base directory
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Database
DATABASE_DIR = os.path.join(BASE_DIR, "database")
DATABASE_PATH = os.path.join(DATABASE_DIR, "music_learning.db")

# Assets
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
IMAGES_DIR = os.path.join(ASSETS_DIR, "images")
SOUNDS_DIR = os.path.join(ASSETS_DIR, "sounds")
ICONS_DIR = os.path.join(ASSETS_DIR, "icons")

# Theme
WINDOW_WIDTH = 1400
WINDOW_HEIGHT = 850

BACKGROUND_COLOR = "#0F1117"
SIDEBAR_COLOR = "#171A23"
CARD_COLOR = "#1C202B"
PRIMARY_COLOR = "#8B7CFF"
TEXT_COLOR = "#F5F5F7"
SECONDARY_TEXT = "#9298A8"

# Create necessary folders
for folder in [
    DATABASE_DIR,
    IMAGES_DIR,
    SOUNDS_DIR,
    ICONS_DIR
]:
    os.makedirs(folder, exist_ok=True)