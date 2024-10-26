from PyQt5 import QtWidgets, QtCore, QtGui
import os
import re
import json
import functools
import shutil


class Scripts(QtWidgets.QWidget):
    def __init__(self, mainWindowQt):
        super().__init__()
        self.mainWindowQt = mainWindowQt
        self.PATH_SCRIPTS_DATA = os.path.join(self.mainWindowQt.PATH_USER_DIR, 'scripts.json')
        self.scriptsData = self.mainWindowQt.scriptsData
        self.layout = QtWidgets.QHBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(5)
        if not self.mainWindowQt.runtimeData.get('activeScript'): self.mainWindowQt.runtimeData['activeScript'] = ''
        self.scriptsListButtons = {}
        self.scriptOpenEdit = None
        self.setupUi()
        self.buildScript(self.scriptsData['scripts'])

    def setupUi(self):
        self.scriptListLayout = QtWidgets.QVBoxLayout()
        self.layout.addLayout(self.scriptListLayout)
        self.scriptListLayout.setContentsMargins(0, 0, 0, 0)
        self.scriptListLayout.setSpacing(5)

        self.scriptFilterView = QtWidgets.QLineEdit()
        self.scriptFilterView.setPlaceholderText('Filter..')
        self.scriptFilterView.setMaximumWidth(200)
        self.scriptFilterView.textChanged.connect(self.filterView)
        self.scriptListLayout.addWidget(self.scriptFilterView)

        self.scriptButtonWidget = QtWidgets.QWidget()
        self.scriptButtonWidget.setStyleSheet('background: #ffffff;')
        self.scriptListLayout.addWidget(self.scriptButtonWidget)
        self.scriptButtonsLayout = QtWidgets.QVBoxLayout(self.scriptButtonWidget)
        self.scriptButtonsLayout.setContentsMargins(2, 2, 2, 2)
        self.scriptButtonsLayout.setSpacing(1)
        self.scriptButtonsLayout.addItem(
            QtWidgets.QSpacerItem(0, 0, QtWidgets.QSizePolicy.Policy.Minimum, QtWidgets.QSizePolicy.Policy.Expanding))

        self.scriptViewLayout = QtWidgets.QVBoxLayout()
        self.layout.addLayout(self.scriptViewLayout)
        self.scriptViewLayout.setContentsMargins(0, 0, 0, 0)
        self.scriptViewLayout.setSpacing(5)

        self.scriptsActionsLayout = QtWidgets.QHBoxLayout()
        self.scriptsActionsLayout.setContentsMargins(0, 0, 0, 0)
        self.scriptsActionsLayout.setSpacing(5)
        self.scriptViewLayout.addLayout(self.scriptsActionsLayout)
        self.addScriptButton = QtWidgets.QPushButton()
        self.addScriptButton.setToolTip('Add')
        self.addScriptButton.setIcon(self.mainWindowQt.getIcon('add'))
        self.addScriptButton.setIconSize(QtCore.QSize(20, 20))
        self.addScriptButton.clicked.connect(self.openAddScriptDialog)
        self.scriptsActionsLayout.addWidget(self.addScriptButton)
        self.sfptButton = QtWidgets.QPushButton()
        self.sfptButton.setToolTip('Open Files')
        self.sfptButton.setIcon(self.mainWindowQt.getIcon('server'))
        self.sfptButton.setIconSize(QtCore.QSize(20, 20))
        self.sfptButton.clicked.connect(lambda: self.mainWindowQt.sftp(f'scripts/{self.activeScriptName}/'))
        self.scriptsActionsLayout.addWidget(self.sfptButton)
        self.editButton = QtWidgets.QPushButton()
        self.editButton.setToolTip('Edit')
        self.editButton.setIcon(self.mainWindowQt.getIcon('edit'))
        self.editButton.setIconSize(QtCore.QSize(20, 20))
        self.editButton.clicked.connect(self.formEdit)
        self.scriptsActionsLayout.addWidget(self.editButton)
        self.saveButton = QtWidgets.QPushButton()
        self.saveButton.setToolTip('Save')
        self.saveButton.setIcon(self.mainWindowQt.getIcon('save'))
        self.saveButton.setIconSize(QtCore.QSize(20, 20))
        self.saveButton.clicked.connect(self.saveScript)
        self.saveButton.setDisabled(True)
        self.scriptsActionsLayout.addWidget(self.saveButton)
        self.deleteButton = QtWidgets.QPushButton()
        self.deleteButton.setToolTip('Delete')
        self.deleteButton.setIcon(self.mainWindowQt.getIcon('delete'))
        self.deleteButton.setIconSize(QtCore.QSize(20, 20))
        self.deleteButton.clicked.connect(self.deleteScript)
        self.scriptsActionsLayout.addWidget(self.deleteButton)
        self.scriptsActionsLayout.addItem(
            QtWidgets.QSpacerItem(0, 0, QtWidgets.QSizePolicy.Policy.Expanding, QtWidgets.QSizePolicy.Policy.Minimum))

        self.scriptPropWidget = QtWidgets.QWidget()
        self.scriptPropWidget.setStyleSheet('background: #ffffff;')
        self.scriptViewLayout.addWidget(self.scriptPropWidget)
        self.scriptPropLayout = QtWidgets.QVBoxLayout(self.scriptPropWidget)
        self.scriptPropLayout.setSpacing(10)

        self.scriptTitleLayout = QtWidgets.QHBoxLayout()
        self.scriptTitleLayout.setContentsMargins(0, 0, 0, 0)
        self.scriptTitleLayout.setSpacing(15)
        self.scriptPropLayout.addLayout(self.scriptTitleLayout)
        self.scriptIconButton = QtWidgets.QPushButton()
        self.scriptIconButton.setToolTip('Change Icon')
        self.scriptIconButton.clicked.connect(self.getIconPath)
        self.scriptIconButton.setStyleSheet('QPushButton:hover {border-radius: 8px; border: 1px solid #b9b9b9;}')
        self.scriptIconButton.setFixedSize(QtCore.QSize(80, 80))
        self.scriptIconButton.setIconSize(QtCore.QSize(60, 60))
        self.scriptIconButton.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.scriptTitleLayout.addWidget(self.scriptIconButton)
        self.iconLabelRect = self.scriptIconButton.geometry()
        self.editIconLabelRect = QtCore.QRect(self.iconLabelRect.x() + 55, self.iconLabelRect.y() + 55,
                                              self.iconLabelRect.width() - 55, self.iconLabelRect.height() - 53)
        self.editIconLabel = QtWidgets.QLabel(self.scriptIconButton)
        self.editIconLabel.setStyleSheet('border-radius: 8px; background: #f0f0f0; padding: 2px;')
        self.editIconLabel.setGeometry(self.editIconLabelRect)
        self.editIconLabel.setFixedSize(QtCore.QSize(22, 22))
        self.editIconLabel.setScaledContents(True)
        self.editIconLabel.setPixmap(
            QtGui.QPixmap(os.path.join(os.path.dirname(os.path.dirname(__file__)), 'icons', 'edit.ico')))

        self.scriptTitle = QtWidgets.QLabel()
        self.scriptTitle.setText('Unknown')
        self.scriptTitle.setStyleSheet('font-size: 24pt')
        self.scriptTitleLayout.addWidget(self.scriptTitle)

        self.scriptBasicDetailsBox = QtWidgets.QGroupBox()
        self.scriptPropLayout.addWidget(self.scriptBasicDetailsBox)
        self.scriptBasicDetailsBox.setTitle('Basic Details')
        self.scriptBasicDetails = QtWidgets.QGridLayout(self.scriptBasicDetailsBox)
        self.scriptIdLabel = QtWidgets.QLabel()
        self.scriptIdLabel.setText('Uuid')
        self.scriptBasicDetails.addWidget(self.scriptIdLabel, 0, 0, 1, 1)
        self.scriptIdField = QtWidgets.QLabel()
        self.scriptIdField.setText('Unknown')
        self.scriptBasicDetails.addWidget(self.scriptIdField, 0, 1, 1, 1)
        self.scriptNameLabel = QtWidgets.QLabel()
        self.scriptNameLabel.setText('Name')
        self.scriptBasicDetails.addWidget(self.scriptNameLabel, 1, 0, 1, 1)
        self.scriptNameField = QtWidgets.QLineEdit()
        self.scriptNameField.setText('Unknown')
        self.scriptNameField.setReadOnly(True)
        self.scriptBasicDetails.addWidget(self.scriptNameField, 1, 1, 1, 1)
        self.scriptVersionLabel = QtWidgets.QLabel()
        self.scriptVersionLabel.setText('Version')
        self.scriptBasicDetails.addWidget(self.scriptVersionLabel, 2, 0, 1, 1)
        self.scriptVersionField = QtWidgets.QLineEdit()
        self.scriptVersionField.setText('Unknown')
        self.scriptVersionField.setReadOnly(True)
        self.scriptBasicDetails.addWidget(self.scriptVersionField, 2, 1, 1, 1)
        self.scriptAuthorLabel = QtWidgets.QLabel()
        self.scriptAuthorLabel.setText('Author')
        self.scriptBasicDetails.addWidget(self.scriptAuthorLabel, 3, 0, 1, 1)
        self.scriptAuthorField = QtWidgets.QLineEdit()
        self.scriptAuthorField.setText('Unknown')
        self.scriptAuthorField.setReadOnly(True)
        self.scriptBasicDetails.addWidget(self.scriptAuthorField, 3, 1, 1, 1)
        self.scriptTagsLabel = QtWidgets.QLabel()
        self.scriptTagsLabel.setText('Tags')
        self.scriptBasicDetails.addWidget(self.scriptTagsLabel, 4, 0, 1, 1)
        self.scriptTagsField = QtWidgets.QLineEdit()
        self.scriptTagsField.setText('Unknown')
        self.scriptTagsField.setReadOnly(True)
        self.scriptBasicDetails.addWidget(self.scriptTagsField, 4, 1, 1, 1)

        self.readmeBox = QtWidgets.QGroupBox()
        self.scriptPropLayout.addWidget(self.readmeBox)
        self.readmeBox.setTitle('Readme')
        self.readmeLayout = QtWidgets.QVBoxLayout(self.readmeBox)
        self.readmeLayout.setContentsMargins(10, 2, 10, 10)
        self.readmeText = QtWidgets.QTextEdit()
        self.readmeText.setReadOnly(True)
        self.readmeLayout.addWidget(self.readmeText)

    def filterView(self):
        searchKey = self.scriptFilterView.text()
        for scriptId, scriptProp in self.scriptsData['scripts'].items():
            if searchKey and not re.search(searchKey, scriptProp['name'], re.IGNORECASE):
                self.scriptsListButtons[scriptId].hide()
            else:
                self.scriptsListButtons[scriptId].show()

    def buildScript(self, scriptsData, layoutPostion=0):
        for scriptId, scriptProp in scriptsData.items():

            iconPath = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'icons', 'python.ico')
            if os.path.exists(os.path.join(self.mainWindowQt.PATH_SCRIPTS_DIR, f'{scriptProp["name"]}_icon.ico')):
                iconPath = os.path.join(self.mainWindowQt.PATH_SCRIPTS_DIR,
                                        f'{scriptProp["name"]}_icon.ico')
            icon = QtGui.QIcon()
            icon.addPixmap(QtGui.QPixmap(os.path.join('icons', iconPath)), QtGui.QIcon.Mode.Normal,
                           QtGui.QIcon.State.Off)

            readmeContent = 'No readme available'
            if os.path.exists(os.path.join(self.mainWindowQt.PATH_SCRIPTS_DIR, f'{scriptProp["name"]}_readme.md')):
                readmeContent = open(
                    os.path.join(self.mainWindowQt.PATH_SCRIPTS_DIR, f'{scriptProp["name"]}_readme.md')).read()

            self.scriptsData['scripts'][scriptId]['iconPath'] = iconPath
            self.scriptsData['scripts'][scriptId]['readmeContent'] = readmeContent

            name = scriptProp['name']
            button = QtWidgets.QPushButton()
            button.setFixedHeight(25)
            button.setIcon(icon)
            button.setText(name.title())
            button.clicked.connect(functools.partial(self.showScript, scriptId))
            self.scriptButtonsLayout.insertWidget(layoutPostion, button)
            self.scriptsListButtons[scriptId] = button
            layoutPostion += 1

        self.scriptButtonsLayout.addItem(
            QtWidgets.QSpacerItem(0, 0, QtWidgets.QSizePolicy.Policy.Minimum, QtWidgets.QSizePolicy.Policy.Expanding))

        if self.mainWindowQt.runtimeData['activeScript'] and self.scriptsData['scripts'].get(
                self.mainWindowQt.runtimeData['activeScript']):
            self.showScript(self.mainWindowQt.runtimeData['activeScript'])

        elif self.scriptsData['scripts']:
            self.showScript(next(iter(self.scriptsData['scripts'])))

    def showScript(self, _scriptId):

        if self.scriptOpenEdit:
            if self.cancelMessage() == QtWidgets.QMessageBox.StandardButton.Yes:
                self.formDisable()
            else:
                return

        for scriptId, scriptButton in self.scriptsListButtons.items():
            if _scriptId == scriptId:
                scriptButton.setStyleSheet('background-color: rgba(80, 232, 255, 50); text-align: left')
            else:
                scriptButton.setStyleSheet('background-color: none; text-align: left')

        self.scriptTitle.setText(self.scriptsData['scripts'][_scriptId]['name'].title())
        self.scriptIdField.setText(_scriptId)
        self.scriptNameField.setText(self.scriptsData['scripts'][_scriptId]['name'].title())
        self.scriptVersionField.setText(self.scriptsData['scripts'][_scriptId]['version'])
        self.scriptAuthorField.setText(self.scriptsData['scripts'][_scriptId]['author'])
        self.scriptTagsField.setText(', '.join(self.scriptsData['scripts'][_scriptId]['tags']))
        self.readmeText.setText(self.scriptsData['scripts'][_scriptId]['readmeContent'])
        icon = QtGui.QIcon()
        icon.addPixmap(QtGui.QPixmap(self.scriptsData['scripts'][_scriptId]['iconPath']))
        self.scriptIconButton.setIcon(icon)
        self.activeScriptName = self.scriptsData['scripts'][_scriptId]['name']

        self.mainWindowQt.runtimeData['activeScript'] = _scriptId

    def saveToRepo(self):
        dumpData = {'scripts': {}}
        pathList = []

        for scriptId, scriptProps in self.scriptsData['scripts'].items():
            dumpData['scripts'][scriptId] = {}
            dumpData['scripts'][scriptId]['name'] = scriptProps['name'].lower()
            dumpData['scripts'][scriptId]['version'] = scriptProps['version']
            dumpData['scripts'][scriptId]['author'] = scriptProps['author']
            dumpData['scripts'][scriptId]['tags'] = scriptProps['tags']

            if scriptProps.get('_readmeContent') and scriptProps['readmeContent'] != scriptProps['_readmeContent']:
                local = os.path.join(self.mainWindowQt.PATH_SCRIPTS_DIR, f'{scriptProps["name"].lower()}_readme.md')
                remote = f"{self.mainWindowQt.cacheData['repo']['directory']}scripts/{scriptProps['name'].lower()}/__readme__.md"
                path = {'local': local, 'remote': remote, 'direction': 'put'}
                pathList.append(path)
                with open(local, 'w') as readmeFile: readmeFile.write(scriptProps['_readmeContent'])

            if scriptProps.get('_iconPath') and scriptProps['iconPath'] != scriptProps['_iconPath']:
                local = scriptProps['_iconPath']
                remote = f"{self.mainWindowQt.cacheData['repo']['directory']}scripts/{scriptProps['name'].lower()}/__icon__.ico"
                path = {'local': local, 'remote': remote, 'direction': 'put'}
                pathList.append(path)

        json.dump(dumpData, open(self.PATH_SCRIPTS_DATA, 'w'), indent=4)
        local = os.path.join(self.PATH_SCRIPTS_DATA)
        remote = os.path.join(self.mainWindowQt.cacheData['repo']['directory'] + 'scripts.json')
        pathList.append({'local': local, 'remote': remote, 'direction': 'put'})

        self.updateScriptsThread = self.mainWindowQt.SCPThread(self.mainWindowQt, pathList)
        self.updateScriptsThread.start()
        self.updateScriptsThread.finished.connect(self.saveFinishEvent)

    def saveFinishEvent(self):
        self.mainWindowQt.refresh()

    def saveScript(self):
        scriptId = self.mainWindowQt.runtimeData['activeScript']
        self.scriptsData['scripts'][scriptId]['name'] = self.scriptNameField.text().lower()
        self.scriptsData['scripts'][scriptId]['version'] = self.scriptVersionField.text()
        self.scriptsData['scripts'][scriptId]['author'] = self.scriptAuthorField.text()
        self.scriptsData['scripts'][scriptId]['tags'] = self.scriptTagsField.text().split(', ')
        self.scriptsData['scripts'][scriptId]['_readmeContent'] = self.readmeText.toPlainText()
        self.saveToRepo()

    def formDisable(self):
        self.scriptNameField.setReadOnly(True)
        self.scriptVersionField.setReadOnly(True)
        self.scriptAuthorField.setReadOnly(True)
        self.scriptTagsField.setReadOnly(True)
        self.readmeText.setReadOnly(True)

        self.editButton.setDisabled(False)
        self.saveButton.setDisabled(True)
        self.deleteButton.setDisabled(False)
        self.scriptOpenEdit = False

    def formEdit(self):
        self.scriptNameField.setReadOnly(False)
        self.scriptVersionField.setReadOnly(False)
        self.scriptAuthorField.setReadOnly(False)
        self.scriptTagsField.setReadOnly(False)
        self.readmeText.setReadOnly(False)

        self.editButton.setDisabled(True)
        self.saveButton.setDisabled(False)
        self.deleteButton.setDisabled(True)
        self.scriptOpenEdit = True

    def cancelMessage(self):
        return (QtWidgets.QMessageBox.question(self, 'Scripts', 'Discard Changes!',
                                               QtWidgets.QMessageBox.StandardButton.Yes,
                                               QtWidgets.QMessageBox.StandardButton.No))

    def deleteScript(self):
        name = self.scriptsData['scripts'][self.mainWindowQt.runtimeData['activeScript']]['name']
        reply = QtWidgets.QMessageBox.question(self, 'Scritps', f'Delete "{name}"',
                                               QtWidgets.QMessageBox.StandardButton.Yes,
                                               QtWidgets.QMessageBox.StandardButton.No)
        if reply == QtWidgets.QMessageBox.StandardButton.Yes:
            self.scriptsData['scripts'].pop(self.mainWindowQt.runtimeData['activeScript'])
            self.scriptsListButtons[self.mainWindowQt.runtimeData['activeScript']].deleteLater()
            self.scriptsListButtons.pop(self.mainWindowQt.runtimeData['activeScript'])

            dumpData = {'scripts': {}}
            for scriptId, scriptProps in self.scriptsData['scripts'].items():
                dumpData['scripts'][scriptId] = {}
                dumpData['scripts'][scriptId]['name'] = scriptProps['name'].lower()
                dumpData['scripts'][scriptId]['version'] = scriptProps['version']
                dumpData['scripts'][scriptId]['author'] = scriptProps['author']
                dumpData['scripts'][scriptId]['tags'] = scriptProps['tags']

            json.dump(dumpData, open(self.PATH_SCRIPTS_DATA, 'w'), indent=4)
            local = os.path.join(self.PATH_SCRIPTS_DATA)
            remote = os.path.join(self.mainWindowQt.cacheData['repo']['directory'] + 'scripts.json')
            pathList = [{'local': local, 'remote': remote, 'direction': 'put'}]

            self.updateScriptsThread = self.mainWindowQt.SCPThread(self.mainWindowQt, pathList)
            self.updateScriptsThread.start()
            self.updateScriptsThread.finished.connect(self.saveFinishEvent)
            self.updateScriptsThread.scpObj.connect(lambda data: self.deleteRemoteDir(data, name))

    def deleteRemoteDir(self, data, name):
        cmd = f"rm -r {self.mainWindowQt.cacheData['repo']['directory']}scripts/{name}"
        data['scp'].exec_command(cmd)

    def getIconPath(self):
        scriptId = self.mainWindowQt.runtimeData['activeScript']
        iconPath = QtWidgets.QFileDialog().getOpenFileName()[0]
        if iconPath:
            self.formEdit()
            self.scriptsData['scripts'][scriptId]['_iconPath'] = iconPath
            icon = QtGui.QIcon()
            icon.addPixmap(QtGui.QPixmap(self.scriptsData['scripts'][scriptId]['_iconPath']))
            self.scriptIconButton.setIcon(icon)

    def openAddScriptDialog(self):
        self.addScriptDialog = AddScriptDialog(self.mainWindowQt)


