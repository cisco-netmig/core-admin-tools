import re
from PyQt5 import QtCore


class ConnectToRepo(QtCore.QThread):

    def __init__(self, repoDialog):
        super().__init__()
        self.repoDialog = repoDialog
        self.ip = self.repoDialog.serverIpEdit.text()
        self.directory = self.repoDialog.serverDirEdit.text()
        self.username = self.repoDialog.serverUsernameEdit.text()
        self.password = self.repoDialog.serverPasswordEdit.text()
        self.msgLabel = self.repoDialog.msgLabel
        self.repoDialog.mainWindowQt.cacheData['repo'].update(
            {'ip': self.ip, 'directory': self.directory, 'username': self.username, 'password': self.password})
        self.repoDialog.mainWindowQt.updateData()

    def run(self):
        self.msgLabel.setStyleSheet('color:none')
        self.msgLabel.setText('Authenticating...')
        try:
            from netmiko import ConnectHandler
            self.repoDialog.mainWindowQt.connectHandler = ConnectHandler(ip=self.ip, username=self.username,
                                                                         password=self.password, device_type='linux')
            self.msgLabel.setText('Connected !')
            self.msgLabel.setStyleSheet('color:green')
            self.repoDialog.connectButton.setDisabled(True)
            self.repoDialog.mainWindowQt.cacheData['sync'] = 'connected'
        except:
            self.msgLabel.setText('Failed !')
            self.msgLabel.setStyleSheet('color:red')
            self.repoDialog.connectButton.setText('Reconnect')
            self.repoDialog.mainWindowQt.cacheData['sync'] = 'failed'
        self.repoDialog.mainWindowQt.updateData()


class SCPThread(QtCore.QThread):
    scpObj = QtCore.pyqtSignal(dict)

    def __init__(self, mainWindowQt, data):
        super().__init__()
        self.mainWindowQt = mainWindowQt
        self.data = data
        self.transferStatus = False

    def run(self):
        self.username = self.mainWindowQt.cacheData['repo']['username']
        self.password = self.mainWindowQt.cacheData['repo']['password']
        self.serverIp = self.mainWindowQt.cacheData['repo']['ip']
        if self.serverIp:
            try:
                from helpers import SCP
                scp = SCP(self.serverIp, self.username, self.password)
                self.scpObj.emit({'scp': scp})
                for path in self.data:
                    scp.transfer(**path)
                self.transferStatus = True
            except Exception as error:
                if re.search('Unable to connect', str(error)):
                    self.mainWindowQt.syncStatus.setText('UNREACHABLE')
                elif re.search('Authentication', str(error)):
                    self.mainWindowQt.syncStatus.setText('AUTH-FAILED')




