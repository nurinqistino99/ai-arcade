import sys
from pathlib import Path

# `adk web` loads this folder as a package; the quiz files (llm.py, models.py) live one level up.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from . import agent  # noqa: E402,F401
