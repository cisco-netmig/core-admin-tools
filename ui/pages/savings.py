"""
Savings Page Module
--------------------

This module defines the Savings page within the application, which displays
various visual representations of savings data through charts, tables, and
export functionalities. The page allows users to view savings data by year
and script, with interactive bar and pie charts, as well as a data table.
Additionally, users can export the data to an Excel file.

Modules:
    - Savings: Main widget displaying savings data in charts and table.
    - TimeWiseSavingsChart: A bar chart to visualize monthly savings per year.
    - ScriptWiseChart: A pie chart to visualize script-wise savings per year.
    - DataTable: A table widget to display the savings data for scripts.

Features:
    - Displays savings data in monthly bar charts and script-wise pie charts.
    - Allows users to select a specific year to filter the data.
    - Exports the displayed savings data into an Excel file.
"""

from PyQt5 import QtWidgets, QtChart, QtCore, QtGui
import xlsxwriter
import os
import datetime

class Savings(QtWidgets.QWidget):
    """Savings page displaying charts, table, and export option."""

    def __init__(self, mainwindow):
        super().__init__(mainwindow)
        self.mainwindow = mainwindow
        self.cache = mainwindow.cache
        self.layout = QtWidgets.QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(5)
        self.setup_ui()

    def setup_ui(self):
        """Build page layout."""
        self.actions_layout = QtWidgets.QHBoxLayout()
        self.viewer_layout = QtWidgets.QHBoxLayout()
        self.chart_layout = QtWidgets.QVBoxLayout()

        for layout in (self.actions_layout, self.viewer_layout, self.chart_layout):
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setSpacing(5)

        self.layout.addLayout(self.actions_layout)
        self.layout.addLayout(self.viewer_layout)
        self.viewer_layout.addLayout(self.chart_layout)

        self.refactor_data()
        self.setup_bar_chart()
        self.setup_pie_chart()
        self.setup_table()
        self.setup_actions()

    def refactor_data(self):
        """Prepare logger data for charts and table."""
        self.refactored_data = {}
        for timestamp, user, script, seconds in self.cache['savings']:
            year = timestamp.strftime('%Y')
            month = timestamp.strftime('%b')
            minutes = int(seconds) / 60
            year_data = self.refactored_data.setdefault(year, {'bar_chart': {}, 'pie_chart': {}, 'table': {}})
            year_data['bar_chart'][month] = year_data['bar_chart'].get(month, 0) + minutes
            year_data['pie_chart'][script] = year_data['pie_chart'].get(script, 0) + minutes

            if script not in year_data['table']:
                year_data['table'][script] = [script, 'unknown', 'unknown', 0]
                for script_id, script_prop in self.scripts.items():
                    if script_prop['name'] == script.lower():
                        year_data['table'][script] = [
                            script, script_prop['version'], ', '.join(script_prop['tags']), 0
                        ]
            year_data['table'][script][3] += minutes

    def setup_actions(self):
        """Setup year selector and export button."""
        self.year_selection = QtWidgets.QComboBox()
        self.year_selection.addItems(self.refactored_data.keys())
        self.year_selection.setFixedSize(150, 25)
        self.year_selection.currentIndexChanged.connect(self.year_changed)

        self.export_button = QtWidgets.QPushButton()
        self.export_button.setToolTip('Export')
        self.export_button.setIcon(self.mainwindow.get_icon('xls'))
        self.export_button.setIconSize(QtCore.QSize(20, 20))
        self.export_button.clicked.connect(self.export_excel)

        self.actions_layout.addWidget(self.year_selection)
        self.actions_layout.addWidget(self.export_button)
        self.actions_layout.addItem(QtWidgets.QSpacerItem(0, 0, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum))

    def setup_bar_chart(self):
        """Setup time-wise bar chart."""
        self.bar_chart = TimeWiseSavingsChart(self.mainwindow)
        self.chart_layout.addWidget(self.bar_chart.view)
        if self.refactored_data:
            first_year = next(iter(self.refactored_data))
            self.bar_chart.update_data(self.refactored_data[first_year]['bar_chart'])

    def setup_pie_chart(self):
        """Setup script-wise pie chart."""
        self.pie_chart = ScriptWiseChart(self.mainwindow)
        self.chart_layout.addWidget(self.pie_chart.view)
        if self.refactored_data:
            first_year = next(iter(self.refactored_data))
            self.pie_chart.update_data(self.refactored_data[first_year]['pie_chart'])

    def setup_table(self):
        """Setup savings data table."""
        self.table = DataTable()
        self.viewer_layout.addWidget(self.table)
        if self.refactored_data:
            first_year = next(iter(self.refactored_data))
            self.table.update_data(self.refactored_data[first_year]['table'])

    def year_changed(self):
        """Handle year selection change."""
        year = self.year_selection.currentText()
        data = self.refactored_data.get(year, {'bar_chart': {}, 'pie_chart': {}, 'table': {}})
        self.bar_chart.update_data(data['bar_chart'])
        self.pie_chart.update_data(data['pie_chart'])
        self.table.update_data(data['table'])

    def export_excel(self):
        """Export savings data to Excel."""
        os.makedirs(self.mainwindow.PATH_REPORTS, exist_ok=True)
        file_path = os.path.join(self.mainwindow.PATH_REPORTS, f'Savings_{datetime.datetime.now().strftime("%Y-%m-%d_%H.%M")}.xlsx')

        workbook = xlsxwriter.Workbook(file_path)
        worksheet = workbook.add_worksheet('Savings')

        header_format = workbook.add_format({'font_name': 'Segoe UI', 'font_color': '#ffffff', 'bg_color': '#1f4e78', 'font_size': 10, 'align': 'left', 'valign': 'top'})
        body_format = workbook.add_format({'font_name': 'Segoe UI', 'font_size': 10, 'text_wrap': True, 'align': 'left', 'valign': 'top'})
        timestamp_format = workbook.add_format({'font_name': 'Segoe UI', 'font_size': 10, 'align': 'left', 'valign': 'top', 'num_format': 'dd-mmm-yyyy'})

        columns = [
            {'header': 'Timestamp', 'format': timestamp_format, 'header_format': header_format},
            {'header': 'User', 'format': body_format, 'header_format': header_format},
            {'header': 'Script', 'format': body_format, 'header_format': header_format},
            {'header': 'Savings', 'format': body_format, 'header_format': header_format}
        ]

        worksheet.add_table(0, 0, len(self.cache['savings']), len(columns) - 1, {
            'data': self.cache['savings'],
            'header_row': True,
            'autofilter': True,
            'columns': columns,
            'style': None
        })
        worksheet.set_column(0, len(columns) - 1, 15)
        workbook.close()

        self.mainwindow.open_path(file_path)


