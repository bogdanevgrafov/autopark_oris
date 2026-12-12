from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.params import Depends
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_role, require_user
from app.models.user import User
from app.models.vehicle import Vehicle
from app.templates import templates

ALLOWED_STATUSES = {"В строю", "На ТО"}

router = APIRouter()


def _validate_vehicle_form(
    plate_number: str,
    model: str,
    status: str,
    odometer_raw: str,
) -> tuple[dict | None, str | None]:
    """Функция валидации данных формы создания и редактирования автомобиля.

    Args:
        plate_number: str - государственный номер автомобиля
        model: str - модель автомобиля
        status: str - статус автомобиля
        odometer_raw: str - строковое значение пробега из формы
    Returns:
        result: tuple[dict | None, str | None] - очищенные данные или код ошибки
    """

    plate_number = plate_number.strip()
    model = model.strip()
    status = status.strip()
    odometer_raw = odometer_raw.strip()

    if not plate_number:
        return None, "empty_plate"
    if not model:
        return None, "empty_model"
    if status not in ALLOWED_STATUSES:
        return None, "bad_status"
    if not odometer_raw.isdigit():
        return None, "bad_odometer"

    odometer = int(odometer_raw)
    return {
        "plate_number": plate_number,
        "model": model,
        "status": status,
        "odometer": odometer,
    }, None


@router.get("/vehicles", response_class=HTMLResponse)
def vehicles_list(
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_user),
):
    """Функция отображения списка всех автомобилей.

    Args:
        request: Request - входящий HTTP-запрос
        db: Session - сессия базы данных
        user: User - текущий авторизованный пользователь
    Returns:
        response: TemplateResponse - HTML-страница со списком автомобилей
    """

    vehicles = db.scalars(select(Vehicle).order_by(Vehicle.id)).all()
    return templates.TemplateResponse(
        request=request,
        name="vehicles_list.html",
        context={"user": user, "vehicles": vehicles},
    )


@router.get("/vehicles/{vehicle_id:int}", response_class=HTMLResponse)
def vehicle_detail(
    vehicle_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_user),
):
    """Функция отображения карточки конкретного автомобиля.

    Args:
        vehicle_id: int - идентификатор автомобиля
        request: Request - входящий HTTP-запрос
        db: Session - сессия базы данных
        user: User - текущий авторизованный пользователь
    Returns:
        response: TemplateResponse - HTML-страница карточки автомобиля
    """

    vehicle = db.scalar(select(Vehicle).where(Vehicle.id == vehicle_id))
    if vehicle is None:
        raise HTTPException(status_code=404, detail="Vehicle not found")

    return templates.TemplateResponse(
        request=request,
        name="vehicle_detail.html",
        context={"user": user, "vehicle": vehicle},
    )


@router.get("/vehicles/create", response_class=HTMLResponse)
def vehicle_create_page(
    request: Request,
    user: User = Depends(require_role("dispatcher")),
    error: str | None = None,
):
    """Функция отображения формы создания автомобиля.

    Args:
        request: Request - входящий HTTP-запрос
        user: User - авторизованный пользователь с ролью dispatcher
        error: str | None - код ошибки валидации из query-параметра
    Returns:
        response: TemplateResponse - HTML-страница создания автомобиля
    """

    return templates.TemplateResponse(
        request=request,
        name="vehicle_create.html",
        context={"user": user, "error": error},
    )


@router.post("/vehicles/create", response_class=RedirectResponse)
def vehicle_create(
    db: Session = Depends(get_db),
    user: User = Depends(require_role("dispatcher")),
    plate_number: str = Form(),
    model: str = Form(),
    status: str = Form(),
    odometer: str = Form(),
):
    """Функция сохранения нового автомобиля в базу данных.

    Args:
        db: Session - сессия базы данных
        user: User - авторизованный пользователь с ролью dispatcher
        plate_number: str - государственный номер автомобиля
        model: str - модель автомобиля
        status: str - текущий статус автомобиля
        odometer: str - пробег автомобиля из формы
    Returns:
        response: RedirectResponse - редирект на список автомобилей или форму при ошибке
    """

    data, error = _validate_vehicle_form(plate_number, model, status, odometer)
    if error is not None:
        return RedirectResponse(f"/vehicles/create?error={error}", status_code=302)

    existing = db.scalar(select(Vehicle).where(Vehicle.plate_number == data["plate_number"]))
    if existing is not None:
        return RedirectResponse("/vehicles/create?error=plate_exists", status_code=302)

    db.add(Vehicle(**data))
    db.commit()
    return RedirectResponse("/vehicles", status_code=302)


