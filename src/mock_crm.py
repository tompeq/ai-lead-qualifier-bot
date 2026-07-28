import json
from os import getenv
from pathlib import Path

from aiohttp import web
from dotenv import load_dotenv


LEADS_PATH = Path("data/mock_crm_leads.jsonl")


def read_leads() -> list[dict]:
    if not LEADS_PATH.exists():
        return []

    with LEADS_PATH.open(encoding="utf-8") as file:
        return [json.loads(line) for line in file if line.strip()]


async def create_lead(request: web.Request) -> web.Response:
    payload = await request.json()
    required = {"id", "name", "phone", "request", "qualification"}

    if not required.issubset(payload):
        return web.json_response(
            {"error": "required fields are missing"}, status=400
        )

    leads = read_leads()
    if any(lead["id"] == payload["id"] for lead in leads):
        return web.json_response({"id": payload["id"], "duplicate": True})

    LEADS_PATH.parent.mkdir(parents=True, exist_ok=True)
    with LEADS_PATH.open("a", encoding="utf-8") as file:
        file.write(json.dumps(payload, ensure_ascii=False) + "\n")

    print(
        f"New lead: {payload['name']} | "
        f"{payload['qualification']['category']} | {payload['phone']}"
    )
    return web.json_response({"id": payload["id"], "created": True}, status=201)


async def list_leads(_: web.Request) -> web.Response:
    return web.json_response({"items": read_leads()})


def main() -> None:
    load_dotenv()
    port = int(getenv("MOCK_CRM_PORT", "8081"))
    host = getenv("MOCK_CRM_HOST", "127.0.0.1")
    app = web.Application()
    app.router.add_post("/leads", create_lead)
    app.router.add_get("/leads", list_leads)
    web.run_app(app, host=host, port=port)


if __name__ == "__main__":
    main()
