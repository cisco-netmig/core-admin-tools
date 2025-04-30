"""
Main Window Module for NetMig Admin Tools

Handles:
- UI setup
- Cache and runtime management
- Navigation between main app pages
- Toolbar actions and sync status updates
"""

import os
import shutil
import sys
import json
import darkdetect
import logging
import webbrowser

from PyQt5 import QtWidgets, QtGui, QtCore


class Mainwindow(QtWidgets.QMainWindow):
    """Main application window for NetMig Admin Tools."""

    def __init__(self):
        """Initialize the main window."""
        super().__init__()
        self.set_paths()
        self.ensure_directories()
        self.ensure_registries()
        self.setup_actions()
        self.setup_ui()
        self.setup_logging()
        self.setup_pages()
        self.update_ui()
        self.start_sync()

    def set_paths(self):
        """Define and set key application and user paths."""
        self.PATH_APP_DIR = os.path.dirname(os.path.dirname(__file__))
        self.PATH_UI_DIR = os.path.join(self.PATH_APP_DIR, "ui")
        self.PATH_ICONS = os.path.join(self.PATH_UI_DIR, "resources", "icons")
        self.PATH_QSS = os.path.join(self.PATH_UI_DIR, "resources", "qss")

        self.PATH_USER_DIR = os.path.join(os.path.expanduser('~'), '.netmig-at')
        self.PATH_CACHE_DATA = os.path.join(self.PATH_USER_DIR, 'cache.json')
        self.PATH_SCRIPTS_DIR = os.path.join(self.PATH_USER_DIR, 'scripts')
        self.PATH_REPORTS_DIR = os.path.join(self.PATH_USER_DIR, 'reports')

        self.cipher = sys.modules["helpers"].PasswordCipher()

    def ensure_directories(self):
        """Ensure required user directories exist."""
        os.makedirs(self.PATH_USER_DIR, exist_ok=True)
        os.makedirs(self.PATH_REPORTS_DIR, exist_ok=True)

    def ensure_registries(self):
        """Initialize or load cache and runtime registries."""
        cache_data_default = {
            "savings": [],
            "logger": [],
            "scripts": {},
            "sync": "disconnect",
            "server": {
                "ip": "",
                "path": "",
                "username": "",
                "password": ""
            }
        }

        self.cache = sys.modules["helpers"].MiniDB(self.PATH_CACHE_DATA, default=cache_data_default)

        runtime_default = {
            "current_page": "Savings",
            "curr_script_id": "",
            "theme": "dark" if darkdetect.isDark() else "light",
        }

        self.runtime = getattr(self, "runtime", runtime_default)

    def setup_actions(self):
        """Setup toolbar actions and their handlers."""
        self.connect_repo = QtWidgets.QAction()
        self.connect_repo.setText('Connect Repository')
        self.connect_repo.setIcon(self.get_icon('connect'))
        self.connect_repo.triggered.connect(lambda: sys.modules["ui"].ConnectRepo(self))

        self.refresh_app = QtWidgets.QAction()
        self.refresh_app.setText('Refresh')
        self.refresh_app.setIcon(self.get_icon('refresh'))
        self.refresh_app.triggered.connect(lambda: self.refresh_ui(True))

        self.sftp_repo = QtWidgets.QAction()
        self.sftp_repo.setText('Open Repository')
        self.sftp_repo.setIcon(self.get_icon('server'))
        self.sftp_repo.setDisabled(True)
        self.sftp_repo.triggered.connect(self.open_sftp_path)

        self.reports = QtWidgets.QAction()
        self.reports.setText('Reports')
        self.reports.setIcon(self.get_icon('xls'))
        self.reports.triggered.connect(lambda: self.open_path(self.PATH_REPORTS_DIR))

        self.action_toolbar = QtWidgets.QToolBar(self)
        self.action_toolbar.setStyleSheet(
            'QToolBar {padding: 4px 2px; border:none;} '
            'QToolButton {padding: 4px;} '
            'QToolButton:hover {background: rgba(80, 232, 255, 50); border-radius:5px;}'
        )
        self.action_toolbar.setIconSize(QtCore.QSize(25, 25))
        self.action_toolbar.addAction(self.connect_repo)
        self.action_toolbar.addAction(self.refresh_app)
        self.action_toolbar.addAction(self.sftp_repo)
        self.action_toolbar.addAction(self.reports)

        self.addToolBar(QtCore.Qt.ToolBarArea.LeftToolBarArea, self.action_toolbar)

    def setup_ui(self):
        """Setup the main window UI structure."""
        self.setWindowTitle('Netmig - AdminTools')
        self.setWindowIcon(self.get_icon('netmig-at'))
        self.setStyleSheet(open(os.path.join(self.PATH_QSS, f"{self.runtime['theme']}.qss")).read())
        self.setWindowState(QtCore.Qt.WindowState.WindowMaximized)

        self.central_widget = QtWidgets.QWidget(self)
        self.setCentralWidget(self.central_widget)

        self.layout = QtWidgets.QHBoxLayout(self.central_widget)
        self.layout.setContentsMargins(5, 5, 5, 5)
        self.layout.setSpacing(5)

        self.nav_tree = QtWidgets.QTreeWidget(self.central_widget)
        self.nav_tree.header().setVisible(False)
        self.nav_tree.setMaximumWidth(200)
        self.nav_tree.setStyleSheet('border: none;')
        self.nav_tree.setIconSize(QtCore.QSize(20, 20))
        self.nav_tree.itemClicked.connect(self.on_item_clicked)

        self.savings_item = QtWidgets.QTreeWidgetItem(self.nav_tree)
        self.savings_item.setText(0, 'Savings')
        self.savings_item.setIcon(0, self.get_icon('savings'))

        self.logging_item = QtWidgets.QTreeWidgetItem(self.nav_tree)
        self.logging_item.setText(0, 'Logging')
        self.logging_item.setIcon(0, self.get_icon('logging'))

        self.scripts_item = QtWidgets.QTreeWidgetItem(self.nav_tree)
        self.scripts_item.setText(0, 'Scripts')
        self.scripts_item.setIcon(0, self.get_icon('python'))

        self.nav_tree.expandAll()
        self.layout.addWidget(self.nav_tree)

        self.status_bar = QtWidgets.QStatusBar(self)
        self.status_updater = sys.modules["ui"].StatusBarUpdater(self.status_bar)
        self.status_updater.update_signal.connect(self.status_updater.update_status)
        self.setStatusBar(self.status_bar)

        self.sync_status = QtWidgets.QPushButton(self)
        self.sync_status.setStyleSheet('background: transparent; border:none;')
        self.sync_status.setIcon(self.get_icon('sync'))
        self.sync_status.setIconSize(QtCore.QSize(16, 16))
        self.status_bar.addPermanentWidget(self.sync_status)

        self.version_status = QtWidgets.QPushButton(self)
        self.version_status.setStyleSheet('background: transparent; border:none;')
        self.version_status.setIcon(self.get_icon('version'))
        self.version_status.setIconSize(QtCore.QSize(16, 16))
        self.version_status.setText('v1.0.0')
        self.status_bar.addPermanentWidget(self.version_status)

    def setup_logging(self):
        """Configure global logging to emit messages to the status bar."""
        logger = logging.getLogger()
        logger.setLevel(logging.INFO)

        status_bar_handler = sys.modules["helpers"].StatusBarHandler(self.status_updater.update_signal)
        status_bar_handler.setLevel(logging.INFO)

        formatter = logging.Formatter('%(asctime)s - %(message)s', datefmt='%Y-%m-%d %H:%M:%S')
        status_bar_handler.setFormatter(formatter)

        logger.addHandler(status_bar_handler)

    def setup_pages(self):
        """Setup the stacked pages system."""
        self.pages = sys.modules["ui"].Pages(self)
        self.layout.addWidget(self.pages)

        self.savings_page = sys.modules["ui"].Savings(self)
        self.pages.add_page('Savings', self.savings_page)

        self.logger_page = sys.modules["ui"].UserLogging(self)
        self.pages.add_page('Logging', self.logger_page)

        self.scripts_page = sys.modules["ui"].ScriptsManager(self)
        self.pages.add_page('Scripts', self.scripts_page)

    def update_ui(self):
        """Update the UI elements based on the current runtime/cache."""
        self.sync_status.setText(self.cache['sync'].upper())
        self.pages.set_page(self.runtime['current_page'])
        if self.cache['sync'] == 'connected':
            self.sftp_repo.setDisabled(False)

    def on_item_clicked(self, item, column):
        """Handle navigation tree item clicks."""
        page_name = item.text(column)
        self.pages.set_page(page_name)
        self.runtime['current_page'] = page_name

    def refresh_ui(self, sync=True):
        """
        Refresh the application UI, optionally starting synchronization.

        If sync is True, synchronization is started; otherwise, pages are reloaded.
        """
        if sync:
            logging.info("Starting synchronization...")
            self.start_sync()
        else:
            logging.info("Refreshing pages and UI...")
            self.pages.deleteLater()
            self.setup_pages()
            self.update_ui()

    def get_icon(self, filename=None, icon_path=None):
        """Load and return a QIcon based on the provided icon path or filename."""
        if icon_path:
            icon = QtGui.QIcon(icon_path)
        elif filename:
            icon = QtGui.QIcon(os.path.join(self.PATH_ICONS, filename))
        else:
            icon = QtGui.QIcon()
        return icon

    def open_sftp_path(self, path=None):
        """Open the server SFTP path in the system default web browser."""
        server_data = self.cache.get('server')
        if server_data.get('ip'):
            path = path or server_data.get("path", "")
            password = self.cipher.decrypt(server_data.get('password', ''))
            url = f"sftp://{server_data.get('username', '')}:{password}@{server_data.get('ip', '')}/{path}/"
            sftp_path = f"{server_data.get('username', '')}@{server_data.get('ip', '')}/{path}/"
            logging.info(f"Opening SFTP path: {sftp_path}")
            webbrowser.open_new(url)

    def open_path(self, path):
        """
        Open a local path using the system's default file explorer.

        Logs if the path does not exist or opens the path successfully.
        """
        if path and os.path.exists(path):
            logging.info(f"Opening local path: {path}")
            QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(path))
        else:
            logging.warning(f"Path does not exist: {path}")

    def start_sync(self):
        """Start a background thread to synchronize scripts and logs over SCP."""

        if not self.cache.get("server").get("ip"):
            self.sync_status.setText('UNCONFIGURED')
            logging.warning("SCP sync aborted: No server IP configured.")
            return

        logging.info("Starting SCP synchronization...")
        self.sync_status.setText('SYNCING')
        self.sync_thread = sys.modules["ui"].SyncServer(self)
        self.sync_thread.script_data_signal.connect(self.update_cache)
        self.sync_thread.logs_data_signal.connect(self.update_logs)
        self.sync_thread.finished.connect(self.on_scp_finish)
        self.sync_thread.start()

    def update_cache(self, script_data):
        """Update the cache with script data received during synchronization."""
        logging.debug(f"Updating script cache: {script_data.get('name')}")
        self.cache["scripts"].update(script_data)

    def update_logs(self, savings, logger):
        """Update the cache with savings and logger data received during synchronization."""
        logging.debug("Updating savings and logger data in cache.")
        self.cache["savings"] = savings
        self.cache["logger"] = logger

    def on_scp_finish(self):
        """Handler called when SCP synchronization thread finishes."""
        logging.info("SCP synchronization finished.")
        self.sync_status.setText('SYNCED')
        self.refresh_ui(sync=False)
