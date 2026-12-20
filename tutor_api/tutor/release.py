"""Apply migrations and synchronize course data before serving traffic."""

from pathlib import Path

from alembic import command
from alembic.config import Config

from tutor import course_loader, ingest


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    command.upgrade(Config(str(root / "alembic.ini")), "head")
    course_loader.main()
    ingest.main()


if __name__ == "__main__":
    main()
