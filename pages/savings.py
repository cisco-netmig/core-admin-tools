from datetime import datetime

from PyQt5 import QtWidgets, QtChart, QtCore, QtGui
import xlsxwriter
import os
import datetime


class Savings(QtWidgets.QWidget):

    def __init__(self, mainWindowQt):
        super().__init__()
        self.mainWindowQt = mainWindowQt
        self.setStyleSheet(open(os.path.join(mainWindowQt.PATH_QSS, f"{mainWindowQt.runtimeData['theme']}.qss")).read())
        self.loggerData = mainWindowQt.loggerData
        self.scriptsData = mainWindowQt.scriptsData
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
        self.chartLayout = QtWidgets.QVBoxLayout()
        self.chartLayout.setContentsMargins(0, 0, 0, 0)
        self.chartLayout.setSpacing(5)
        self.viewerLayout.addLayout(self.chartLayout)

        self.refactorData()
        self.setupBarChart()
        self.setupPieChart()
        self.setupTable()
        self.setupActions()

    def refactorData(self):
        self.refactoredData = {}
        for item in self.loggerData['savings']:
            year = item[0].strftime('%Y')
            month = item[0].strftime('%b')
            script = item[2]
            if not self.refactoredData.get(year): self.refactoredData[year] = {'barChart': {}, 'pieChart': {},
                                                                               'table': {}}
            if not self.refactoredData[year]['barChart'].get(month): self.refactoredData[year]['barChart'][month] = 0
            if not self.refactoredData[year]['pieChart'].get(script): self.refactoredData[year]['pieChart'][script] = 0
            self.refactoredData[year]['barChart'][month] += int(item[3]) / 60
            self.refactoredData[year]['pieChart'][script] += int(item[3]) / 60

            if not self.refactoredData[year]['table'].get(script):
                self.refactoredData[year]['table'][script] = [script, 'unknown', 'unknown', 0]
                for scriptId, scriptProp in self.scriptsData['scripts'].items():
                    if scriptProp['name'] == script.lower():
                        self.refactoredData[year]['table'][script] = [script, scriptProp['version'],
                                                                      ', '.join(scriptProp['tags']), 0]

            self.refactoredData[year]['table'][script][3] += int(item[3]) / 60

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

    def setupBarChart(self):
        self.barChart = TimeWiseSavingsChart(self.mainWindowQt)
        self.chartLayout.addWidget(self.barChart.view)
        if self.refactoredData:
            self.barChart.updateData(self.refactoredData.get(next(iter(self.refactoredData)))['barChart'])

    def setupPieChart(self):
        self.pieChart = ScriptWiseChart(self.mainWindowQt)
        self.chartLayout.addWidget(self.pieChart.view)
        if self.refactoredData:
            self.pieChart.updateData(self.refactoredData.get(next(iter(self.refactoredData)))['pieChart'])

    def setupTable(self):
        self.table = DataTable()
        self.viewerLayout.addWidget(self.table)
        if self.refactoredData:
            self.table.updateData(self.refactoredData.get(next(iter(self.refactoredData)))['table'])

    def yearChanged(self):
        data = self.refactoredData.get(self.yearSelection.currentText())
        self.barChart.updateData(data['barChart'])
        self.pieChart.updateData(data['pieChart'])
        self.table.updateData(data['table'])

    def exportExcel(self):
        filePath = os.path.join(self.mainWindowQt.PATH_USER_DIR, 'reports',
                                f'Savings_{datetime.datetime.now().strftime("%Y-%m-%d_%H.%M")}.xlsx')
        workbook = xlsxwriter.Workbook(filePath)
        savingsWorksheet = workbook.add_worksheet('Savings')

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

        savingsWorksheetColumns = [{'header': 'Timestamp', 'format': timestampFormat, 'header_format': headerFormat},
                                   {'header': 'User', 'format': bodyFormat, 'header_format': headerFormat},
                                   {'header': 'Script', 'format': bodyFormat, 'header_format': headerFormat},
                                   {'header': 'Savings', 'format': bodyFormat, 'header_format': headerFormat}
                                   ]
        savingsWorksheetTableArgs = {'data': self.loggerData['savings'],
                                     'header_row': True,
                                     'autofilter': True,
                                     'columns': savingsWorksheetColumns,
                                     'style': None
                                     }
        savingsWorksheet.add_table(0, 0, len(self.loggerData['savings']), len(savingsWorksheetColumns) - 1,
                                   savingsWorksheetTableArgs)
        savingsWorksheet.set_column(0, len(savingsWorksheetColumns) - 1, 15)

        workbook.close()

        self.mainWindowQt.openPathEvent(filePath)