class TimeWiseSavingsChart(QtChart.QChart):
    """Bar chart for monthly savings."""

    def __init__(self, mainwindow):
        super().__init__()
        self.mainwindow = mainwindow
        self.setup_chart()

    def setup_chart(self):
        self.layout().setContentsMargins(0, 0, 0, 0)
        self.setBackgroundRoundness(0)
        self.setTheme(QtChart.QChart.ChartThemeDark if self.mainwindow.runtime['theme'] == 'dark' else QtChart.QChart.ChartThemeLight)
        self.setTitle('Monthly savings per year')
        self.legend().setVisible(True)
        self.legend().setAlignment(QtCore.Qt.AlignBottom)
        self.setAnimationOptions(QtChart.QChart.SeriesAnimations)

        self.set = QtChart.QBarSet('Cisco')
        self.series = QtChart.QBarSeries()
        self.series.append(self.set)
        self.addSeries(self.series)

        self.x_axis = QtChart.QBarCategoryAxis()
        self.y_axis = QtChart.QValueAxis()
        self.addAxis(self.x_axis, QtCore.Qt.AlignBottom)
        self.addAxis(self.y_axis, QtCore.Qt.AlignLeft)
        self.series.attachAxis(self.x_axis)
        self.series.attachAxis(self.y_axis)
        self.y_axis.setRange(0, 40)

        self.font = QtGui.QFont('Signika Medium', 9)
        self.setTitleFont(self.font)
        self.legend().setFont(self.font)
        self.x_axis.setLabelsFont(self.font)
        self.y_axis.setLabelsFont(self.font)

        self.view = QtChart.QChartView(self)
        self.view.setRenderHint(QtGui.QPainter.Antialiasing)

    def update_data(self, data):
        """Update bar chart with given data."""
        self.x_axis.clear()
        self.set.remove(0, self.set.count())
        self.x_axis.append(list(data.keys()))
        self.set.append(list(data.values()))


class ScriptWiseChart(QtChart.QChart):
    """Pie chart for script-wise savings."""

    def __init__(self, mainwindow):
        super().__init__()
        self.mainwindow = mainwindow
        self.setup_chart()

    def setup_chart(self):
        self.layout().setContentsMargins(0, 0, 0, 0)
        self.setBackgroundRoundness(0)
        self.setTheme(QtChart.QChart.ChartThemeDark if self.mainwindow.runtime['theme'] == 'dark' else QtChart.QChart.ChartThemeLight)
        self.setTitle('Scriptwise savings per year')
        self.legend().setVisible(True)
        self.legend().setAlignment(QtCore.Qt.AlignBottom)
        self.setAnimationOptions(QtChart.QChart.SeriesAnimations)

        self.series = QtChart.QPieSeries()
        self.addSeries(self.series)

        self.font = QtGui.QFont('Signika Medium', 9)
        self.legend().setFont(self.font)
        self.setTitleFont(self.font)

        self.view = QtChart.QChartView(self)
        self.view.setRenderHint(QtGui.QPainter.Antialiasing)

    def update_data(self, data):
        """Update pie chart with given data."""
        self.series.clear()
        for script, savings in data.items():
            slice = self.series.append(script, savings)
            slice.setLabelFont(self.font)
            slice.setLabelVisible(True)


class DataTable(QtWidgets.QTableWidget):
    """Table widget to display script savings."""

    def __init__(self):
        super().__init__()
        self.setup_table()

    def setup_table(self):
        """Setup table columns and properties."""
        self.setColumnCount(4)
        self.setHorizontalHeaderLabels(['Script', 'Version', 'Tags', 'Savings'])
        self.horizontalHeader().setHighlightSections(False)
        self.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        self.setSortingEnabled(True)
        self.verticalHeader().setVisible(False)
        self.horizontalHeader().setStretchLastSection(True)

        self.setColumnWidth(0, 200)
        self.setColumnWidth(1, 100)
        self.setColumnWidth(2, 400)
        self.setColumnWidth(3, 100)

    def update_data(self, data):
        """Update table with new data."""
        self.setRowCount(0)
        for script, props in data.items():
            row = self.rowCount()
            self.insertRow(row)
            for col, value in enumerate(props):
                self.setItem(row, col, QtWidgets.QTableWidgetItem(str(round(value, 2)) if isinstance(value, float) else str(value)))
