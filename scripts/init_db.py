from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import get_settings
from app.persistence.database import Database


def main() -> None:
    settings = get_settings()
    Database(settings.app_db_path).initialize()
    print(f"initialized {settings.app_db_path}")


if __name__ == "__main__":
    main()
