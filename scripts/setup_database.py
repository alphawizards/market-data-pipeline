"""Database schema setup script."""

import sys
sys.path.insert(0, "/var/task/src")

from src.database.connection import get_engine
from src.database.models import Base


def setup_database():
    engine = get_engine()

    print("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    print("Database tables created successfully")

    print("\nTables created:")
    from src.database.models import Asset, DailyPrice, EtlJob, TickerStatus
    for model in [Asset, DailyPrice, EtlJob, TickerStatus]:
        print(f"  - {model.__tablename__}")


if __name__ == "__main__":
    setup_database()
