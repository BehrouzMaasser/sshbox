from pathlib import Path

from platformdirs import user_data_dir

APP_NAME = "sshbox"

DATA_DIR = Path(user_data_dir(APP_NAME, appauthor=False))

DATABASE_PATH = DATA_DIR / "sshbox.db"

DEFAULT_CATEGORY = "general"