class AddScriptDialog(QtWidgets.QDialog):
    def __init__(self, mainWindowQt):
        super().__init__(mainWindowQt)
        self.mainWindowQt = mainWindowQt
        self.PATH_SCRIPTS_DATA = os.path.join(self.mainWindowQt.PATH_USER_DIR, 'scripts.json')
        self.setWindowFlags(self.windowFlags() ^ QtCore.Qt.WindowType.WindowContextHelpButtonHint)
        self.setupUi()
        self.show()

    def setupUi(self):
        self.setMinimumSize(QtCore.QSize(500, 380))
        self.setWindowIcon(self.mainWindowQt.getIcon('add'))
        self.setWindowTitle('Add Script')
        self.layout = QtWidgets.QVBoxLayout(self)
        self.layout.setSpacing(30)

        self.formWidget = QtWidgets.QWidget(self)
        self.layout.addWidget(self.formWidget)
        self.formLayout = QtWidgets.QGridLayout(self.formWidget)
        self.formLayout.setContentsMargins(0, 0, 0, 0)
        self.formLayout.setVerticalSpacing(15)

        self.formData = {'0':
                             {'name': 'Directory',
                              'iconName': 'folder',
                              'row': 0,
                              'mandatory': True,
                              'placeholder': '__package__',
                              'type': 'filepath'
                              },
                         '1':
                             {'name': 'Main',
                              'iconName': 'python',
                              'row': 1,
                              'mandatory': True,
                              'placeholder': '__main__.py',
                              'type': 'filepath'
                              },
                         '2':
                             {'name': 'Version',
                              'iconName': 'version2',
                              'row': 2,
                              'mandatory': True,
                              'placeholder': '__version__',
                              'type': 'info'
                              },
                         '3':
                             {'name': 'Author',
                              'iconName': 'writer-male',
                              'row': 3,
                              'mandatory': False,
                              'placeholder': '__author__',
                              'type': 'info'
                              },
                         '4':
                             {'name': 'Tags',
                              'iconName': 'tags',
                              'row': 4,
                              'mandatory': False,
                              'placeholder': '__tags__',
                              'type': 'info'
                              },
                         '5':
                             {'name': 'Readme',
                              'iconName': 'about',
                              'row': 5,
                              'mandatory': False,
                              'placeholder': '__readme__.md',
                              'type': 'filepath'
                              },
                         '6':
                             {'name': 'Icon',
                              'iconName': 'image',
                              'row': 6,
                              'mandatory': False,
                              'placeholder': '__icon__.ico',
                              'type': 'filepath'
                              }
                         }

        for itemIndex, itemData in self.formData.items():
            self.addFormElement(**itemData)

        self.statusLabel = QtWidgets.QLabel(self)
        self.statusLabel.setText('Fill up the form and click Create')
        self.layout.addWidget(self.statusLabel)
        self.addButton = QtWidgets.QPushButton(self)
        self.addButton.setText('Add')
        self.addButton.setMaximumSize(QtCore.QSize(100, 16777215))
        self.addButton.clicked.connect(self.createScript)
        self.layout.addWidget(self.addButton)
        self.layout.addItem(
            QtWidgets.QSpacerItem(0, 0, QtWidgets.QSizePolicy.Policy.Minimum, QtWidgets.QSizePolicy.Policy.Expanding))

    def addFormElement(self, iconName, name, row, mandatory, placeholder, type):
        icon = QtWidgets.QLabel(self.formWidget)
        icon.setMinimumSize(QtCore.QSize(20, 20))
        icon.setMaximumSize(QtCore.QSize(20, 20))
        icon.setPixmap(QtGui.QPixmap(os.path.join(os.path.dirname(os.path.dirname(__file__)), 'icons', iconName)))
        icon.setScaledContents(True)
        self.formLayout.addWidget(icon, row, 0, 1, 1)

        nameLabel = QtWidgets.QLabel(self.formWidget)
        nameLabel.setText(name)
        self.formLayout.addWidget(nameLabel, row, 1, 1, 1)

        mandatoryLabel = QtWidgets.QLabel(self.formWidget)
        mandatoryLabel.setStyleSheet('color:red;')
        self.formLayout.addWidget(mandatoryLabel, row, 2, 1, 1)
        if mandatory:
            mandatoryLabel.setText('*')

        lineEdit = QtWidgets.QLineEdit(self.formWidget)
        lineEdit.setPlaceholderText(placeholder)
        self.formData[str(row)]['lineEdit'] = lineEdit
        self.formLayout.addWidget(lineEdit, row, 3, 1, 1)

        if type == 'filepath':
            filter = ''
            if re.search('\.\S+', placeholder):
                ext = re.search("\.\S+", placeholder).group(0)
                filter = f'(*{ext})'

            button = QtWidgets.QPushButton(self.formWidget)
            button.setMaximumSize(QtCore.QSize(100, 16777215))
            button.setIcon(self.mainWindowQt.getIcon('open'))
            button.setIconSize(QtCore.QSize(20, 20))
            button.clicked.connect(lambda: self.getPath(lineEdit, filter))
            self.formLayout.addWidget(button, row, 4, 1, 1)

    def getPath(self, lineEdit, filter):
        if filter:
            lineEdit.setText(QtWidgets.QFileDialog().getOpenFileName(filter=filter)[0])
        else:
            lineEdit.setText(QtWidgets.QFileDialog().getExistingDirectory())

    def createScript(self):
        self.scriptData = {}
        for itemIndex, itemData in self.formData.items():
            name = itemData['name'].lower()
            self.scriptData[name] = itemData['lineEdit'].text()

        os.rename(os.path.join(self.scriptData['directory'], os.path.basename(self.scriptData['main'])),
                  os.path.join(self.scriptData['directory'], '__main__.py'))

        remoteDir = f"{self.mainWindowQt.cacheData['repo']['directory']}scripts/{os.path.basename(self.scriptData['directory'].lower())}"

        pathList = []
        local = self.scriptData['directory']
        remote = remoteDir
        pathList.append({'local': local, 'remote': remote, 'direction': 'put'})

        if self.scriptData['readme']:
            local = self.scriptData['readme']
            remote = f"{remoteDir}/__readme__.md"
            pathList.append({'local': local, 'remote': remote, 'direction': 'put'})

        if self.scriptData['icon']:
            local = self.scriptData['icon']
            remote = f"{remoteDir}/__icon__.ico"
            pathList.append({'local': local, 'remote': remote, 'direction': 'put'})

        from uuid import uuid4
        scriptId = str(uuid4())
        scriptData = {}
        scriptData['name'] = os.path.basename(self.scriptData['directory'].lower())
        scriptData['version'] = self.scriptData['version']
        scriptData['author'] = self.scriptData['author']
        scriptData['tags'] = [tag.strip() for tag in self.scriptData['tags'].split(',')] if self.scriptData[
            'tags'] else ' '
        self.mainWindowQt.scriptsData['scripts'][scriptId] = scriptData

        dumpData = {'scripts': {}}
        for scriptId, scriptProps in self.mainWindowQt.scriptsData['scripts'].items():
            dumpData['scripts'][scriptId] = {}
            dumpData['scripts'][scriptId]['name'] = scriptProps['name']
            dumpData['scripts'][scriptId]['version'] = scriptProps['version']
            dumpData['scripts'][scriptId]['author'] = scriptProps['author']
            dumpData['scripts'][scriptId]['tags'] = scriptProps['tags']

        json.dump(dumpData, open(self.PATH_SCRIPTS_DATA, 'w'), indent=4)
        local = os.path.join(self.PATH_SCRIPTS_DATA)
        remote = os.path.join(self.mainWindowQt.cacheData['repo']['directory'] + 'scripts.json')
        pathList.append({'local': local, 'remote': remote, 'direction': 'put'})

        self.addScriptThread = self.mainWindowQt.SCPThread(self.mainWindowQt, pathList)
        self.addScriptThread.start()
        self.addScriptThread.finished.connect(self.saveFinishEvent)

    def saveFinishEvent(self):
        self.mainWindowQt.refresh()
        self.close()
