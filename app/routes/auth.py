from fastapi import APIRouter, Form, Request
from fastapi.params import Depends
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import check_credentials, hash_password, login_user, logout_user
from app.database import get_db
from app.dependencies import require_role, require_user
from app.models.user import User
from app.templates import templates

router = APIRouter()


@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request, error: str | None = None):
    """Функция отображения страницы входа.

    Args:
        request: Request - входящий HTTP-запрос
        error: str | None - код ошибки входа из query-параметра
    Returns:
        response: TemplateResponse - HTML-страница формы входа
    """

    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={"error": error},
    )


@router.post("/api/login", response_class=RedirectResponse)
def login(
    db: Session = Depends(get_db),
    username: str = Form(),
    password: str = Form(),
):
    """Функция авторизации пользователя по логину и паролю.

    Args:
        db: Session - сессия базы данных
        username: str - логин из формы входа
        password: str - пароль из формы входа
    Returns:
        response: RedirectResponse - редирект в кабинет или обратно на вход при ошибке
    """

    username = username.strip()
    user = check_credentials(db, username, password)
    if user is None:
        return RedirectResponse("/login?error=wrong", status_code=302)

    response = RedirectResponse("/dashboard", status_code=302)
    login_user(db, response, user)
    return response


@router.get("/register", response_class=HTMLResponse)
def register_page(request: Request, error: str | None = None):
    """Функция отображения страницы регистрации.

    Args:
        request: Request - входящий HTTP-запрос
        error: str | None - код ошибки регистрации из query-параметра
    Returns:
        response: TemplateResponse - HTML-страница формы регистрации
    """

    return templates.TemplateResponse(
        request=request,
        name="register.html",
        context={"error": error},
    )


@router.post("/api/register", response_class=RedirectResponse)
def register(
    db: Session = Depends(get_db),
    username: str = Form(),
    password: str = Form(),
    role: str = Form(),
):
    """Функция регистрации нового пользователя.

    Args:
        db: Session - сессия базы данных
        username: str - логин нового пользователя
        password: str - пароль нового пользователя
        role: str - выбранная роль пользователя
    Returns:
        response: RedirectResponse - редирект на вход или обратно на регистрацию при ошибке
    """

    username = username.strip()
    password = password.strip()

    if not username or not password:
        return RedirectResponse("/register?error=empty", status_code=302)

    if role not in {"dispatcher", "driver"}:
        return RedirectResponse("/register?error=badrole", status_code=302)

    if db.scalar(select(User).where(User.username == username)) is not None:
        return RedirectResponse("/register?error=exists", status_code=302)

    db.add(User(username=username, password=hash_password(password), role=role))
    db.commit()
    return RedirectResponse("/login", status_code=302)


@router.post("/api/logout", response_class=RedirectResponse)
def logout(
    request: Request,
    db: Session = Depends(get_db),
):
    """Функция выхода пользователя из системы.

    Args:
        request: Request - входящий HTTP-запрос
        db: Session - сессия базы данных
    Returns:
        response: RedirectResponse - редирект на страницу входа
    """

    response = RedirectResponse("/login", status_code=302)
    logout_user(db, response, request)
    return response


@router.get("/dashboard", response_class=HTMLResponse)
def dashboard_page(
    request: Request,
    user: User = Depends(require_user),
):
    """Функция отображения личного кабинета пользователя.

    Args:
        request: Request - входящий HTTP-запрос
        user: User - текущий авторизованный пользователь
    Returns:
        response: TemplateResponse - HTML-страница личного кабинета
    """

    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={"user": user},
    )


@router.get("/dispatcher-only", response_class=HTMLResponse)
def dispatcher_only_page(
    request: Request,
    user: User = Depends(require_role("dispatcher")),
):
    """Функция отображения закрытой страницы для диспетчера.

    Args:
        request: Request - входящий HTTP-запрос
        user: User - авторизованный пользователь с ролью dispatcher
    Returns:
        response: TemplateResponse - HTML-страница раздела диспетчера
    """

    return templates.TemplateResponse(
        request=request,
        name="dispatcher_only.html",
        context={"user": user},
    )
