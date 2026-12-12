import hashlib

from sqlalchemy import func, select

from app.database import Base, SessionLocal, engine
from app.models.route import Route
from app.models.trip import Trip
from app.models.user import User
from app.models.vehicle import Vehicle

USERS = [
    {"username": "dispatcher", "password": "12345", "role": "dispatcher"},
    {"username": "driver1", "password": "12345", "role": "driver"},
    {"username": "driver2", "password": "12345", "role": "driver"},
]

VEHICLES = [
    {"plate_number": "А123ВС77", "model": "ГАЗель Next", "status": "В строю", "odometer": 45000},
    {"plate_number": "В456ОР77", "model": "КАМАЗ 6520", "status": "В строю", "odometer": 128000},
    {"plate_number": "Е789МК77", "model": "Ford Transit", "status": "На ТО", "odometer": 87000},
]

ROUTES = [
    {"name": "Склад - Центр", "start_point": "Центральный склад", "end_point": "ТЦ Охотный ряд", "distance": 25},
    {"name": "Москва - Тверь", "start_point": "Логистический парк Север", "end_point": "База Тверь", "distance": 180},
    {"name": "Аэропорт - Склад", "start_point": "Шереметьево Карго", "end_point": "Центральный склад", "distance": 42},
]

TRIPS = [
    {"vehicle_index": 0, "route_index": 0, "driver_index": 0, "distance": 25, "fuel_used": 4.2, "status": "done"},
    {"vehicle_index": 1, "route_index": 1, "driver_index": 1, "distance": 180, "fuel_used": 48.5, "status": "in_progress"},
    {"vehicle_index": 2, "route_index": 2, "driver_index": 0, "distance": 0, "fuel_used": 0.0, "status": "planned"},
]


def hash_password(password):
    """Функция хэширования пароля для начального заполнения базы данных.

    Args:
        password: str - исходный пароль в открытом виде
    Returns:
        digest: str - SHA-256 хэш пароля
    """

    return hashlib.sha256(password.encode()).hexdigest()


def init_db():
    """Функция создания таблиц и заполнения базы данных начальными записями."""

    Base.metadata.create_all(engine)

    with SessionLocal() as db:
        users_count = db.scalar(select(func.count()).select_from(User))
        if users_count == 0:
            for item in USERS:
                db.add(User(
                    username=item["username"],
                    password=hash_password(item["password"]),
                    role=item["role"],
                ))

        vehicles_count = db.scalar(select(func.count()).select_from(Vehicle))
        if vehicles_count == 0:
            for item in VEHICLES:
                db.add(Vehicle(
                    plate_number=item["plate_number"],
                    model=item["model"],
                    status=item["status"],
                    odometer=item["odometer"],
                ))

        db.flush()

        routes_count = db.scalar(select(func.count()).select_from(Route))
        if routes_count == 0:
            for item in ROUTES:
                db.add(Route(
                    name=item["name"],
                    start_point=item["start_point"],
                    end_point=item["end_point"],
                    distance=item["distance"],
                ))
            db.flush()

        trips_count = db.scalar(select(func.count()).select_from(Trip))
        if trips_count == 0:
            vehicles = db.scalars(select(Vehicle).order_by(Vehicle.id)).all()
            routes = db.scalars(select(Route).order_by(Route.id)).all()
            drivers = db.scalars(select(User).where(User.role == "driver").order_by(User.id)).all()

            if vehicles and routes and drivers:
                for item in TRIPS:
                    vehicle = vehicles[item["vehicle_index"] % len(vehicles)]
                    route = routes[item["route_index"] % len(routes)]
                    driver = drivers[item["driver_index"] % len(drivers)]
                    db.add(Trip(
                        vehicle_id=vehicle.id,
                        route_id=route.id,
                        driver_id=driver.id,
                        distance=item["distance"],
                        fuel_used=item["fuel_used"],
                        status=item["status"],
                    ))

        db.commit()


if __name__ == "__main__":
    init_db()
