import sys
import os
from PyQt5 import QtWidgets
from mainwindow import Mainwindow
os.chdir(os.path.dirname(__file__))

def excepthook(type, exception, traceback):
    sys.__excepthook__(type, exception, traceback)


__version__ = '2.0.0'

import platform
if platform.system() == 'Windows':
    import ctypes
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(f'cisco.netmig.suite.{__version__}')


if __name__ == '__main__':
    app = QtWidgets.QApplication(sys.argv)
    sys.excepthook = excepthook
    window = Mainwindow()
    window.show()
    sys.exit(app.exec())