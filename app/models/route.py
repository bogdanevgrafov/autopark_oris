from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Route(Base):
    __tablename__ = "routes"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    start_point: Mapped[str] = mapped_column(String(100), nullable=False)
    end_point: Mapped[str] = mapped_column(String(100), nullable=False)
    distance: Mapped[int] = mapped_column(nullable=False)
