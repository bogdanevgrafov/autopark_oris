import hashlib
import secrets

from fastapi.params import Depends
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session as DBSession
from starlette.requests import Request

from app.database import get_db
from app.models.session import Session
from app.models.user import User


def hash_password(password: str) -> str:
    """Функция хэширования пароля.

    Args:
        password: str - исходный пароль в открытом виде
    Returns:
        digest: str - SHA-256 хэш пароля
    """

    return hashlib.sha256(password.encode()).hexdigest()


def check_credentials(db: DBSession, username: str, password: str) -> User | None:
    """Функция проверки логина и пароля пользователя.

    Args:
        db: DBSession - сессия базы данных
        username: str - логин пользователя
        password: str - пароль из формы входа
    Returns:
        user: User | None - найденный пользователь или None при ошибке входа
    """

    user = db.scalar(select(User).where(User.username == username))
    if user is None:
        return None
    if user.password != hash_password(password):
        return None
    return user


def login_user(db: DBSession, response: Response, user: User) -> str:
    """Функция создания cookie-сессии для авторизованного пользователя.

    Args:
        db: DBSession - сессия базы данных
        response: Response - HTTP-ответ для установки cookie
        user: User - авторизованный пользователь
    Returns:
        session_id: str - сгенерированный идентификатор сессии
    """

    session_id = secrets.token_hex(16)
    db.add(Session(session_id=session_id, user_id=user.id))
    db.commit()
    response.set_cookie("session_id", session_id, httponly=True, samesite="lax")
    return session_id


def get_current_user(
    request: Request,
    db: DBSession = Depends(get_db),
) -> User | None:
    """Функция получения текущего пользователя по cookie-сессии.

    Args:
        request: Request - входящий HTTP-запрос
        db: DBSession - сессия базы данных
    Returns:
        user: User | None - текущий пользователь или None, если сессия не найдена
    """

    session_id = request.cookies.get("session_id")
    if not session_id:
        return None

    session = db.scalar(select(Session).where(Session.session_id == session_id))
    if session is None:
        return None

    return session.user


def logout_user(db: DBSession, response: Response, request: Request) -> None:
    """Функция завершения сессии и удаления cookie пользователя.

    Args:
        db: DBSession - сессия базы данных
        response: Response - HTTP-ответ для удаления cookie
        request: Request - входящий HTTP-запрос
    """

    session_id = request.cookies.get("session_id")
    if session_id is not None:
        session = db.scalar(select(Session).where(Session.session_id == session_id))
        if session is not None:
            db.delete(session)
            db.commit()
    response.delete_cookie("session_id")
