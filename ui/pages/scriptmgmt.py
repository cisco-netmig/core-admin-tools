import shutil

from PyQt5 import QtWidgets, QtCore, QtGui
import os
import sys
import base64
import logging
import markdown
import re
import json
import copy
import tempfile
import uuid


class ScriptsManager(QtWidgets.QWidget):
    """Widget for managing and displaying script details."""

    def __init__(self, mainwindow):
        super().__init__(mainwindow)
        self.mainwindow = mainwindow
        self.setObjectName("ScriptManager")
        self.cache_scripts = copy.deepcopy(self.mainwindow.cache["scripts"])
        self.curr_script_id = self.mainwindow.runtime.get('curr_script_id')

        self.setup_ui()
        self.load_scripts()

    def setup_ui(self):
        """Setup the UI elements for the Scripts page."""

        # Layout for the dialog
        layout = QtWidgets.QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        # Navigation panel layout
        nav_layout = QtWidgets.QVBoxLayout()
        nav_layout.setContentsMargins(0, 0, 0, 0)
        nav_layout.setSpacing(5)
        layout.addLayout(nav_layout, 4)

        # Filter input for session list
        self.filter_nav = QtWidgets.QLineEdit(self)
        nav_layout.addWidget(self.filter_nav)
        self.filter_nav.setPlaceholderText("Filter..")
        self.filter_nav.textChanged.connect(self.filter_script_list)

        # Session list widget
        self.script_button_list = QtWidgets.QListWidget(self)
        self.script_button_list.setContentsMargins(2, 2, 2, 2)
        self.script_button_list.setSpacing(0)
        self.script_button_list.itemClicked.connect(lambda item: self.set_active(item.data(QtCore.Qt.UserRole)))
        nav_layout.addWidget(self.script_button_list)

        # Main form panel layout
        main_layout = QtWidgets.QVBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(2)
        layout.addLayout(main_layout, 26)

        header_layout = QtWidgets.QHBoxLayout()
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(10)
        main_layout.addLayout(header_layout)

        # Add session button
        self.add_script_button = QtWidgets.QPushButton()
        self.add_script_button.setToolTip("Add Script")
        self.add_script_button.setIcon(self.mainwindow.get_icon("add"))
        self.add_script_button.clicked.connect(lambda: AddRemoteScript(self.mainwindow))
        header_layout.addWidget(self.add_script_button)

        # View raw session data button
        self.sftp_button = QtWidgets.QPushButton()
        self.sftp_button.setToolTip("Open Files")
        self.sftp_button.setIcon(self.mainwindow.get_icon("server"))
        self.sftp_button.clicked.connect(
            lambda: self.mainwindow.open_sftp_path(self.cache_scripts.get(self.curr_script_id)["module"]))
        header_layout.addWidget(self.sftp_button)

        # Spacer
        header_layout.addStretch()

        # Form widget and layout
        self.form_widget = QtWidgets.QWidget(self)
        main_layout.addWidget(self.form_widget)
        form_layout = QtWidgets.QVBoxLayout(self.form_widget)
        form_layout.setContentsMargins(5, 5, 5, 5)
        form_layout.setSpacing(5)

        # Setup the layout
        title_layout = QtWidgets.QHBoxLayout()
        title_layout.setSpacing(15)
        form_layout.addLayout(title_layout)

        # Script icon button setup
        self.script_icon_button = QtWidgets.QPushButton()
        self.script_icon_button.setToolTip('Change Icon')
        self.script_icon_button.setStyleSheet(
            'QPushButton {background-color: transparent;} '
            'QPushButton:hover {border-radius: 8px; border: 1px solid #b9b9b9;}'
        )
        self.script_icon_button.setFixedSize(QtCore.QSize(80, 80))
        self.script_icon_button.setIconSize(QtCore.QSize(60, 60))
        self.script_icon_button.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.script_icon_button.clicked.connect(self.browse_icon)
        title_layout.addWidget(self.script_icon_button)

        # Setup the edit icon (badge) for bottom-right of the main icon
        edit_icon_label = QtWidgets.QLabel(self.script_icon_button)
        icon_rect = self.script_icon_button.geometry()
        edit_rect = QtCore.QRect(
            icon_rect.right() - 25,
            icon_rect.bottom() - 35,
            22, 22
        )
        edit_icon_label.setGeometry(edit_rect)
        edit_icon_label.setPixmap(self.mainwindow.get_icon("edit").pixmap(22, 22))

        # Script title label
        self.script_title = QtWidgets.QLabel('Unknown')
        self.script_title.setStyleSheet('font-size: 24pt')
        title_layout.addWidget(self.script_title)

        # Script information
        info_layout = QtWidgets.QFormLayout()
        info_layout.setContentsMargins(10, 5, 10, 5)
        info_layout.setHorizontalSpacing(2)
        info_layout.setVerticalSpacing(10)
        form_layout.addLayout(info_layout)
        self.script_id_label = QtWidgets.QLabel("Unknown", parent=self.form_widget)
        self.name_edit = QtWidgets.QLineEdit("Unknown", parent=self.form_widget)
        self.version_edit = QtWidgets.QLineEdit("Unknown", parent=self.form_widget)
        self.author_edit = QtWidgets.QLineEdit("Unknown", parent=self.form_widget)
        self.tags_edit = QtWidgets.QLineEdit("Unknown", parent=self.form_widget)
        self.requirements_edit = QtWidgets.QLineEdit("Unknown", parent=self.form_widget)

        info_layout.addRow("UUID", self.script_id_label)
        info_layout.addRow("Name", self.name_edit)
        info_layout.addRow("Version", self.version_edit)
        info_layout.addRow("Author", self.author_edit)
        info_layout.addRow("Tags", self.tags_edit)
        info_layout.addRow("Requirements", self.requirements_edit)

        readme_box = QtWidgets.QGroupBox("Readme")
        form_layout.addWidget(readme_box)
        readme_layout = QtWidgets.QVBoxLayout(readme_box)
        readme_layout.setContentsMargins(5, 0, 5, 5)
        self.readme_edit = QtWidgets.QTextEdit()
        readme_layout.addWidget(self.readme_edit)

        # Action buttons section
        action_button_widget = QtWidgets.QWidget()
        action_button_widget.setObjectName("ScriptManagerActionWidget")
        action_button_layout = QtWidgets.QHBoxLayout(action_button_widget)
        action_button_layout.setContentsMargins(5, 5, 5, 5)
        action_button_layout.setSpacing(5)
        main_layout.addWidget(action_button_widget)

        # Edit, delete, save, and cancel buttons
        self.edit_button = QtWidgets.QPushButton("Edit")
        self.edit_button.setIcon(self.mainwindow.get_icon("edit"))
        self.edit_button.clicked.connect(self.edit_script)
        action_button_layout.addWidget(self.edit_button)

        self.delete_button = QtWidgets.QPushButton("Delete")
        self.delete_button.setIcon(self.mainwindow.get_icon("delete2"))
        self.delete_button.clicked.connect(self.delete_script)
        action_button_layout.addWidget(self.delete_button)

        self.save_button = QtWidgets.QPushButton("Save")
        self.save_button.setIcon(self.mainwindow.get_icon("save"))
        self.save_button.clicked.connect(self.save_script)
        action_button_layout.addWidget(self.save_button)

        self.cancel_button = QtWidgets.QPushButton("Cancel")
        self.cancel_button.setIcon(self.mainwindow.get_icon("cancel"))
        self.cancel_button.clicked.connect(self.cancel_edit)
        action_button_layout.addWidget(self.cancel_button)

        action_button_layout.addStretch()

        # Initially disable the form widget and set action mode
        self.set_action_mode("edit")

    def filter_script_list(self, text):
        """Filters the script list based on the text input."""
        logging.debug(f"Filtering session list with text: {text}")
        for i in range(self.script_button_list.count()):
            item = self.script_button_list.item(i)
            name = item.text()
            item.setHidden(text.lower() not in name.lower())

    def load_scripts(self):
        """Loads scritps list into the navigation panel."""
        self.script_button_list.clear()
        for script_id, script_data in list(self.cache_scripts.items()):
            item = QtWidgets.QListWidgetItem(script_data["name"])
            item.setData(QtCore.Qt.UserRole, script_id)
            icon = self.mainwindow.get_icon(icon_path=script_data.get("icon_path")) or self.mainwindow.get_icon(
                "python")
            item.setIcon(icon)
            self.cache_scripts[script_id]["qicon"] = icon
            self.script_button_list.addItem(item)

        if self.cache_scripts and next(iter(self.cache_scripts)):
            self.set_active(next(iter(self.cache_scripts)))

    def browse_icon(self):
        """Open a file dialog to select an icon for the script."""
        icon_path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, 'Select Icon', '', 'Image Files (*.ico);;All Files (*)'
        )
        if icon_path:
            # Update the button's icon with the selected image
            self.cache_scripts[self.curr_script_id]["new_icon_path"] = icon_path
            self.script_icon_button.setIcon(QtGui.QIcon(icon_path))

    def add_script(self):
        """Clears the form for creating a new session."""

        # ...

        pass

    def set_active(self, script_id):
        """Handles logic when a script is selected from the list."""

        self.curr_script_id = script_id
        script_data = self.cache_scripts.get(self.curr_script_id)

        self.script_icon_button.setIcon(script_data["qicon"])
        self.script_title.setText(script_data["name"])
        self.script_id_label.setText(script_data["uuid"])
        self.name_edit.setText(script_data["name"])
        self.version_edit.setText(script_data["version"])
        self.author_edit.setText(script_data["author"])
        self.tags_edit.setText(", ".join(script_data["tags"]))
        self.requirements_edit.setText(script_data["requirements"].replace("\n", ", "))
        self.readme_edit.markdown_text = script_data["readme"]
        self.readme_edit.html_text = sys.modules["helpers"].md_to_html(script_data["readme"])

        self.set_action_mode('edit')

    def edit_script(self):
        """Enables form for editing the selected script."""
        self.set_action_mode('save')

    def save_script(self):
        """Save updated script data and upload changes to the remote server."""

        self.save_button.setDisabled(True)

        # Collect updated script data from input fields
        new_script_data = {
            "name": self.name_edit.text().strip(),
            "version": self.version_edit.text().strip(),
            "author": self.author_edit.text().strip(),
            "tags": self.tags_edit.text().strip().split(', '),
            "requirements": self.requirements_edit.text().strip().split(', '),
            "readme": self.readme_edit.toPlainText().strip()
        }

        script_data = self.cache_scripts[self.curr_script_id]
        remote_script_path = script_data.get('module')
        path_list = []

        # Detect metadata changes
        meta_changed = (
                script_data.get('name', '').lower() != new_script_data["name"].lower() or
                script_data.get('version') != new_script_data["version"] or
                script_data.get('author') != new_script_data["author"] or
                script_data.get('tags') != new_script_data["tags"]
        )

        tempdir = os.path.join(self.mainwindow.PATH_SCRIPTS_DIR, ".update")
        if os.path.exists(tempdir):
            shutil.rmtree(tempdir)
        os.makedirs(tempdir, exist_ok=True)

        # Write updated __meta__ file if metadata changed
        if meta_changed:
            meta_path = os.path.join(tempdir, '__meta__')
            with open(meta_path, 'w') as meta_file:
                json.dump({
                    'uuid': self.curr_script_id,
                    'name': new_script_data["name"],
                    'version': new_script_data["version"],
                    'author': new_script_data["author"],
                    'tags': new_script_data["tags"],
                }, meta_file, indent=4)
            path_list.append({
                'local': meta_path,
                'remote': f"{remote_script_path}/__meta__",
                'direction': 'put'
            })

        # Write updated requirements.txt if requirements changed
        if script_data.get('requirements') != new_script_data["requirements"]:
            requirements_path = os.path.join(tempdir, 'requirements.txt')
            with open(requirements_path, 'w') as req_file:
                req_file.write('\n'.join(new_script_data["requirements"]))
            path_list.append({
                'local': requirements_path,
                'remote': f"{remote_script_path}/requirements.txt",
                'direction': 'put'
            })

        # Write updated README.md if readme content changed
        if script_data.get('readme') != new_script_data["readme"]:
            readme_path = os.path.join(tempdir, 'README.md')
            with open(readme_path, 'w') as readme_file:
                readme_file.write(new_script_data["readme"])
            path_list.append({
                'local': readme_path,
                'remote': f"{remote_script_path}/README.md",
                'direction': 'put'
            })

        # Upload updated icon if the path has changed
        if script_data.get('new_icon_path') and script_data.get('icon_path') != script_data.get('new_icon_path'):
            path_list.append({
                'local': script_data['new_icon_path'],
                'remote': f"{remote_script_path}/__icon__.ico",
                'direction': 'put'
            })

        # Update local cache with new data
        self.mainwindow.cache["scripts"][self.curr_script_id].update(new_script_data)

        # Start SCP upload thread
        self.update_scripts_thread = sys.modules["ui"].SCPThread(self.mainwindow, path_list)
        self.update_scripts_thread.start()
        self.update_scripts_thread.finished.connect(lambda: self.mainwindow.refresh_ui())

    def delete_script(self):
        """Deletes the currently selected script from the repository and remote server."""

        if not self.curr_script_id:
            return

        script_name = self.name_edit.text()
        confirm = QtWidgets.QMessageBox.question(
            self, "Delete Script",
            f"Are you sure you want to delete '{script_name}'?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No
        )
        if confirm != QtWidgets.QMessageBox.Yes:
            return

        self.delete_button.setDisabled(True)

        script_data = self.cache_scripts.get(self.curr_script_id)

        # Remove script from local cache
        self.mainwindow.cache["scripts"].pop(self.curr_script_id, None)

        remote_script_path = script_data.get('module')
        if not remote_script_path:
            logging.warning(f"No remote path found for script '{self.curr_script_id}'.")
            return

        # Start remote deletion thread
        self.delete_thread = sys.modules["ui"].DeleteRemoteDir(self.mainwindow, remote_script_path)
        self.delete_thread.finished.connect(self.mainwindow.refresh_ui)
        self.delete_thread.start()

    def cancel_edit(self):
        """Cancels form editing and reloads selected script"""
        self.set_action_mode("edit")
        self.set_active(self.curr_script_id)

    def set_action_mode(self, mode=''):
        """Sets visibility of action buttons based on current mode."""
        logging.debug(f"Setting action mode: {mode}")
        self.edit_button.hide()
        self.delete_button.hide()
        self.save_button.hide()
        self.cancel_button.hide()
        if mode == 'edit':
            self.name_edit.setReadOnly(True)
            self.version_edit.setReadOnly(True)
            self.author_edit.setReadOnly(True)
            self.tags_edit.setReadOnly(True)
            self.requirements_edit.setReadOnly(True)
            self.readme_edit.setReadOnly(True)
            self.script_icon_button.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents, True)
            self.readme_edit.setHtml(getattr(self.readme_edit, 'html_text', ''))
            self.edit_button.show()
            self.delete_button.show()
        elif mode == 'save':
            self.save_button.show()
            self.cancel_button.show()
            self.name_edit.setReadOnly(False)
            self.version_edit.setReadOnly(False)
            self.author_edit.setReadOnly(False)
            self.tags_edit.setReadOnly(False)
            self.requirements_edit.setReadOnly(False)
            self.readme_edit.setReadOnly(False)
            self.script_icon_button.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents, False)
            self.readme_edit.setText(getattr(self.readme_edit, 'markdown_text', ''))


