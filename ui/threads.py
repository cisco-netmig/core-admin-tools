"""
Background thread utilities for UI operations.

Classes:
    - ScpSync: Synchronizes scripts and user logs from a remote SCP server.
    - ConnectToRepo: Establishes an SSH connection to the remote repository.
"""

import os
import sys
import json
import re
import logging
import tempfile

from PyQt5 import QtCore
from netmiko import ConnectHandler


class SyncServer(QtCore.QThread):
    """
    QThread to synchronize scripts and logs from an SCP server.

    Signals:
        script_data_signal (dict): Emitted with fetched script metadata.
        logs_data_signal (list, list): Emitted with parsed logs data.
    """

    script_data_signal = QtCore.pyqtSignal(dict)
    logs_data_signal = QtCore.pyqtSignal(list, list)

    def __init__(self, mainwindow):
        """Initialize the SyncServer thread with the main window reference."""
        super().__init__()
        self.mainwindow = mainwindow
        self.scp_client = None

    def run(self):
        """Establish SCP connection and start syncing scripts and logs."""
        self.scp_config = self.mainwindow.cache.get("server").copy()
        self.scp_config["password"] = self.mainwindow.cipher.decrypt(self.scp_config["password"])

        logging.info("Starting SCP synchronization...")
        try:
            self.scp_client = sys.modules["helpers"].SCP(
                hostname=self.scp_config['ip'],
                username=self.scp_config['username'],
                password=self.scp_config['password']
            )
            logging.info(f"Connected to SCP server {self.scp_config['ip']} successfully.")
            self._sync_scripts()
            self._sync_logs()
        except Exception as e:
            logging.error(f"[SCP Connection Fail] {self.scp_config.get('ip')}: {e}")
            if re.search('Unable to connect', str(e)):
                self.mainwindow.sync_status.setText('UNREACHABLE')
                logging.info('Server unreachable.')
            elif re.search('Authentication', str(e)):
                self.mainwindow.sync_status.setText('AUTH-FAILED')
                logging.info('Authentication failed.')

    def _sync_scripts(self):
        """Fetch script metadata from the server and emit it."""
        import logging
        remote_script_path = f"{self.scp_config['path']}/scripts"
        stdin, stdout, _ = self.scp_client.exec_command(f'ls {remote_script_path}')
        folders = stdout.read().decode().splitlines()
        scripts_data = {}

        logging.info("Fetching script metadata...")

        for folder in folders:
            try:
                remote_path = f"{remote_script_path}/{folder}"
                local_dir = str(os.path.join(self.mainwindow.PATH_SCRIPTS_DIR, folder))
                os.makedirs(local_dir, exist_ok=True)

                files = ['__meta__', 'README.md', 'requirements.txt', '__icon__.ico']
                local_files = {}

                for file in files:
                    try:
                        local_file_path = os.path.join(local_dir, file)
                        self.scp_client.get(f"{remote_path}/{file}", local_file_path)
                        local_files[file] = local_file_path
                    except Exception:
                        continue

                meta_path = local_files.get('__meta__')
                if meta_path and os.path.exists(meta_path):
                    with open(meta_path, "r", encoding="utf-8") as f:
                        meta_data = json.load(f)

                    uuid = meta_data.get("uuid")
                    if uuid:
                        scripts_data[uuid] = {
                            "uuid": uuid,
                            "module": remote_path,
                            **meta_data,
                            "readme": open(local_files.get("README.md")).read(),
                            "requirements": open(local_files.get("requirements.txt")).read(),
                            "icon_path": local_files.get("__icon__.ico"),
                        }

            except Exception as e:
                logging.warning(f"[SCP Folder Process Fail] {folder}: {e}")

        self.script_data_signal.emit(scripts_data)
        logging.info("Script metadata synchronization complete.")

    def _sync_logs(self):
        """Fetch user logs from the server and emit parsed data."""
        import logging
        savings, logger = [], []
        remote_logs_path = f"{self.scp_config['path']}/userlogs"
        stdin, stdout, _ = self.scp_client.exec_command(f'ls {remote_logs_path}')
        log_files = stdout.read().decode().splitlines()

        logging.info("Fetching user logs...")

        for log_file in log_files:
            try:
                remote_log_path = f"{remote_logs_path}/{log_file}"
                local_log_path = os.path.join(tempfile.gettempdir(), log_file)
                self.scp_client.get(remote_log_path, local_log_path)

                parsed_log = sys.modules["helpers"].parse_logs(local_log_path)
                savings.extend(parsed_log.get('savings', []))
                logger.extend(parsed_log.get('logger', []))

            except Exception as e:
                logging.warning(f"[SCP Log File Fail] {log_file}: {e}")

        self.logs_data_signal.emit(savings, logger)
        logging.info("User log synchronization complete.")


