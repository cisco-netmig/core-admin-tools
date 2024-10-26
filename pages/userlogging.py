from PyQt5 import QtWidgets, QtCore
import xlsxwriter
import re
import os
import datetime


class UserLogging(QtWidgets.QWidget):

    def __init__(self, mainWindowQt):
        super().__init__()
        self.mainWindowQt = mainWindowQt
        self.data = mainWindowQt.loggerData
        self.layout = QtWidgets.QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(5)
        self.setupUi()

    def setupUi(self):
        self.actionsLayout = QtWidgets.QHBoxLayout()
        self.actionsLayout.setContentsMargins(0, 0, 0, 0)
        self.actionsLayout.setSpacing(5)
        self.layout.addLayout(self.actionsLayout)

        self.viewerLayout = QtWidgets.QHBoxLayout()
        self.viewerLayout.setContentsMargins(0, 0, 0, 0)
        self.viewerLayout.setSpacing(5)
        self.layout.addLayout(self.viewerLayout)

        self.refactorData()
        self.setupTable()
        self.setupActions()

    def refactorData(self):
        self.refactoredData = {}
        for item in self.data['logger']:
            year = item[0].strftime('%Y')
            if not self.refactoredData.get(year): self.refactoredData[year] = []
            self.refactoredData[year].append(item)

    def setupActions(self):
        self.yearSelection = QtWidgets.QComboBox(self)
        self.yearSelection.addItems(list(self.refactoredData.keys()))
        self.yearSelection.setFixedSize(QtCore.QSize(100, 25))
        self.yearSelection.currentIndexChanged.connect(self.yearChanged)
        self.actionsLayout.addWidget(self.yearSelection)
        self.exportButton = QtWidgets.QPushButton()
        self.exportButton.setToolTip('Export')
        self.exportButton.setIcon(self.mainWindowQt.getIcon('xls'))
        self.exportButton.setIconSize(QtCore.QSize(20, 20))
        self.exportButton.clicked.connect(self.exportExcel)
        self.actionsLayout.addWidget(self.exportButton)
        self.actionsLayout.addItem(
            QtWidgets.QSpacerItem(0, 0, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum))

    def setupTable(self):
        self.table = DataTable()
        self.viewerLayout.addWidget(self.table)
        if self.refactoredData:
            self.table.updateData(self.refactoredData.get(next(iter(self.refactoredData))))

    def yearChanged(self):
        data = self.refactoredData.get(self.yearSelection.currentText())
        self.table.updateData(data)

    def exportExcel(self):
        filePath = os.path.join(self.mainWindowQt.PATH_USER_DIR, 'reports',
                                f'Logging_{datetime.datetime.now().strftime("%Y-%m-%d_%H.%M")}.xlsx')
        workbook = xlsxwriter.Workbook(filePath)
        loggingWorksheet = workbook.add_worksheet('Logging')

        headerFormat = workbook.add_format({'font_name': 'Segoe UI',
                                            'font_color': '#ffffff',
                                            'bg_color': '#1f4e78',
                                            'font_size': 10,
                                            'align': 'left',
                                            'valign': 'top'
                                            })
        bodyFormat = workbook.add_format({'font_name': 'Segoe UI',
                                          'text_wrap': True,
                                          'font_size': 10,
                                          'align': 'left',
                                          'valign': 'top'
                                          })
        timestampFormat = workbook.add_format({'font_name': 'Segoe UI',
                                               'font_size': 10,
                                               'align': 'left',
                                               'valign': 'top',
                                               'num_format': 'dd-mmm-yyyy'
                                               })

        loggingWorksheetColumns = [{'header': 'Timestamp', 'format': timestampFormat, 'header_format': headerFormat},
                                   {'header': 'User', 'format': bodyFormat, 'header_format': headerFormat},
                                   {'header': 'Level', 'format': bodyFormat, 'header_format': headerFormat},
                                   {'header': 'Module', 'format': bodyFormat, 'header_format': headerFormat},
                                   {'header': 'Message', 'format': bodyFormat, 'header_format': headerFormat}
                                   ]
        loggingWorksheetTableArgs = {'data': self.data['logger'],
                                     'header_row': True,
                                     'autofilter': True,
                                     'columns': loggingWorksheetColumns,
                                     'style': None
                                     }
        loggingWorksheet.add_table(0, 0, len(self.data['logger']), len(loggingWorksheetColumns) - 1,
                                   loggingWorksheetTableArgs)
        loggingWorksheet.set_column(0, len(loggingWorksheetColumns) - 2, 15)
        loggingWorksheet.set_column(len(loggingWorksheetColumns) - 1, len(loggingWorksheetColumns) - 1, 150)

        workbook.close()

        self.mainWindowQt.openPathEvent(filePath)