class AddRemoteScript(QtWidgets.QDialog):
    """Dialog to create and upload a new script directly to the remote server."""

    def __init__(self, mainwindow):
        super().__init__(mainwindow)
        self.mainwindow = mainwindow
        self.setup_window()
        self.setup_ui()
        self.show()

    def setup_window(self):
        self.setWindowTitle('Add Remote Script')
        self.setWindowIcon(self.mainwindow.get_icon('add'))
        self.resize(500, 380)
        self.setWindowFlags(self.windowFlags() ^ QtCore.Qt.WindowType.WindowContextHelpButtonHint)

    def setup_ui(self):
        """
        Sets up the UI components for the dialog, including form fields,
        labels, and buttons for script creation.
        """
        layout = QtWidgets.QVBoxLayout(self)
        layout.setSpacing(30)

        form_layout = QtWidgets.QGridLayout()
        form_layout.setContentsMargins(0, 0, 0, 0)
        form_layout.setHorizontalSpacing(5)
        form_layout.setVerticalSpacing(15)

        form_fields = {
            "name": {'icon': 'name', 'mandatory': True, 'placeholder': '__name__', 'type': 'info'},
            "main": {'icon': 'python', 'mandatory': True, 'placeholder': '__main__.py', 'type': 'filepath'},
            "version": {'icon': 'version2', 'mandatory': True, 'placeholder': '__version__', 'type': 'info'},
            "author": {'icon': 'writer-male', 'mandatory': False, 'placeholder': '__author__', 'type': 'info'},
            "tags": {'icon': 'tags', 'mandatory': False, 'placeholder': '__tags__', 'type': 'info'},
            "readme": {'icon': 'about', 'mandatory': False, 'placeholder': 'README.md', 'type': 'filepath'},
            "icon": {'icon': 'image', 'mandatory': False, 'placeholder': '__icon__.ico', 'type': 'filepath'}
        }
        self.form_data = {}
        # Adding form fields to the layout
        for row, (name, data) in enumerate(form_fields.items()):
            icon_label = QtWidgets.QLabel()
            icon_label.setPixmap(self.mainwindow.get_icon(data['icon']).pixmap(20, 20))
            form_layout.addWidget(icon_label, row, 0)

            name_label = QtWidgets.QLabel(name.capitalize() + ':')
            form_layout.addWidget(name_label, row, 1)

            if data['mandatory']:
                mandatory_label = QtWidgets.QLabel("*")
                mandatory_label.setStyleSheet('color:red;')
                form_layout.addWidget(mandatory_label, row, 2)

            text_edit = QtWidgets.QLineEdit()
            text_edit.setPlaceholderText(data['placeholder'])
            form_layout.addWidget(text_edit, row, 3)
            data['text_edit'] = text_edit

            # Adding file path selector for file-type fields
            if data['type'] == 'filepath':
                file_filter = ''
                if match := re.search(r'\.\S+', data['placeholder']):
                    file_filter = f'*{match.group(0)}'

                browse_button = QtWidgets.QPushButton()
                browse_button.setIcon(self.mainwindow.get_icon('open'))
                browse_button.setObjectName("BrowsePathButton")
                browse_button.clicked.connect(lambda _, te=text_edit, f=file_filter: self.get_path(te, f))
                form_layout.addWidget(browse_button, row, 4)

            self.form_data[name] = data

        layout.addLayout(form_layout)
        layout.addWidget(QtWidgets.QLabel('Fill up the form and click Create'))

        # Create button to trigger script creation
        create_button = QtWidgets.QPushButton("Create")
        create_button.setFixedWidth(150)
        create_button.clicked.connect(self.create_script)
        layout.addWidget(create_button)

    def get_path(self, text_edit, file_filter):
        """
        Opens a file/folder dialog and sets the selected path to the provided
        text_edit widget.

        Args:
            text_edit (QtWidgets.QLineEdit): The text edit widget to display the selected path.
            file_filter (str): The file type filter for the dialog.

        Returns:
            None
        """
        if file_filter:
            path, _ = QtWidgets.QFileDialog.getOpenFileName(self, filter=file_filter)
        else:
            path = QtWidgets.QFileDialog.getExistingDirectory(self)

        if path:
            logging.debug(f"Selected path: {path}")
            text_edit.setText(path)

    def create_script(self):
        """Gather user input, prepare script files, and upload them to the remote server."""

        # Collect form data into scan_data
        scan_data = {}
        for name, data in self.form_data.items():
            scan_data[name] = data['text_edit'].text().strip()

        # Extract module folder path and main script filename
        module_path = os.path.dirname(scan_data.get("main"))
        main_name = os.path.basename(scan_data.get("main"))

        # Define and clear temporary working directory
        temp_dir = os.path.join(self.mainwindow.PATH_SCRIPTS_DIR, ".new")
        if os.path.exists(temp_dir):
            shutil.rmtree(temp_dir)

        # Copy entire module directory to temp location
        shutil.copytree(module_path, temp_dir)

        # Rename main script to '__main__.py'
        os.rename(os.path.join(temp_dir, main_name), os.path.join(temp_dir, '__main__.py'))

        # Optionally copy README file
        if scan_data.get('readme'):
            readme_path = os.path.join(temp_dir, 'README.md')
            shutil.copyfile(scan_data["readme"], readme_path)

        # Optionally copy icon file
        if scan_data.get('icon'):
            icon_path = os.path.join(temp_dir, '__icon__.ico')
            shutil.copyfile(scan_data["icon"], icon_path)

        # Generate metadata
        script_id = str(uuid.uuid4())
        meta_data = {
            'uuid': script_id,
            'name': scan_data['name'],
            'version': scan_data['version'],
            'author': scan_data['author'],
            'tags': [tag.strip() for tag in scan_data.get('tags', '').split(',') if tag.strip()]
        }

        # Write metadata to __meta__ file
        meta_path = os.path.join(temp_dir, '__meta__')
        with open(meta_path, 'w') as meta_file:
            json.dump(meta_data, meta_file, indent=4)

        # Prepare upload path list for SCPThread
        path_list = [{
            "local": temp_dir,
            "remote": f"{self.mainwindow.cache['server']['path']}/scripts/{os.path.basename(module_path)}",
            "direction": "put"
        }]

        # Launch upload thread to transfer files to remote server
        self.upload_thread = sys.modules["ui"].SCPThread(self.mainwindow, path_list)
        self.upload_thread.start()
        self.upload_thread.finished.connect(lambda: self.mainwindow.refresh_ui())

        # Close dialog after starting upload
        self.close()
