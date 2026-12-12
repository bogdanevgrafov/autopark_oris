from fastapi import Depends, HTTPException

from app.auth import get_current_user
from app.models.user import User

ROLE_LEVELS = {"driver": 1, "dispatcher": 2}


def require_user(user: User | None = Depends(get_current_user)) -> User:
    """Функция проверки обязательной авторизации пользователя.

    Args:
        user: User | None - текущий пользователь из cookie-сессии
    Returns:
        user: User - подтверждённый пользователь
    """

    if user is None:
        raise HTTPException(status_code=401, detail="Unauthorized")
    return user


def require_role(min_role: str):
    """Функция создания зависимости для проверки минимальной роли доступа.

    Args:
        min_role: str - требуемая роль пользователя
    Returns:
        checker: Callable - функция-зависимость проверки роли
    """

    def checker(user: User = Depends(require_user)) -> User:
        """Функция проверки уровня роли авторизованного пользователя.

        Args:
            user: User - авторизованный пользователь
        Returns:
            user: User - пользователь с достаточным уровнем прав
        """

        if ROLE_LEVELS[user.role] < ROLE_LEVELS[min_role]:
            raise HTTPException(
                status_code=403,
                detail={
                    "message": f"Forbidden. Required role: {min_role}",
                    "needed_role": min_role,
                },
            )
        return user

    return checker
