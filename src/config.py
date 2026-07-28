from dataclasses import dataclass
from os import getenv

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    telegram_bot_token: str
    automation_webhook_url: str
    failed_leads_path: str = "data/failed_leads.jsonl"

    @classmethod
    def from_env(cls) -> "Settings":
        load_dotenv()
        return cls(
            telegram_bot_token=getenv("TELEGRAM_BOT_TOKEN", "").strip(),
            automation_webhook_url=getenv(
                "AUTOMATION_WEBHOOK_URL",
                getenv(
                    "CRM_API_URL",
                    "http://127.0.0.1:5678/webhook/new-lead",
                ),
            ).strip(),
        )
