import os
import json
import shutil
import platform
import webbrowser
import threading
import darkdetect

from PyQt5 import QtWidgets, QtGui, QtCore
from qthreads import SCPThread, ConnectToRepo
from pages.savings import Savings
from pages.userlogging import UserLogging
from pages.scriptsmgmt import Scripts
from helpers import parselog, xltable


class Pages(QtWidgets.QWidget):

    def __init__(self, mainwindow):
        super().__init__(mainwindow)
        self.mainwindow = mainwindow
        self.map = {}
        self.sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Expanding)
        self.sizePolicy.setHorizontalStretch(1)
        self.setSizePolicy(self.sizePolicy)

        self.pagesLayout = QtWidgets.QVBoxLayout(self)
        self.pagesLayout.setContentsMargins(0, 0, 0, 0)
        self.pagesLayout.setSpacing(5)
        self.pageTitle = QtWidgets.QLabel()
        self.pageTitle.setObjectName('PageTitle')
        self.pagesLayout.addWidget(self.pageTitle)
        self.pageStack = QtWidgets.QStackedWidget(self)
        self.pagesLayout.addWidget(self.pageStack)

    def setCurrentPage(self, title):
        self.pageTitle.setText(title)
        self.pageStack.setCurrentIndex(self.map[title])

    def addPage(self, widget, title):
        self.pageStack.addWidget(widget)
        self.map[title] = self.pageStack.indexOf(widget)