@router.get("/vehicles/{vehicle_id:int}/edit", response_class=HTMLResponse)
def vehicle_edit_page(
    vehicle_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_role("dispatcher")),
    error: str | None = None,
):
    """Функция отображения формы редактирования автомобиля.

    Args:
        vehicle_id: int - идентификатор автомобиля
        request: Request - входящий HTTP-запрос
        db: Session - сессия базы данных
        user: User - авторизованный пользователь с ролью dispatcher
        error: str | None - код ошибки валидации из query-параметра
    Returns:
        response: TemplateResponse - HTML-страница редактирования автомобиля
    """

    vehicle = db.scalar(select(Vehicle).where(Vehicle.id == vehicle_id))
    if vehicle is None:
        raise HTTPException(status_code=404, detail="Vehicle not found")

    return templates.TemplateResponse(
        request=request,
        name="vehicle_edit.html",
        context={"user": user, "vehicle": vehicle, "error": error},
    )


@router.post("/vehicles/{vehicle_id:int}/edit", response_class=RedirectResponse)
def vehicle_edit(
    vehicle_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_role("dispatcher")),
    plate_number: str = Form(),
    model: str = Form(),
    status: str = Form(),
    odometer: str = Form(),
):
    """Функция обновления данных автомобиля в базе данных.

    Args:
        vehicle_id: int - идентификатор автомобиля
        db: Session - сессия базы данных
        user: User - авторизованный пользователь с ролью dispatcher
        plate_number: str - государственный номер автомобиля
        model: str - модель автомобиля
        status: str - текущий статус автомобиля
        odometer: str - пробег автомобиля из формы
    Returns:
        response: RedirectResponse - редирект на карточку или форму при ошибке
    """

    vehicle = db.scalar(select(Vehicle).where(Vehicle.id == vehicle_id))
    if vehicle is None:
        raise HTTPException(status_code=404, detail="Vehicle not found")

    data, error = _validate_vehicle_form(plate_number, model, status, odometer)
    if error is not None:
        return RedirectResponse(f"/vehicles/{vehicle_id}/edit?error={error}", status_code=302)

    duplicate = db.scalar(
        select(Vehicle).where(
            Vehicle.plate_number == data["plate_number"],
            Vehicle.id != vehicle_id,
        )
    )
    if duplicate is not None:
        return RedirectResponse(f"/vehicles/{vehicle_id}/edit?error=plate_exists", status_code=302)

    vehicle.plate_number = data["plate_number"]
    vehicle.model = data["model"]
    vehicle.status = data["status"]
    vehicle.odometer = data["odometer"]
    db.commit()
    return RedirectResponse(f"/vehicles/{vehicle_id}", status_code=302)


@router.post("/vehicles/{vehicle_id:int}/delete", response_class=RedirectResponse)
def vehicle_delete(
    vehicle_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_role("dispatcher")),
):
    """Функция удаления автомобиля из базы данных.

    Args:
        vehicle_id: int - идентификатор автомобиля
        db: Session - сессия базы данных
        user: User - авторизованный пользователь с ролью dispatcher
    Returns:
        response: RedirectResponse - редирект на список автомобилей
    """

    vehicle = db.scalar(select(Vehicle).where(Vehicle.id == vehicle_id))
    if vehicle is None:
        raise HTTPException(status_code=404, detail="Vehicle not found")

    db.delete(vehicle)
    db.commit()
    return RedirectResponse("/vehicles", status_code=302)


@router.post("/api/vehicles/{vehicle_id:int}/toggle-status")
def toggle_vehicle_status(
    vehicle_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_role("dispatcher")),
):
    """Функция переключения статуса автомобиля через JSON API.

    Args:
        vehicle_id: int - идентификатор автомобиля
        db: Session - сессия базы данных
        user: User - авторизованный пользователь с ролью dispatcher
    Returns:
        payload: dict - идентификатор и обновлённый статус автомобиля
    """

    vehicle = db.scalar(select(Vehicle).where(Vehicle.id == vehicle_id))
    if vehicle is None:
        raise HTTPException(status_code=404, detail="Vehicle not found")

    if vehicle.status == "В строю":
        vehicle.status = "На ТО"
    else:
        vehicle.status = "В строю"

    db.commit()
    return {"id": vehicle.id, "status": vehicle.status}
