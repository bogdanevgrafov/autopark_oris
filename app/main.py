from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from starlette.responses import RedirectResponse

from app.database import Base, engine
from app.models.route import Route
from app.models.session import Session
from app.models.trip import Trip
from app.models.user import User
from app.models.vehicle import Vehicle
from app.routes.auth import router as auth_router
from app.routes.trips import router as trips_router
from app.routes.vehicles import router as vehicles_router
from app.seed import init_db
from app.templates import templates

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"
app = FastAPI()
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
Base.metadata.create_all(engine)
init_db()
app.include_router(auth_router)
app.include_router(trips_router)
app.include_router(vehicles_router)


@app.exception_handler(401)
def not_logged_in(request: Request, exc: HTTPException):
    """Функция обработки ошибки 401 с очисткой cookie и переходом на вход.

    Args:
        request: Request - входящий HTTP-запрос
        exc: HTTPException - исключение 401
    Returns:
        response: RedirectResponse - редирект на страницу входа
    """

    response = RedirectResponse("/login", status_code=302)
    response.delete_cookie("session_id")
    return response


@app.exception_handler(403)
def forbidden(request: Request, exc: HTTPException):
    """Функция обработки ошибки 403 с отображением страницы запрета доступа.

    Args:
        request: Request - входящий HTTP-запрос
        exc: HTTPException - исключение 403
    Returns:
        response: TemplateResponse - HTML-страница ошибки 403
    """

    needed_role = None
    if isinstance(exc.detail, dict):
        needed_role = exc.detail.get("needed_role")
    return templates.TemplateResponse(
        request=request,
        name="403.html",
        context={"needed_role": needed_role},
        status_code=403,
    )


@app.get("/")
def read_root():
    """Функция перенаправления с главной страницы в личный кабинет.

    Returns:
        response: RedirectResponse - редирект на /dashboard
    """

    return RedirectResponse("/dashboard", status_code=302)
