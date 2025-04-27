import os
import sys
import platform

from PyQt5 import QtWidgets

import ui
import helpers

# Set working directory to the script's location
os.chdir(os.path.dirname(__file__))

def exception_hook(exc_type, exc_value, exc_traceback):
    """
    Global exception handler.
    Delegates to the default system handler.
    """
    sys.__excepthook__(exc_type, exc_value, exc_traceback)

if __name__ == '__main__':
    """
    Main entry point of the application.
    Initializes environment, application, and main window.
    """
    if platform.system() == 'Windows':
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(f'cisco.netmig.{__file__}')

    sys.modules['ui'] = ui
    sys.modules['helpers'] = helpers

    app = QtWidgets.QApplication(sys.argv)
    sys.excepthook = exception_hook

    window = ui.Mainwindow()
    window.show()

    sys.exit(app.exec())
