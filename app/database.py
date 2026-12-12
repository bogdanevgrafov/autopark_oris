from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "fleetmanager.db"

engine = create_engine(
    f"sqlite:///{DB_PATH}",
    connect_args={"check_same_thread": False},
)

SessionLocal = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    """Функция создания и закрытия сессии базы данных на время запроса.

    Returns:
        db: Session - активная сессия SQLAlchemy
    """

    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
