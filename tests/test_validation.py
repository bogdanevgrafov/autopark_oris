import pytest

from app.routes.vehicles import _validate_vehicle_form


def test_validate_vehicle_ok():
    """Тест успешной валидации формы автомобиля с обрезкой пробелов."""

    data, error = _validate_vehicle_form("  А123ВС77 ", " ГАЗель Next ", " В строю ", " 45000 ")

    assert error is None
    assert data["plate_number"] == "А123ВС77"
    assert data["model"] == "ГАЗель Next"
    assert data["status"] == "В строю"
    assert data["odometer"] == 45000


@pytest.mark.parametrize(
    "plate, model, status, odometer, expected_error",
    [
        ("", "ГАЗель Next", "В строю", "45000", "empty_plate"),
        ("А123ВС77", "", "В строю", "45000", "empty_model"),
        ("А123ВС77", "ГАЗель Next", "Сломана", "45000", "bad_status"),
        ("А123ВС77", "ГАЗель Next", "В строю", "-5", "bad_odometer"),
    ],
)
def test_validate_vehicle_errors(plate, model, status, odometer, expected_error):
    """Тест ошибок валидации при некорректных данных формы автомобиля.

    Args:
        plate: str - государственный номер автомобиля
        model: str - модель автомобиля
        status: str - статус автомобиля
        odometer: str - пробег автомобиля
        expected_error: str - ожидаемый код ошибки
    """

    data, error = _validate_vehicle_form(plate, model, status, odometer)

    assert data is None
    assert error == expected_error
