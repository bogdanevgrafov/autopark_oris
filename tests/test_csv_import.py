from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.csv_import import import_trips_from_csv
from app.database import Base
from app.models.route import Route
from app.models.trip import Trip
from app.models.user import User
from app.models.vehicle import Vehicle


def test_csv_missing_columns():
    """Тест отклонения CSV без обязательных колонок."""

    result = import_trips_from_csv(None, "plate_number,distance\nА123ВС77,10\n")

    assert result["added"] == 0
    assert result["fatal_error"] is not None


def test_csv_import_valid_row():
    """Тест импорта валидной строки CSV с увеличением пробега автомобиля."""

    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)
    db = SessionLocal()

    vehicle = Vehicle(plate_number="А123ВС77", model="ГАЗель Next", status="В строю", odometer=45000)
    route = Route(name="Склад - Центр", start_point="Склад", end_point="Центр", distance=25)
    driver = User(username="driver1", password="123", role="driver")
    db.add_all([vehicle, route, driver])
    db.commit()

    csv_text = (
        "plate_number,route_name,driver_username,distance,fuel_used,status\n"
        "А123ВС77,Склад - Центр,driver1,35,5.4,done\n"
    )
    result = import_trips_from_csv(db, csv_text)

    assert result["added"] == 1
    assert result["skipped"] == 0
    assert len(db.scalars(select(Trip)).all()) == 1
    db.refresh(vehicle)
    assert vehicle.odometer == 45035

    db.close()
    engine.dispose()


def test_csv_import_skips_invalid_row():
    """Тест пропуска ошибочной строки CSV при неизвестном автомобиле."""

    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)
    db = SessionLocal()

    route = Route(name="Склад - Центр", start_point="Склад", end_point="Центр", distance=25)
    driver = User(username="driver1", password="123", role="driver")
    db.add_all([route, driver])
    db.commit()

    csv_text = (
        "plate_number,route_name,driver_username,distance,fuel_used,status\n"
        "НЕТ999,Склад - Центр,driver1,35,5.4,done\n"
    )
    result = import_trips_from_csv(db, csv_text)

    assert result["added"] == 0
    assert result["skipped"] == 1
    assert len(result["errors"]) == 1

    db.close()
    engine.dispose()
