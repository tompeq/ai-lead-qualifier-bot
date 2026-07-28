from dataclasses import asdict, dataclass
from datetime import UTC, datetime
import re
from uuid import uuid4


@dataclass(frozen=True)
class Lead:
    telegram_user_id: int
    telegram_username: str | None
    name: str
    phone: str
    request: str
    id: str = ""
    created_at: str = ""

    def __post_init__(self) -> None:
        if not self.id:
            object.__setattr__(self, "id", str(uuid4()))
        if not self.created_at:
            object.__setattr__(
                self, "created_at", datetime.now(UTC).isoformat()
            )


def normalize_phone(value: str) -> str | None:
    digits = re.sub(r"\D", "", value)

    if len(digits) == 10:
        digits = "7" + digits
    elif len(digits) == 11 and digits.startswith("8"):
        digits = "7" + digits[1:]

    if len(digits) != 11 or not digits.startswith("7"):
        return None

    return f"+{digits}"


def lead_payload(lead: Lead) -> dict:
    return asdict(lead)