class DataTable(QtWidgets.QTableWidget):

    def __init__(self):
        super().__init__()
        self.setColumnCount(5)
        self.setStyleSheet('border:none;')
        self.setHorizontalHeaderLabels(['Timestamp', 'User', 'Level', 'Module', 'Message'])
        self.horizontalHeader().setHighlightSections(False)
        self.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        self.setColumnWidth(0, 200)
        self.setColumnWidth(1, 100)
        self.setColumnWidth(2, 100)
        self.setColumnWidth(3, 100)
        self.setColumnWidth(4, 100)
        self.verticalHeader().setVisible(False)
        self.horizontalHeader().setStretchLastSection(True)
        self.addFilterRow()

    def addFilterRow(self):
        row = self.rowCount()
        self.insertRow(row)
        self.filters = {}
        self.data = []
        for column in range(self.columnCount()):
            filter = QtWidgets.QLineEdit()
            filter.setStyleSheet('border: 1px solid grey')
            filter.setPlaceholderText('Filter..')
            filter.textChanged.connect(lambda: self.updateData(self.data))
            self.setCellWidget(row, column, filter)
            self.filters[column] = filter

    def updateData(self, data):
        self.data = data
        self.setRowCount(1)
        for datapoint in data:
            match = True
            for column in self.filters:
                pattern = self.filters[column].text()
                string = datapoint[column].strftime('%Y-%m-%d %H:%M') if column == 0 else datapoint[column]
                if not re.search(pattern, string, re.IGNORECASE):
                    match = False
                    break

            if match:
                row = self.rowCount()
                self.insertRow(row)
                self.setItem(row, 0, QtWidgets.QTableWidgetItem(datapoint[0].strftime('%Y-%m-%d %H:%M')))
                self.item(row, 0).setFlags(self.item(row, 0).flags() & ~QtCore.Qt.ItemFlag.ItemIsSelectable)
                self.item(row, 0).setTextAlignment(QtCore.Qt.AlignTop)

                self.setItem(row, 1, QtWidgets.QTableWidgetItem(datapoint[1]))
                self.item(row, 1).setFlags(self.item(row, 1).flags() & ~QtCore.Qt.ItemFlag.ItemIsSelectable)
                self.item(row, 1).setTextAlignment(QtCore.Qt.AlignTop)

                self.setItem(row, 2, QtWidgets.QTableWidgetItem(datapoint[2]))
                self.item(row, 2).setFlags(self.item(row, 2).flags() & ~QtCore.Qt.ItemFlag.ItemIsSelectable)
                self.item(row, 2).setTextAlignment(QtCore.Qt.AlignTop)

                self.setItem(row, 3, QtWidgets.QTableWidgetItem(datapoint[3]))
                self.item(row, 3).setFlags(self.item(row, 3).flags() & ~QtCore.Qt.ItemFlag.ItemIsSelectable)
                self.item(row, 3).setTextAlignment(QtCore.Qt.AlignTop)

                self.setItem(row, 4, QtWidgets.QTableWidgetItem(datapoint[4]))
                self.item(row, 4).setFlags(self.item(row, 4).flags() & ~QtCore.Qt.ItemFlag.ItemIsSelectable)
                self.item(row, 4).setTextAlignment(QtCore.Qt.AlignTop)

                if len(self.item(row, 4).text().splitlines()) > 1:
                    self.setRowHeight(row, len(self.item(row, 4).text().splitlines()) * 20)
