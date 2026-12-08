import sys

from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication

from database.db import Database
from ui.main_window import MainWindow


def main():

    app = QApplication(sys.argv)

    app.setApplicationName("Music Learning Studio")

    app.setStyle("Fusion")
    app.setFont(QFont("Segoe UI", 10))

    while True:
        database = Database()
        window = MainWindow(database)
        window.reload_requested.connect(lambda: app.exit(77))
        window.show()
        exit_code = app.exec()
        window.deleteLater()
        database.close()
        if exit_code != 77:
            sys.exit(exit_code)


if __name__ == "__main__":
    main()