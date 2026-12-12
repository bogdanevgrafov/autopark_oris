import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.dependencies import require_user
from app.main import app


def test_require_user_raises_401_for_guest():
    """Тест выброса ошибки 401 при отсутствии авторизованного пользователя."""

    with pytest.raises(HTTPException) as exc_info:
        require_user(None)

    assert exc_info.value.status_code == 401


def test_login_page_opens():
    """Тест открытия страницы входа."""

    client = TestClient(app)
    response = client.get("/login")

    assert response.status_code == 200


def test_vehicles_requires_login():
    """Тест редиректа гостя со списка автомобилей на страницу входа."""

    client = TestClient(app)
    response = client.get("/vehicles", follow_redirects=False)

    assert response.status_code == 302
    assert response.headers["Location"] == "/login"


def test_trips_requires_login():
    """Тест редиректа гостя со списка рейсов на страницу входа."""

    client = TestClient(app)
    response = client.get("/trips", follow_redirects=False)

    assert response.status_code == 302
    assert response.headers["Location"] == "/login"


def test_driver_gets_403_on_dispatcher_page():
    """Тест запрета доступа водителю к странице диспетчера."""

    with TestClient(app) as client:
        client.post("/api/login", data={"username": "driver1", "password": "12345"})

        response = client.get("/dispatcher-only")
        assert response.status_code == 403

        client.post("/api/logout")


def test_dispatcher_toggles_vehicle_status():
    """Тест переключения статуса автомобиля диспетчером через API."""

    with TestClient(app) as client:
        client.post("/api/login", data={"username": "dispatcher", "password": "12345"})

        first_response = client.post("/api/vehicles/1/toggle-status")
        assert first_response.status_code == 200
        first_status = first_response.json()["status"]

        second_response = client.post("/api/vehicles/1/toggle-status")
        assert second_response.status_code == 200
        second_status = second_response.json()["status"]
        assert second_status != first_status

        client.post("/api/logout")
