from sqlalchemy import Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.route import Route
from app.models.user import User
from app.models.vehicle import Vehicle


class Trip(Base):
    __tablename__ = "trips"

    id: Mapped[int] = mapped_column(primary_key=True)
    vehicle_id: Mapped[int] = mapped_column(ForeignKey("vehicles.id"), nullable=False)
    route_id: Mapped[int] = mapped_column(ForeignKey("routes.id"), nullable=False)
    driver_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    distance: Mapped[int] = mapped_column(default=0, nullable=False)
    fuel_used: Mapped[float] = mapped_column(Float, default=0, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="planned", nullable=False)

    vehicle: Mapped[Vehicle] = relationship()
    route: Mapped[Route] = relationship()
    driver: Mapped[User] = relationship()