class Mainwindow(QtWidgets.QMainWindow):

    def __init__(self):
        super().__init__()
        self.attachPaths()
        self.createNonExistantAttributes()
        self.loadData()
        self.initData()
        self.setStyleSheet(open(os.path.join(self.PATH_QSS, f"{self.runtimeData['theme']}.qss")).read())
        self.setWindowState(QtCore.Qt.WindowState.WindowMaximized)
        self.resize(1000, 800)
        self.setupActions()
        self.setupUi()
        self.updateUi()
        self.syncRepo()

    def attachPaths(self):
        self.PATH_QSS = os.path.join(__package__, 'pages')
        self.PATH_USER_DIR = os.path.join(os.path.expanduser('~'), '.netmig-at')
        self.PATH_CACHE_DATA = os.path.join(self.PATH_USER_DIR, 'cache.json')
        self.PATH_SCRIPTS_DIR = os.path.join(self.PATH_USER_DIR, 'scripts')
        self.PATH_REPORTS = os.path.join(self.PATH_USER_DIR, 'reports')
        self.SCPThread = SCPThread
        self.xltable = xltable

    def createNonExistantAttributes(self):
        os.mkdir(self.PATH_USER_DIR) if not os.path.exists(self.PATH_USER_DIR) else None
        os.mkdir(self.PATH_SCRIPTS_DIR) if not os.path.exists(self.PATH_SCRIPTS_DIR) else None
        os.mkdir(self.PATH_REPORTS) if not os.path.exists(self.PATH_REPORTS) else None
        json.dump({}, open(self.PATH_CACHE_DATA, 'w')) if not os.path.exists(self.PATH_CACHE_DATA) else None

    def loadData(self):
        self.cacheData = json.load(open(self.PATH_CACHE_DATA))
        self.runtimeData = {} if not hasattr(self, 'runtimeData') else self.runtimeData
        self.loggerData = {'savings': [], 'logger': []} if not hasattr(self, 'loggerData') else self.loggerData
        self.setLoggerData(False)
        self.scriptsData = {'scripts': {}} if not hasattr(self, 'scriptsData') else self.scriptsData
        self.setScriptsData()

    def initData(self):
        if not self.cacheData.get('sync'): self.cacheData['sync'] = 'disconnect'
        if not self.cacheData.get('repo'): self.cacheData['repo'] = {'ip': '', 'directory': '', 'username': '',
                                                                     'password': ''}
        if not self.runtimeData.get('currentPage'):
            self.runtimeData['currentPage'] = 'Savings'
            self.runtimeData['theme'] = 'dark' if darkdetect.isDark() else 'light'

    def updateData(self):
        json.dump(self.cacheData, open(self.PATH_CACHE_DATA, 'w'), indent=4)

    def setupActions(self):
        self.connectRepo = QtWidgets.QAction()
        self.connectRepo.setText('Connect Repository')
        self.connectRepo.setIcon(self.getIcon('connect'))
        self.connectRepo.triggered.connect(self.openConnectRepoDialog)
        self.refreshApp = QtWidgets.QAction()
        self.refreshApp.setText('Refresh')
        self.refreshApp.setIcon(self.getIcon('refresh'))
        self.refreshApp.triggered.connect(lambda: self.refresh(True))
        self.sftpRepo = QtWidgets.QAction()
        self.sftpRepo.setText('Open Repository')
        self.sftpRepo.setIcon(self.getIcon('server'))
        self.sftpRepo.setDisabled(True)
        self.sftpRepo.triggered.connect(lambda: self.sftp(''))
        self.reports = QtWidgets.QAction()
        self.reports.setText('Reports')
        self.reports.setIcon(self.getIcon('xls'))
        self.reports.triggered.connect(lambda: self.openPathEvent(self.PATH_REPORTS))
        self.actionToolBar = QtWidgets.QToolBar(self)
        self.actionToolBar.setStyleSheet(
            'QToolBar {padding: 4px 2px 4px 2px; border:none} QToolButton {padding: 4px;} QToolButton:hover {background: rgba(80, 232, 255, 50); border-radius:5px;}')
        self.actionToolBar.setIconSize(QtCore.QSize(25, 25))
        self.actionToolBar.addAction(self.connectRepo)
        self.actionToolBar.addAction(self.refreshApp)
        self.actionToolBar.addAction(self.sftpRepo)
        self.actionToolBar.addAction(self.reports)
        self.addToolBar(QtCore.Qt.ToolBarArea.LeftToolBarArea, self.actionToolBar)

    def setupUi(self):
        self.setWindowTitle('Netmig - AdminTools')
        self.setWindowIcon(self.getIcon('netmig-at'))
        self.centralwidget = QtWidgets.QWidget(self)
        self.setCentralWidget(self.centralwidget)
        self.layout = QtWidgets.QHBoxLayout(self.centralwidget)
        self.layout.setContentsMargins(2, 5, 5, 0)
        self.layout.setSpacing(5)

        self.navTree = QtWidgets.QTreeWidget(self.centralwidget)
        self.navTree.header().setVisible(False)
        self.navTree.setMaximumWidth(200)
        self.navTree.setStyleSheet('border: none;')
        self.navTree.itemClicked.connect(self.onItemClicked)
        self.navTree.setIconSize(QtCore.QSize(20, 20))
        self.savingsItem = QtWidgets.QTreeWidgetItem(self.navTree)
        self.savingsItem.setText(0, 'Savings')
        self.savingsItem.setIcon(0, self.getIcon('savings'))
        self.loggingItem = QtWidgets.QTreeWidgetItem(self.navTree)
        self.loggingItem.setText(0, 'Logging')
        self.loggingItem.setIcon(0, self.getIcon('logging'))
        self.scriptsItem = QtWidgets.QTreeWidgetItem(self.navTree)
        self.scriptsItem.setText(0, 'Scripts')
        self.scriptsItem.setIcon(0, self.getIcon('python'))
        self.navTree.expandAll()
        self.layout.addWidget(self.navTree)

        self.pages = Pages(self)
        self.layout.addWidget(self.pages)

        self.statusbar = QtWidgets.QStatusBar(self)
        self.setStatusBar(self.statusbar)

        self.syncStatus = QtWidgets.QPushButton(self)
        self.syncStatus.setStyleSheet('background: transparent; border:none;')
        self.syncStatus.setIcon(self.getIcon('sync'))
        self.syncStatus.setIconSize(QtCore.QSize(16, 16))
        self.statusbar.addPermanentWidget(self.syncStatus)

        self.versionStatus = QtWidgets.QPushButton(self)
        self.versionStatus.setStyleSheet('background: transparent; border:none;')
        self.versionStatus.setIcon(self.getIcon('version'))
        self.versionStatus.setIconSize(QtCore.QSize(16, 16))
        self.versionStatus.setText('v1.0.0')
        self.statusbar.addPermanentWidget(self.versionStatus)

        self.setupPages()

    def getIcon(self, file):
        icon = QtGui.QIcon()
        icon.addPixmap(QtGui.QPixmap(os.path.join('icons', file)), QtGui.QIcon.Mode.Normal, QtGui.QIcon.State.Off)
        return icon

    def onItemClicked(self, widget, col):
        title = widget.text(col)
        if title in self.pages.map.keys():
            self.pages.setCurrentPage(title)
            self.runtimeData['currentPage'] = title

    def setupPages(self):
        self.savingsPage = Savings(self)
        self.pages.addPage(self.savingsPage, 'Savings')
        self.loggingPage = UserLogging(self)
        self.pages.addPage(self.loggingPage, 'Logging')
        self.scriptsPage = Scripts(self)
        self.pages.addPage(self.scriptsPage, 'Scripts')

    def updateUi(self):
        self.syncStatus.setText(self.cacheData['sync'].upper())
        self.pages.setCurrentPage(self.runtimeData['currentPage'])
        if self.cacheData['sync'] == 'connected':
            self.sftpRepo.setDisabled(False)

    def syncRepo(self):
        if self.cacheData['repo']['ip']:
            self.syncStatus.setText('SYNCING')
            self.getScriptDataFile()

    def openConnectRepoDialog(self):
        self.connectRepoDialog = ConnectRepoDialog(self)

    def refresh(self, sync=True):
        self.loadData()
        self.initData()
        if sync:
            self.syncRepo()
        else:
            self.pages.deleteLater()
            self.pages = Pages(self)
            self.layout.addWidget(self.pages)
            self.setupPages()
            self.updateUi()

    def getScriptDataFile(self):
        local = os.path.join(self.PATH_USER_DIR, 'scripts.json')
        remote = os.path.join(self.cacheData['repo']['directory'] + 'scripts.json')
        self.getScriptDataFileThread = SCPThread(self, [{'local': local, 'remote': remote, 'direction': 'get'}])
        self.getScriptDataFileThread.start()
        self.getScriptDataFileThread.finished.connect(self.getScriptDependies)

    def getScriptDependies(self):
        self.setScriptsData()
        pathList = []
        for scriptId, scriptProp in self.scriptsData['scripts'].items():
            local = os.path.join(self.PATH_SCRIPTS_DIR, f'{scriptProp["name"]}_readme.md')
            remote = os.path.join(self.cacheData['repo']['directory'] + f'scripts/{scriptProp["name"]}/__readme__.md')
            os.remove(local) if os.path.exists(local) else None
            pathList.append({'local': local, 'remote': remote, 'direction': 'get'})
            local = os.path.join(self.PATH_SCRIPTS_DIR, f'{scriptProp["name"]}_icon.ico')
            remote = os.path.join(self.cacheData['repo']['directory'] + f'scripts/{scriptProp["name"]}/__icon__.ico')
            os.remove(local) if os.path.exists(local) else None
            pathList.append({'local': local, 'remote': remote, 'direction': 'get'})
        self.getScriptDependiesthread = SCPThread(self, pathList)
        self.getScriptDependiesthread.start()
        self.getScriptDependiesthread.finished.connect(self.getUserlogs)

    def setScriptsData(self):
        if os.path.exists(os.path.join(self.PATH_USER_DIR, 'scripts.json')):
            self.scriptsData = json.load(open(os.path.join(self.PATH_USER_DIR, 'scripts.json')))

    def getUserlogs(self):
        local = os.path.join(self.PATH_USER_DIR, 'userlogs')
        remote = os.path.join(self.cacheData['repo']['directory'] + 'userlogs')
        shutil.rmtree(local) if os.path.exists(local) else None
        self.getUserlogsThread = SCPThread(self, [{'local': local, 'remote': remote, 'direction': 'get'}])
        self.getUserlogsThread.start()
        self.getUserlogsThread.finished.connect(self.setLoggerData)

    def setLoggerData(self, refresh=True):
        if os.path.exists(os.path.join(self.PATH_USER_DIR, 'userlogs')):
            self.loggerData['savings'] = []
            self.loggerData['logger'] = []
            for file in os.listdir(os.path.join(self.PATH_USER_DIR, 'userlogs')):
                loggerData = parselog(os.path.join(self.PATH_USER_DIR, 'userlogs', file))
                for item in loggerData['savings']:
                    self.loggerData['savings'].append(item)
                for item in loggerData['logger']:
                    self.loggerData['logger'].append(item)
            if refresh: self.refresh(False)

    def sftp(self, path):
        if self.cacheData['repo']['ip']:
            webbrowser.open_new(
                f"sftp://{self.cacheData['repo']['username']}:{self.cacheData['repo']['password']}@{self.cacheData['repo']['ip']}/{self.cacheData['repo']['directory']}{path}")

    def openPathEvent(self, path):
        if path and os.path.exists(path):
            if platform.system() == 'Windows':
                threading.Thread(target=os.startfile, args=[path]).start()
            elif platform.system() == 'Darwin':
                threading.Thread(target=os.system, args=[f'open {path}']).start()
            else:
                threading.Thread(target=os.system, args=[f'xdg-open {path}']).start()


