"""Shared test fixtures and path setup."""

import sys
import os

# Add shared_lib to path so all tests can import weatherops_common
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'shared_lib'))
