import asyncio
import json
from pathlib import Path

from aiohttp import ClientSession, ClientTimeout

from .domain import Lead, lead_payload


class AutomationClient:
    def __init__(self, session: ClientSession, webhook_url: str) -> None:
        self.session = session
        self.webhook_url = webhook_url

    async def submit_lead(self, lead: Lead) -> dict:
        async with self.session.post(
            self.webhook_url,
            json=lead_payload(lead),
            headers={"X-Idempotency-Key": lead.id},
            timeout=ClientTimeout(total=35),
        ) as response:
            response.raise_for_status()
            return await response.json()


async def save_failed_lead(path: str, lead: Lead) -> None:
    await asyncio.to_thread(_append_json_line, Path(path), lead_payload(lead))


def _append_json_line(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as file:
        file.write(json.dumps(payload, ensure_ascii=False) + "\n")
