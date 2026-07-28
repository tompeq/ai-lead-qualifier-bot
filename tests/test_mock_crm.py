import asyncio

from aiohttp import ClientSession, web

from src import mock_crm


def test_mock_crm_creates_and_deduplicates_leads(tmp_path) -> None:
    async def scenario() -> None:
        mock_crm.LEADS_PATH = tmp_path / "leads.jsonl"
        app = web.Application()
        app.router.add_post("/leads", mock_crm.create_lead)
        app.router.add_get("/leads", mock_crm.list_leads)

        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, "127.0.0.1", 0)
        await site.start()
        port = site._server.sockets[0].getsockname()[1]

        payload = {
            "id": "demo-lead-1",
            "name": "Иван",
            "phone": "+79991234567",
            "request": "Хочу квартиру в ипотеку",
            "qualification": {
                "category": "mortgage",
                "priority": 4,
                "summary": "Квартира в ипотеку",
                "source": "rules",
            },
        }

        try:
            async with ClientSession() as session:
                first = await session.post(
                    f"http://127.0.0.1:{port}/leads", json=payload
                )
                second = await session.post(
                    f"http://127.0.0.1:{port}/leads", json=payload
                )
                listing = await session.get(
                    f"http://127.0.0.1:{port}/leads"
                )

                assert first.status == 201
                assert (await first.json())["created"] is True
                assert second.status == 200
                assert (await second.json())["duplicate"] is True
                assert len((await listing.json())["items"]) == 1
        finally:
            await runner.cleanup()

    asyncio.run(scenario())