class ConnectRepoDialog(QtWidgets.QDialog):

    def __init__(self, mainWindowQt):
        super().__init__(mainWindowQt)
        self.mainWindowQt = mainWindowQt
        self.setWindowFlags(self.windowFlags() ^ QtCore.Qt.WindowType.WindowContextHelpButtonHint)
        self.serverPasswordMask = True
        self.setupUi()
        self.show()

    def setupUi(self):
        self.setMinimumSize(450, 200)
        self.setWindowTitle('Connect')
        self.setWindowIcon(self.mainWindowQt.getIcon('connect'))
        self.layout = QtWidgets.QGridLayout(self)
        self.layout.setContentsMargins(15, 15, 15, 15)
        self.layout.setSpacing(10)
        self.serverIpLabel = QtWidgets.QLabel(self)
        self.serverIpLabel.setText('Hostname/IP Add.')
        self.layout.addWidget(self.serverIpLabel, 1, 0, 1, 1)
        self.serverIpEdit = QtWidgets.QLineEdit(self)
        self.serverIpEdit.setText(self.mainWindowQt.cacheData['repo']['ip'])
        self.layout.addWidget(self.serverIpEdit, 1, 1, 1, 2)
        self.serverDirLabel = QtWidgets.QLabel(self)
        self.serverDirLabel.setText('Directory')
        self.layout.addWidget(self.serverDirLabel, 2, 0, 1, 1)
        self.serverDirEdit = QtWidgets.QLineEdit(self)
        self.serverDirEdit.setText(self.mainWindowQt.cacheData['repo']['directory'])
        self.layout.addWidget(self.serverDirEdit, 2, 1, 1, 2)
        self.serverUsernameLabel = QtWidgets.QLabel(self)
        self.serverUsernameLabel.setText('Username')
        self.layout.addWidget(self.serverUsernameLabel, 3, 0, 1, 1)
        self.serverUsernameEdit = QtWidgets.QLineEdit(self)
        self.serverUsernameEdit.setText(self.mainWindowQt.cacheData['repo']['username'])
        self.layout.addWidget(self.serverUsernameEdit, 3, 1, 1, 2)
        self.serverPasswordLabel = QtWidgets.QLabel(self)
        self.serverPasswordLabel.setText('Password')
        self.layout.addWidget(self.serverPasswordLabel, 4, 0, 1, 1)
        self.serverPasswordEdit = QtWidgets.QLineEdit(self)
        self.serverPasswordEdit.setText(self.mainWindowQt.cacheData['repo']['password'])
        self.serverPasswordEdit.setEchoMode(QtWidgets.QLineEdit.EchoMode.Password)
        self.layout.addWidget(self.serverPasswordEdit, 4, 1, 1, 2)
        self.serverPasswordMaskButton = QtWidgets.QPushButton(self)
        self.serverPasswordMaskButton.setMaximumSize(QtCore.QSize(25, 16777215))
        self.serverPasswordMaskButton.setAutoDefault(False)
        self.serverPasswordMaskButton.setCheckable(True)
        self.serverPasswordMaskButton.toggled.connect(self.toggleServerPasswordMask)
        self.layout.addWidget(self.serverPasswordMaskButton, 4, 3, 1, 1)
        self.maskButtonIcon = self.mainWindowQt.getIcon('invisible')
        self.maskButtonIcon.addPixmap(QtGui.QPixmap(os.path.join('icons', 'visible.ico')),
                                      QtGui.QIcon.Mode.Normal,
                                      QtGui.QIcon.State.On)
        self.serverPasswordMaskButton.setIcon(self.maskButtonIcon)
        self.connectButton = QtWidgets.QPushButton(self)
        self.connectButton.setObjectName('ConnectButton')
        self.connectButton.setMaximumSize(QtCore.QSize(100, 16777215))
        self.connectButton.setText('Connect') if not self.mainWindowQt.cacheData[
                                                         'sync'] == 'connected' else self.connectButton.setText(
            'Reconnect')
        self.connectButton.clicked.connect(self.connectToRepo)
        self.layout.addWidget(self.connectButton, 5, 1, 1, 1)
        self.msgLabel = QtWidgets.QLabel(self)
        self.msgLabel.setText(self.mainWindowQt.cacheData['sync'].title())
        self.layout.addWidget(self.msgLabel, 5, 2, 1, 2)

    def toggleServerPasswordMask(self):
        if self.serverPasswordMask:
            self.serverPasswordEdit.setEchoMode(QtWidgets.QLineEdit.EchoMode.Normal)
            self.serverPasswordMask = False
        else:
            self.serverPasswordEdit.setEchoMode(QtWidgets.QLineEdit.EchoMode.Password)
            self.serverPasswordMask = True

    def connectToRepo(self):
        self.connectThread = ConnectToRepo(self)
        self.connectThread.start()
        self.connectThread.finished.connect(self.connectThreadFinishEvent)

    def connectThreadFinishEvent(self):
        self.mainWindowQt.refresh()
