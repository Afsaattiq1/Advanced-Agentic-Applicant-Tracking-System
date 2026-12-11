import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.app.core.config import get_settings
from backend.app.database.session import Base, engine
from scripts.seed import seed_all


def reset_all() -> None:
    settings = get_settings()
    Base.metadata.drop_all(bind=engine)
    if settings.storage_dir.exists():
        shutil.rmtree(settings.storage_dir, ignore_errors=True)
    seed_all()
    print("Database and storage reset to clean seeded state.")


if __name__ == "__main__":
    reset_all()
