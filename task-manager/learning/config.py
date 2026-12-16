"""Project paths are anchored here, independent of the working directory."""
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / 'data'
TEMPLATE_DIR = PROJECT_ROOT / 'web/templates'
STATIC_DIR = PROJECT_ROOT / 'web/static'
DIST_DIR = PROJECT_ROOT / 'dist'
TODO_FILE = DATA_DIR / 'TODO.md'
TODO_EXPORT = DIST_DIR / 'todo.html'
HOST = '127.0.0.1'
TODO_PORT = 8765
