"""
This module provides reusable UI components and dialogs for the application.

Classes:
    - Pages: A stacked widget manager for switching between different views by name.
    - StatusBarUpdater: QObject-based helper for safely updating the status bar via signals.
    - ConnectRepo: A dialog window for establishing and managing a connection to a remote server repository.

Functions:
    None (all functionality encapsulated in classes).

Usage:
    Imported by the main application to manage page navigation, server connections, and status bar updates.
"""

import os
import sys
from PyQt5 import QtWidgets, QtCore, QtGui

class StatusBarUpdater(QtCore.QObject):
    """QObject-based helper to update a QStatusBar via a signal."""

    update_signal = QtCore.pyqtSignal(str)
    """Signal emitted with a log message to update the status bar."""

    def __init__(self, status_bar):
        """Initialize with a reference to the QStatusBar."""
        super().__init__()
        self.status_bar = status_bar

    def update_status(self, message):
        """Show a message on the status bar for 5 seconds."""
        self.status_bar.showMessage(message, 5000)


class Pages(QtWidgets.QStackedWidget):
    """Manages multiple pages inside a QStackedWidget, allowing switching by name."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.pages = {}

    def add_page(self, name, widget):
        """Add a widget as a page, mapped by a unique name."""
        self.pages[name] = widget
        self.addWidget(widget)

    def set_page(self, name):
        """Switch the displayed page by its name."""
        if name in self.pages:
            self.setCurrentWidget(self.pages[name])


class ConnectRepo(QtWidgets.QDialog):
    """Dialog window for connecting to a remote server repository."""

    def __init__(self, mainwindow):
        super().__init__(mainwindow)
        self.mainwindow = mainwindow
        self.setWindowFlags(self.windowFlags() ^ QtCore.Qt.WindowType.WindowContextHelpButtonHint)
        self.server_password_mask = True
        self.setup_ui()
        self.show()

    def setup_ui(self):
        """Set up the UI elements and layout for the connection dialog."""
        self.setMinimumSize(400, 200)
        self.setWindowTitle('Connect')
        self.setWindowIcon(self.mainwindow.get_icon('connect'))

        self.layout = QtWidgets.QGridLayout(self)
        self.layout.setContentsMargins(10, 10, 10, 10)
        self.layout.setSpacing(10)

        # IP Address
        self.server_ip_label = QtWidgets.QLabel('Hostname/IP Add.', self)
        self.layout.addWidget(self.server_ip_label, 1, 0)

        self.server_ip_edit = QtWidgets.QLineEdit(self)
        self.server_ip_edit.setText(self.mainwindow.cache["server"].get('ip', ''))
        self.layout.addWidget(self.server_ip_edit, 1, 1, 1, 2)

        # Directory
        self.server_dir_label = QtWidgets.QLabel('Directory', self)
        self.layout.addWidget(self.server_dir_label, 2, 0)

        self.server_path_edit = QtWidgets.QLineEdit(self)
        self.server_path_edit.setText(self.mainwindow.cache["server"].get('path', ''))
        self.layout.addWidget(self.server_path_edit, 2, 1, 1, 2)

        # Username
        self.server_username_label = QtWidgets.QLabel('Username', self)
        self.layout.addWidget(self.server_username_label, 3, 0)

        self.server_username_edit = QtWidgets.QLineEdit(self)
        self.server_username_edit.setText(self.mainwindow.cache["server"].get('username', ''))
        self.layout.addWidget(self.server_username_edit, 3, 1, 1, 2)

        # Password
        self.server_password_label = QtWidgets.QLabel('Password', self)
        self.layout.addWidget(self.server_password_label, 4, 0)

        self.server_password_edit = QtWidgets.QLineEdit(self)
        self.server_password_edit.setText(self.mainwindow.cipher.decrypt(self.mainwindow.cache["server"].get('password', '')))
        self.server_password_edit.setEchoMode(QtWidgets.QLineEdit.EchoMode.Password)
        self.layout.addWidget(self.server_password_edit, 4, 1, 1, 2)

        # Password Visibility Toggle Button
        self.server_password_mask_button = QtWidgets.QPushButton(self)
        self.server_password_mask_button.setMaximumSize(QtCore.QSize(25, 16777215))
        self.server_password_mask_button.setCheckable(True)
        self.server_password_mask_button.setAutoDefault(False)
        self.server_password_mask_button.toggled.connect(self.toggle_server_password_mask)
        self.layout.addWidget(self.server_password_mask_button, 4, 3)

        self.mask_button_icon = self.mainwindow.get_icon('invisible')
        self.mask_button_icon.addPixmap(
            QtGui.QPixmap(os.path.join('icons', 'visible.ico')),
            QtGui.QIcon.Mode.Normal,
            QtGui.QIcon.State.On
        )
        self.server_password_mask_button.setIcon(self.mask_button_icon)

        # Connect Button
        self.connect_button = QtWidgets.QPushButton(self)
        self.connect_button.setObjectName('ConnectButton')
        self.connect_button.setMaximumSize(QtCore.QSize(100, 16777215))
        self.connect_button.setText('Connect' if self.mainwindow.cache.get('sync') != 'connected' else 'Reconnect')
        self.connect_button.clicked.connect(self.connect_to_repo)
        self.layout.addWidget(self.connect_button, 5, 1)

        # Status Message Label
        self.msg_label = QtWidgets.QLabel(self)
        self.msg_label.setText(self.mainwindow.cache.get('sync', '').title())
        self.layout.addWidget(self.msg_label, 5, 2, 1, 2)

    def toggle_server_password_mask(self):
        """Toggle password field visibility between hidden and visible."""
        if self.server_password_mask:
            self.server_password_edit.setEchoMode(QtWidgets.QLineEdit.EchoMode.Normal)
        else:
            self.server_password_edit.setEchoMode(QtWidgets.QLineEdit.EchoMode.Password)
        self.server_password_mask = not self.server_password_mask

    def connect_to_repo(self):
        """Initiate a background connection thread to the remote repository."""
        connection_params = {
            'ip': self.server_ip_edit.text(),
            'path': self.server_path_edit.text(),
            'username': self.server_username_edit.text(),
            'password': self.server_password_edit.text(),
        }
        connection_params_encrypted = connection_params.copy()
        connection_params_encrypted["password"] = self.mainwindow.cipher.encrypt(connection_params_encrypted["password"])
        self.mainwindow.cache.update({"server": connection_params_encrypted})

        self.connect_thread = sys.modules["ui"].ConnectToRepo(connection_params)
        self.connect_thread.connection_status_signal.connect(self.update_status_label)
        self.connect_thread.finished.connect(self.connect_thread_finish_event)

        self.connect_button.setDisabled(True)
        self.connect_thread.start()

    def update_status_label(self, message, color):
        """Update the message label with connection status and color."""
        self.msg_label.setText(message)
        self.msg_label.setStyleSheet(f'color:{color}')

    def connect_thread_finish_event(self):
        """Handle completion of the connection attempt."""
        self.connect_button.setEnabled(True)
        if self.msg_label.text() == "Failed!":
            self.connect_button.setText("Reconnect")
            self.mainwindow.cache["sync"] = "failed"
        else:
            self.mainwindow.cache["sync"] = "connected"
            self.close()

        self.mainwindow.refresh_ui()

