"""
Pages Module
-------------

This module serves as the entry point for all the pages of the application.
It imports and initializes the individual pages that represent different
sections or functionalities of the application.

Available Pages:
    - Savings: Displays and manages savings data, including charts and tables
      for network migration projects.
    - UserLogging: Handles user activity logging, displaying logs in a table
      with filtering capabilities and allowing exports to Excel.
    - ScriptsManager: Manages the Python scripts for network migration,
      including Add/Remove & Edit.

The pages module helps in organizing and loading the necessary views
that are used within the main application, promoting better modularity
and maintainability.
"""

from .savings import Savings
from .userlogs import UserLogging
from .scriptmgmt import ScriptsManager