class ConnectToRepo(QtCore.QThread):
    """
    QThread to establish an SSH connection to a remote repository and report status.

    Signals:
        connection_status_signal (str, str): Emitted with a status message and color.
    """

    connection_status_signal = QtCore.pyqtSignal(str, str)

    def __init__(self, connection_params: dict):
        """Initialize the thread with SSH connection parameters."""
        super().__init__()
        self.connection_params = connection_params.copy()
        self.connection_params.pop("path", None)
        self.connection_params["device_type"] = "linux"

    def run(self):
        """Attempt SSH connection and emit status updates."""
        import logging
        self.connection_status_signal.emit('Authenticating...', 'none')
        logging.info('Authenticating to repository...')

        try:
            self.conn = ConnectHandler(**self.connection_params)
            self.connection_status_signal.emit('Connected!', 'green')
            logging.info('Connected successfully to repository.')
        except Exception:
            import traceback
            traceback.print_exc()
            self.connection_status_signal.emit('Failed!', 'red')
            logging.info('Failed to connect to repository.')
        finally:
            self.finished.emit()


class SCPThread(QtCore.QThread):
    """
    A thread to handle SCP file transfers asynchronously.

    Attributes:
        scpObj (pyqtSignal): Signal to emit the SCP object after initialization.
        mainwindow (QtWidgets.QMainWindow): The main window instance, used to access UI and settings.
        data (list): A list of file paths and transfer data for SCP operations.
        transferStatus (bool): Flag to indicate whether the transfer was successful.

    Methods:
        run(): Executes the SCP transfer operation in a separate thread.
    """

    scp_obj = QtCore.pyqtSignal(dict)

    def __init__(self, mainwindow, data):
        """
        Initializes the SCP thread with necessary data and settings.

        Args:
            mainwindow (QtWidgets.QMainWindow): Main window instance to fetch settings.
            data (list): List of file paths and transfer data.
        """
        super().__init__()
        self.mainwindow = mainwindow
        self.data = data
        self.transfer_status = False

    def run(self):
        """
        Executes the SCP transfer in a separate thread. It establishes a connection
        to the remote server using the provided credentials, then transfers the files
        specified in `self.data`. The status of the transfer is updated in the UI.

        The method will handle different exceptions such as connection issues or
        authentication failures and update the UI accordingly.
        """
        # Retrieve connection settings from the main window cache
        repo_data = self.mainwindow.cache.get('server', {})
        self.server_ip = repo_data.get('ip')
        self.username = repo_data.get('username')
        self.password = self.mainwindow.cipher.decrypt(repo_data.get('password'))

        # If server IP is provided, proceed with the transfer
        if self.server_ip:
            try:
                scp = sys.modules["helpers"].SCP(hostname=self.server_ip,
                                                 username=self.username,
                                                 password=self.password
                                                 )

                # Emit the SCP object to the main window
                self.scp_obj.emit({'scp': scp})

                # Transfer files one by one
                for path in self.data:
                    scp.transfer(**path)

                # Mark the transfer as successful
                self.transferStatus = True

            except Exception as error:
                # Handle connection and authentication errors
                self._handle_error(error)

    def _handle_error(self, error):
        """
        Handles errors during SCP transfer and updates the UI accordingly.

        Args:
            error (Exception): The exception that occurred during the SCP transfer.
        """
        error_message = str(error)
        print(error_message)
        if re.search('Unable to connect', error_message):
            self.mainwindow.sync_status.setText('UNREACHABLE')
        elif re.search('Authentication', error_message):
            self.mainwindow.sync_status.setText('AUTH-FAILED')
        else:
            self.mainwindow.sync_status.setText('TRANSFER FAILED')


class DeleteRemoteDir(QtCore.QThread):
    """
    QThread that deletes a specified directory on a remote SCP server.

    Args:
        mainwindow (QMainWindow): Reference to the main application window,
            used to access cached SCP connection details.
        path (str): Remote directory path to delete.
    """

    def __init__(self, mainwindow, path):
        super().__init__()
        self.mainwindow = mainwindow
        self.path = path
        self.scp_client = None

    def run(self):
        config = self.mainwindow.cache.get("server").copy()
        config["password"] = self.mainwindow.cipher.decrypt(config["password"])

        if not config or not config.get("ip"):
            logging.error("No valid SCP configuration found in cache.")
            return

        logging.info("Connecting to SCP server...")
        try:
            self.scp_client = sys.modules["helpers"].SCP(
                hostname=config["ip"],
                username=config["username"],
                password=config["password"]
            )

            self.scp_client.exec_command(f"rm -r {self.path}")
            logging.info(f"Deleted remote directory: {self.path}")

        except Exception as e:
            logging.error(f"[SCP Error] {config.get('ip')}: {e}")

