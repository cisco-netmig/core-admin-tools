"""
User Logging Page Module
-------------------------

This module provides a widget for logging and exporting user activity within
the application. It allows users to view and filter activity logs by year,
displayed in a table format, and provides the option to export the logs to an
Excel file.

Features:
    - Displays user activity logs in a table with filters for each column.
    - Allows users to filter log data based on various criteria.
    - Provides the ability to select logs by year using a combo box.
    - Exports filtered logs to an Excel file for reporting and analysis.

Classes:
    - UserLogging: A widget that manages the display and export of user activity logs.
    - DataTable: A table widget that displays log data with filtering functionality.

Functionality:
    - The `UserLogging` class handles data refactoring by year and creates
      a table view for displaying logs.
    - Users can select a specific year to view related logs.
    - The logs can be exported to an Excel file with formatting and autofilter.
    - The `DataTable` class allows interactive filtering on each column of log data.
"""

from PyQt5 import QtWidgets, QtCore
import xlsxwriter
import re
import os
import datetime


class UserLogging(QtWidgets.QWidget):
    """Widget for logging user activity and exporting logs to Excel."""

    def __init__(self, mainwindow):
        """Initialize the logging widget with the provided main window."""
        super().__init__(mainwindow)
        self.mainwindow = mainwindow
        self.cache = mainwindow.cache.copy()
        self.layout = QtWidgets.QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(5)
        self.setup_ui()

    def setup_ui(self):
        """Setup the UI components for actions and table viewer."""
        self.actions_layout = QtWidgets.QHBoxLayout()
        self.actions_layout.setContentsMargins(0, 0, 0, 0)
        self.actions_layout.setSpacing(5)
        self.layout.addLayout(self.actions_layout)

        self.viewer_layout = QtWidgets.QHBoxLayout()
        self.viewer_layout.setContentsMargins(0, 0, 0, 0)
        self.viewer_layout.setSpacing(5)
        self.layout.addLayout(self.viewer_layout)

        self.refactor_data()
        self.setup_table()
        self.setup_actions()

    def refactor_data(self):
        """Refactor the log data by year."""
        self.refactored_data = {}
        for item in self.cache['logger']:
            date_time = datetime.datetime.strptime(item[0], "%Y-%m-%dT%H:%M:%S")
            year = date_time.strftime('%Y')
            if year not in self.refactored_data:
                self.refactored_data[year] = []
            self.refactored_data[year].append(item)

    def setup_actions(self):
        """Setup the actions such as year selection and export button."""
        self.year_selection = QtWidgets.QComboBox(self)
        self.year_selection.addItems(list(self.refactored_data.keys()))
        self.year_selection.setFixedSize(QtCore.QSize(150, 25))
        self.year_selection.currentIndexChanged.connect(self.year_changed)
        self.actions_layout.addWidget(self.year_selection)

        self.export_button = QtWidgets.QPushButton()
        self.export_button.setToolTip('Export')
        self.export_button.setIcon(self.mainwindow.get_icon('xls'))
        self.export_button.setIconSize(QtCore.QSize(20, 20))
        self.export_button.clicked.connect(self.export_excel)
        self.actions_layout.addWidget(self.export_button)

        self.actions_layout.addItem(
            QtWidgets.QSpacerItem(0, 0, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum))

    def setup_table(self):
        """Setup the table to display the log data."""
        self.table = DataTable()
        self.viewer_layout.addWidget(self.table)
        if self.refactored_data:
            self.table.update_data(self.refactored_data.get(next(iter(self.refactored_data))))

    def year_changed(self):
        """Handle year selection change and update table data."""
        data = self.refactored_data.get(self.year_selection.currentText())
        self.table.update_data(data)

    def export_excel(self):
        """Export the log data to an Excel file."""
        file_path = os.path.join(self.mainwindow.PATH_USER_DIR, 'reports',
                                 f'Logging_{datetime.datetime.now().strftime("%Y-%m-%d_%H.%M")}.xlsx')
        workbook = xlsxwriter.Workbook(file_path)
        logging_worksheet = workbook.add_worksheet('Logging')

        header_format = workbook.add_format({'font_name': 'Segoe UI',
                                             'font_color': '#ffffff',
                                             'bg_color': '#1f4e78',
                                             'font_size': 10,
                                             'align': 'left',
                                             'valign': 'top'})
        body_format = workbook.add_format({'font_name': 'Segoe UI',
                                           'text_wrap': True,
                                           'font_size': 10,
                                           'align': 'left',
                                           'valign': 'top'})
        timestamp_format = workbook.add_format({'font_name': 'Segoe UI',
                                                 'font_size': 10,
                                                 'align': 'left',
                                                 'valign': 'top',
                                                 'num_format': 'dd-mmm-yyyy'})

        logging_worksheet_columns = [{'header': 'Timestamp', 'format': timestamp_format, 'header_format': header_format},
                                     {'header': 'User', 'format': body_format, 'header_format': header_format},
                                     {'header': 'Level', 'format': body_format, 'header_format': header_format},
                                     {'header': 'Module', 'format': body_format, 'header_format': header_format},
                                     {'header': 'Message', 'format': body_format, 'header_format': header_format}]

        logging_worksheet_table_args = {'data': self.cache['logger'],
                                        'header_row': True,
                                        'autofilter': True,
                                        'columns': logging_worksheet_columns,
                                        'style': None}
        logging_worksheet.add_table(0, 0, len(self.cache['logger']), len(logging_worksheet_columns) - 1,
                                    logging_worksheet_table_args)
        logging_worksheet.set_column(0, len(logging_worksheet_columns) - 2, 15)
        logging_worksheet.set_column(len(logging_worksheet_columns) - 1, len(logging_worksheet_columns) - 1, 150)

        workbook.close()
        self.mainwindow.open_path_event(file_path)


class DataTable(QtWidgets.QTableWidget):
    """Table widget for displaying log data with filtering functionality."""

    def __init__(self):
        """Initialize the data table."""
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
        self.add_filter_row()

    def add_filter_row(self):
        """Add filter row to the table."""
        row = self.rowCount()
        self.insertRow(row)
        self.filters = {}
        self.cache = []
        for column in range(self.columnCount()):
            filter_widget = QtWidgets.QLineEdit()
            filter_widget.setStyleSheet('border: 1px solid grey')
            filter_widget.setPlaceholderText('Filter..')
            filter_widget.textChanged.connect(lambda: self.update_data(self.cache))
            self.setCellWidget(row, column, filter_widget)
            self.filters[column] = filter_widget

    def update_data(self, data):
        """Update the table data with filtering applied."""
        self.cache = data
        self.setRowCount(1)  # Start with the filter row
        for datapoint in data:
            match = True
            for column in self.filters:
                pattern = self.filters[column].text()
                string = datapoint[column] if column == 0 else datapoint[column]
                if not re.search(pattern, string, re.IGNORECASE):
                    match = False
                    break

            if match:
                row = self.rowCount()
                self.insertRow(row)
                self.setItem(row, 0, QtWidgets.QTableWidgetItem(datapoint[0]))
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
