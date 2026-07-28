import pytest

from src.domain import Lead, lead_payload, normalize_phone


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("+7 999 123-45-67", "+79991234567"),
        ("8 (999) 123-45-67", "+79991234567"),
        ("9991234567", "+79991234567"),
        ("123", None),
        ("+1 555 123 4567", None),
    ],
)
def test_normalize_phone(raw: str, expected: str | None) -> None:
    assert normalize_phone(raw) == expected


def test_lead_payload_contains_data_for_n8n() -> None:
    lead = Lead(
        telegram_user_id=42,
        telegram_username="tester",
        name="Иван",
        phone="+79991234567",
        request="Хочу квартиру в ипотеку",
        id="fixed-id",
        created_at="2026-07-28T00:00:00+00:00",
    )

    assert lead_payload(lead) == {
        "telegram_user_id": 42,
        "telegram_username": "tester",
        "name": "Иван",
        "phone": "+79991234567",
        "request": "Хочу квартиру в ипотеку",
        "id": "fixed-id",
        "created_at": "2026-07-28T00:00:00+00:00",
    }
