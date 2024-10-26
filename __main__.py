import sys
import os

from PyQt5 import QtWidgets
from mainwindow import Mainwindow
os.chdir(os.path.dirname(__file__))

def excepthook(type, exception, traceback):
    sys.__excepthook__(type, exception, traceback)

if __name__ == '__main__':
    app = QtWidgets.QApplication(sys.argv)
    sys.excepthook = excepthook
    window = Mainwindow()
    window.show()
    sys.exit(app.exec())