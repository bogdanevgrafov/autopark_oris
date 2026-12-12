from fastapi import APIRouter, File, Request, UploadFile
from fastapi.params import Depends
from fastapi.responses import HTMLResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.csv_import import import_trips_from_csv
from app.database import get_db
from app.dependencies import require_role, require_user
from app.models.trip import Trip
from app.models.user import User
from app.templates import templates

router = APIRouter()


@router.get("/trips", response_class=HTMLResponse)
def trips_list(
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_user),
):
    """Функция отображения страницы со списком рейсов.

    Args:
        request: Request - входящий HTTP-запрос
        db: Session - сессия базы данных
        user: User - текущий авторизованный пользователь
    Returns:
        response: TemplateResponse - HTML-страница со списком рейсов
    """

    trips = db.scalars(select(Trip).order_by(Trip.id)).all()
    return templates.TemplateResponse(
        request=request,
        name="trips_list.html",
        context={"user": user, "trips": trips},
    )


@router.get("/trips/upload", response_class=HTMLResponse)
def trips_upload_page(
    request: Request,
    user: User = Depends(require_role("dispatcher")),
):
    """Функция отображения страницы загрузки CSV-файла с рейсами.

    Args:
        request: Request - входящий HTTP-запрос
        user: User - авторизованный пользователь с ролью dispatcher
    Returns:
        response: TemplateResponse - HTML-страница формы загрузки CSV
    """

    return templates.TemplateResponse(
        request=request,
        name="trips_upload.html",
        context={"user": user, "error": None, "result": None},
    )


@router.post("/trips/upload", response_class=HTMLResponse)
def trips_upload(
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_role("dispatcher")),
    file: UploadFile = File(...),
):
    """Функция обработки загруженного CSV-файла и сохранения рейсов.

    Args:
        request: Request - входящий HTTP-запрос
        db: Session - сессия базы данных
        user: User - авторизованный пользователь с ролью dispatcher
        file: UploadFile - загруженный пользователем CSV-файл
    Returns:
        response: TemplateResponse - HTML-страница с отчётом или сообщением об ошибке
    """

    filename = (file.filename or "").strip().lower()
    if not filename.endswith(".csv"):
        return templates.TemplateResponse(
            request=request,
            name="trips_upload.html",
            context={
                "user": user,
                "error": "Загрузите файл с расширением .csv.",
                "result": None,
            },
        )

    raw_bytes = file.file.read()
    if not raw_bytes:
        return templates.TemplateResponse(
            request=request,
            name="trips_upload.html",
            context={
                "user": user,
                "error": "Загруженный файл пустой.",
                "result": None,
            },
        )

    try:
        text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        return templates.TemplateResponse(
            request=request,
            name="trips_upload.html",
            context={
                "user": user,
                "error": "Файл должен быть в кодировке UTF-8.",
                "result": None,
            },
        )

    result = import_trips_from_csv(db, text)
    if result["fatal_error"]:
        return templates.TemplateResponse(
            request=request,
            name="trips_upload.html",
            context={
                "user": user,
                "error": result["fatal_error"],
                "result": None,
            },
        )

    return templates.TemplateResponse(
        request=request,
        name="trips_upload.html",
        context={
            "user": user,
            "error": None,
            "result": result,
        },
    )
