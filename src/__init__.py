"""
Speckit Appointment Chat System
Real-time communication platform for dentist appointments
"""

__version__ = "0.1.0"
__author__ = "Speckit Team"

# Allow imports from src modules
import sys
from pathlib import Path

SRC_DIR = Path(__file__).parent.absolute()
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))
