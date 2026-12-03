import sys
from pathlib import Path

if __package__ in (None, ""):
    # Allow running this file directly (used by the startup entry).
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from aurathemes.cli import main

main()
