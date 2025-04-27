"""
UI Module
----------

This module serves as the entry point for the UI components of the application. 
It imports and initializes the various UI-related components and classes used 
within the application, including main window, utility functions, threads, 
and pages.

Available UI Components:
    - Mainwindow: The main window class that serves as the primary container 
      for the application's user interface.
    - Pages: Utility class for managing different pages in the application.
    - StatusBarUpdater: QObject-based helper for safely updating the status bar via signals.
    - ConnectRepo: Utility function for connecting to script repositories.
    - ScpSync: A thread responsible for synchronizing files using SCP.
    - ConnectToRepo: A thread responsible for connecting to repositories.
    - ScriptsManager: Page for managing Python scripts used in network migration.
    - UserLogging: Page for logging user activity and exporting logs to Excel.
    - Savings: Page for displaying savings data with charts and tables for 
      network migration.

The UI module organizes the different components that form the application's 
graphical user interface, ensuring modularity and separation of concerns.
"""

from .mainwindow import Mainwindow
from .utils import StatusBarUpdater, Pages, ConnectRepo
from .threads import SyncServer, ConnectToRepo, SCPThread
from .pages import ScriptsManager, UserLogging, Savings