class TimeWiseSavingsChart(QtChart.QChart):

    def __init__(self, mainWindowQt):
        super().__init__()
        self.mainWindowQt = mainWindowQt
        self.layout().setContentsMargins(0, 0, 0, 0)
        self.setBackgroundRoundness(0)
        self.setTheme(QtChart.QChart.ChartThemeDark) if self.mainWindowQt.runtimeData['theme'] == 'dark' else None
        self.setTitle('Monthy savings per year')
        self.legend().setVisible(True)

        self.legend().setAlignment(QtCore.Qt.AlignBottom)
        self.setAnimationOptions(QtChart.QChart.SeriesAnimations)

        self.set = QtChart.QBarSet('Cisco')
        self.series = QtChart.QBarSeries()
        self.series.append(self.set)
        self.addSeries(self.series)

        self.xAxis = QtChart.QBarCategoryAxis()
        self.addAxis(self.xAxis, QtCore.Qt.AlignBottom)
        self.series.attachAxis(self.xAxis)

        self.yAxis = QtChart.QValueAxis()
        self.yAxis.setRange(0, 40)
        self.addAxis(self.yAxis, QtCore.Qt.AlignLeft)
        self.series.attachAxis(self.yAxis)

        self.view = QtChart.QChartView(self)
        self.view.setRenderHint(QtGui.QPainter.Antialiasing)

        self.font = QtGui.QFont()
        self.font.setFamily('Signika Medium')
        self.font.setPointSize(9)
        self.setTitleFont(self.font)
        self.legend().setFont(self.font)
        self.xAxis.setLabelsFont(self.font)
        self.yAxis.setLabelsFont(self.font)

    def updateData(self, data):
        self.xAxis.clear()
        self.set.remove(0, self.set.count())
        categories, savings = list(data.keys()), list(data.values())
        self.xAxis.append(categories)
        self.set.append(savings)


class ScriptWiseChart(QtChart.QChart):

    def __init__(self, mainWindowQt):
        super().__init__()
        self.mainWindowQt = mainWindowQt
        self.layout().setContentsMargins(0, 0, 0, 0)
        self.setBackgroundRoundness(0)
        self.setTheme(QtChart.QChart.ChartThemeDark) if self.mainWindowQt.runtimeData['theme'] == 'dark' else None
        self.series = QtChart.QPieSeries()
        self.setAnimationOptions(QtChart.QChart.SeriesAnimations)

        self.addSeries(self.series)
        self.setTitle('Scriptwise savings per year')

        self.legend().setVisible(True)
        self.legend().setAlignment(QtCore.Qt.AlignBottom)

        self.view = QtChart.QChartView(self)
        self.view.setRenderHint(QtGui.QPainter.Antialiasing)

        self.font = QtGui.QFont()
        self.font.setFamily('Signika Medium')
        self.font.setPointSize(9)
        self.setTitleFont(self.font)
        self.legend().setFont(self.font)

    def updateData(self, data):
        self.series.clear()
        for script, savings in data.items():
            slice = self.series.append(script, savings)
            slice.setLabelFont(self.font)
            slice.setLabelVisible(True)


class DataTable(QtWidgets.QTableWidget):

    def __init__(self):
        super().__init__()
        self.setColumnCount(4)
        self.setHorizontalHeaderLabels(['Script', 'Version', 'Tags', 'Savings'])
        self.horizontalHeader().setHighlightSections(False)
        self.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        self.setSortingEnabled(True)
        self.setColumnWidth(0, 200)
        self.setColumnWidth(1, 100)
        self.setColumnWidth(2, 400)
        self.setColumnWidth(3, 100)
        self.verticalHeader().setVisible(False)
        self.horizontalHeader().setStretchLastSection(True)

    def updateData(self, data):
        self.setRowCount(0)
        for datapoint in data.values():
            row = self.rowCount()
            self.insertRow(row)
            self.setItem(row, 0, QtWidgets.QTableWidgetItem(datapoint[0]))
            self.setItem(row, 1, QtWidgets.QTableWidgetItem(datapoint[1]))
            self.setItem(row, 2, QtWidgets.QTableWidgetItem(datapoint[2]))
            self.setItem(row, 3, QtWidgets.QTableWidgetItem(str(round(datapoint[3], 2))))
