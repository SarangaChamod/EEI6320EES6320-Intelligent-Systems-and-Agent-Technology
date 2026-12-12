from app.core.config import get_settings
from app.db.database import initialize_database


def main() -> None:
    settings = get_settings()
    initialize_database(settings.database_path)
    print(f"SQLite database initialized at {settings.database_path}")


if __name__ == "__main__":
    main()
