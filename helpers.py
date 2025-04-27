"""
Helper Utilities

Includes:
- MiniDB: Simple JSON-backed persistent dictionary
- SCP: Simplified SCP transfer wrapper using Paramiko
- Log Parsing: Function to structure logs into savings and logger entries
- Markdown to HTML: A function to convert markdown content into styled HTML
- StatusBarHandler: Custom logging handler to emit log messages via a Qt signal
"""

import os
import re
import json
import logging
import datetime
import markdown

from scp import SCPClient
from paramiko import SSHClient, AutoAddPolicy


class MiniDB(dict):
    """A persistent dictionary that automatically saves to and loads from a JSON file."""

    def __init__(self, filepath, default=None, *args, **kwargs):
        """
        Initialize MiniDB.
        Loads existing data if file exists; otherwise, writes default data.
        """
        super().__init__(*args, **kwargs)
        self.filepath = filepath
        self.default = default or {}

        if os.path.isfile(self.filepath):
            self.load()
            if not self:
                self.update(self.default)
                self.dump()
        else:
            self.update(self.default)
            self.dump()

    def dump(self):
        """Save the current dictionary state to disk."""
        os.makedirs(os.path.dirname(self.filepath), exist_ok=True)
        with open(self.filepath, 'w') as f:
            json.dump(self, f, indent=2)

    def load(self):
        """Load data from the JSON file if it exists."""
        if os.path.isfile(self.filepath):
            with open(self.filepath, 'r') as f:
                data = json.load(f)
                super().update(data)

    def __setitem__(self, key, value):
        """Set an item and immediately save to disk."""
        super().__setitem__(key, value)
        self.dump()

    def __delitem__(self, key):
        """Delete an item and immediately save to disk."""
        super().__delitem__(key)
        self.dump()

    def update(self, *args, **kwargs):
        """Update the dictionary and immediately save to disk."""
        super().update(*args, **kwargs)
        self.dump()

    def get(self, key, default=None):
        """Retrieve the value for a given key."""
        return super().get(key, default)

    def get_file(self):
        """Return an open file object for the JSON data file."""
        return open(self.filepath, 'r')


class SCP(SSHClient):
    """Extended SSHClient providing simplified SCP file transfer."""

    def __init__(self, hostname, username, password):
        """
        Initialize and connect via SSH.
        """
        super().__init__()
        self.set_missing_host_key_policy(AutoAddPolicy())
        self.connect(hostname=hostname, username=username, password=password)

    def get_scp_client(self):
        """Return an active SCP client."""
        return SCPClient(self.get_transport())

    def put(self, local, remote):
        """Upload local file or directory to remote path."""
        self.get_scp_client().put(local, remote, recursive=os.path.isdir(local))

    def get(self, remote, local):
        """Download remote file or directory to local path."""
        try:
            self.get_scp_client().get(remote, local)
        except Exception as error:
            if 'not a regular file' in str(error):
                self.get_scp_client().get(remote, local, recursive=True)

    def transfer(self, local, remote, direction):
        """
        Transfer a file or directory.
        direction: 'get' (download) or 'put' (upload)
        """
        self.get(local, remote) if direction == 'get' else self.put(local, remote)


class StatusBarHandler(logging.Handler):
    """Custom logging handler that emits log messages via a Qt signal."""

    def __init__(self, signal):
        """Initialize the handler with a Qt signal to emit messages."""
        super().__init__()
        self.signal = signal

    def emit(self, record):
        """Format and emit a log record through the connected signal."""
        try:
            self.signal.emit(self.format(record))
        except Exception:
            self.handleError(record)


def parse_logs(file_path):
    """
    Parse a log file into 'savings' and 'logger' structured entries.

    Args:
        file_path (str): Path to the log file.

    Returns:
        dict: { 'savings': [...], 'logger': [...] }
    """
    log_format = r'^(\S+\s\S+) \| (\S+) \| (.+) : \[(\S+)\] (.*)'
    data = {'savings': [], 'logger': []}
    error_msg = ''
    user = os.path.splitext(os.path.basename(file_path))[0]

    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                match = re.search(log_format, line)
                if match:
                    timestamp = datetime.datetime.strptime(match.group(1), '%Y-%m-%d %H:%M:%S')
                    level = match.group(2)
                    module = os.path.basename(os.path.dirname(match.group(3))).title()
                    message = match.group(5)

                    if error_msg:
                        data['logger'].append([
                            timestamp.isoformat(), user, 'ERROR', module, error_msg
                        ])
                        error_msg = ''

                    if level == 'SAVINGS' and message.isdigit():
                        data['savings'].append([
                            timestamp.isoformat(), user, module, int(message)
                        ])
                    elif level == 'ERROR':
                        error_msg = message + '\n'
                    else:
                        data['logger'].append([
                            timestamp.isoformat(), user, level, module, message
                        ])
                else:
                    if error_msg:
                        error_msg += line
    except Exception as e:
        logging.error(f"[Log Parse Fail] {file_path}: {e}")

    return data


def md_to_html(content: str) -> str:
    """
    Convert markdown content into styled HTML.

    This function takes a string containing Markdown-formatted content, removes
    any image references, and converts the content to an HTML string with
    embedded styles.

    Args:
        content (str): The Markdown content to be converted to HTML.

    Returns:
        str: The HTML representation of the provided Markdown content, with
             styles applied for readability.
    """
    # Remove image syntax from the markdown content ( ![alt](image) )
    content = re.sub(r'!\[(.*?)\]\((.*?)\)', "", content)

    # Convert Markdown to HTML and wrap it with custom styles
    styled_html = f"""
    <html>
    <head>
        <style>
            body {{
                font-weight: 300;
            }}
            h1, h2, h3, h4, h5, h6 {{
                font-weight: 400;
                border-bottom: 1px solid #eaecef;
                padding-bottom: 4px;
            }}
            pre {{
                padding: 10px;
                border-radius: 5px;
                font-family: 'Consolas', monospace;
            }}
            code {{
                font-family: 'Consolas', monospace;
                padding: 2px 4px;
                border-radius: 3px;
            }}
            blockquote {{
                border-left: 4px solid #d0d7de;
                padding-left: 10px;
                margin-left: 0;
            }}
            a {{
                text-decoration: none;
            }}
            a:hover {{
                text-decoration: underline;
            }}
            ul, ol {{
                padding-left: 20px;
            }}
            img {{
                max-width: 100%;
                height: auto;
                margin: 10px 0;
            }}
        </style>
    </head>
    <body>{markdown.markdown(content)}</body>
    </html>
    """
    return styled_html
