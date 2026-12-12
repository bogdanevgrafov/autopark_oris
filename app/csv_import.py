import csv
import io

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.route import Route
from app.models.trip import Trip
from app.models.user import User
from app.models.vehicle import Vehicle

REQUIRED_COLUMNS = {
    "plate_number",
    "route_name",
    "driver_username",
    "distance",
    "fuel_used",
    "status",
}

ALLOWED_TRIP_STATUSES = {"planned", "in_progress", "done"}


def import_trips_from_csv(db: Session, text: str) -> dict:
    """Функция разбора CSV-текста и сохранения валидных рейсов в базу данных.

    Args:
        db: Session - сессия базы данных
        text: str - содержимое загруженного CSV-файла
    Returns:
        summary: dict - итоги импорта с количеством добавленных и пропущенных строк
    """

    reader = csv.DictReader(io.StringIO(text))

    if not reader.fieldnames:
        return {
            "added": 0,
            "skipped": 0,
            "errors": [],
            "fatal_error": "CSV-файл пустой или не содержит строку заголовков.",
        }

    cleaned_fieldnames = [name.strip() for name in reader.fieldnames]
    reader.fieldnames = cleaned_fieldnames

    missing_columns = REQUIRED_COLUMNS - set(cleaned_fieldnames)
    if missing_columns:
        return {
            "added": 0,
            "skipped": 0,
            "errors": [],
            "fatal_error": (
                "В CSV должны быть колонки: "
                "plate_number, route_name, driver_username, distance, fuel_used, status"
            ),
        }

    added = 0
    skipped = 0
    errors: list[str] = []

    for line_num, row in enumerate(reader, start=2):
        if all(not (value or "").strip() for value in row.values()):
            continue

        plate_number = (row.get("plate_number") or "").strip()
        route_name = (row.get("route_name") or "").strip()
        driver_username = (row.get("driver_username") or "").strip()
        distance_raw = (row.get("distance") or "").strip()
        fuel_raw = (row.get("fuel_used") or "").strip()
        status = (row.get("status") or "").strip()

        vehicle = db.scalar(select(Vehicle).where(Vehicle.plate_number == plate_number))
        if vehicle is None:
            skipped += 1
            errors.append(f"Строка {line_num}: автомобиль «{plate_number}» не найден.")
            continue

        route = db.scalar(select(Route).where(Route.name == route_name))
        if route is None:
            skipped += 1
            errors.append(f"Строка {line_num}: маршрут «{route_name}» не найден.")
            continue

        driver = db.scalar(
            select(User).where(User.username == driver_username, User.role == "driver")
        )
        if driver is None:
            skipped += 1
            errors.append(f"Строка {line_num}: водитель «{driver_username}» не найден.")
            continue

        try:
            distance = int(distance_raw)
        except ValueError:
            skipped += 1
            errors.append(f"Строка {line_num}: пробег «{distance_raw}» должен быть целым числом.")
            continue
        if distance < 0:
            skipped += 1
            errors.append(f"Строка {line_num}: пробег не может быть отрицательным.")
            continue

        try:
            fuel_used = float(fuel_raw.replace(",", "."))
        except ValueError:
            skipped += 1
            errors.append(f"Строка {line_num}: расход топлива «{fuel_raw}» должен быть числом.")
            continue
        if fuel_used < 0:
            skipped += 1
            errors.append(f"Строка {line_num}: расход топлива не может быть отрицательным.")
            continue

        if status not in ALLOWED_TRIP_STATUSES:
            skipped += 1
            errors.append(
                f"Строка {line_num}: статус «{status}» должен быть planned, in_progress или done."
            )
            continue

        db.add(
            Trip(
                vehicle_id=vehicle.id,
                route_id=route.id,
                driver_id=driver.id,
                distance=distance,
                fuel_used=fuel_used,
                status=status,
            )
        )
        vehicle.odometer += distance
        added += 1

    if added > 0:
        db.commit()

    return {
        "added": added,
        "skipped": skipped,
        "errors": errors,
        "fatal_error": None,
    }
