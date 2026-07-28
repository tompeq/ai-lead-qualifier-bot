import asyncio
import logging

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
)
from aiohttp import ClientError, ClientSession

from .config import Settings
from .domain import Lead, normalize_phone
from .services import AutomationClient, save_failed_lead


class LeadForm(StatesGroup):
    name = State()
    phone = State()
    request = State()


def create_router(settings: Settings) -> Router:
    router = Router()

    @router.message(CommandStart())
    async def start(message: Message, state: FSMContext) -> None:
        await state.clear()
        await state.set_state(LeadForm.name)
        await message.answer(
            "Привет! Я помогу подобрать квартиру и передам заявку менеджеру.\n"
            "Как к вам обращаться?"
        )

    @router.message(Command("cancel"))
    async def cancel(message: Message, state: FSMContext) -> None:
        await state.clear()
        await message.answer(
            "Диалог отменён. Чтобы начать заново, отправьте /start",
            reply_markup=ReplyKeyboardRemove(),
        )

    @router.message(LeadForm.name, F.text)
    async def receive_name(message: Message, state: FSMContext) -> None:
        name = message.text.strip()
        if len(name) < 2:
            await message.answer("Имя слишком короткое, попробуйте ещё раз")
            return

        await state.update_data(name=name[:80])
        await state.set_state(LeadForm.phone)
        await message.answer(
            "Оставьте номер телефона или нажмите кнопку ниже",
            reply_markup=ReplyKeyboardMarkup(
                keyboard=[
                    [
                        KeyboardButton(
                            text="Отправить мой номер", request_contact=True
                        )
                    ]
                ],
                resize_keyboard=True,
                one_time_keyboard=True,
            ),
        )

    @router.message(LeadForm.phone)
    async def receive_phone(message: Message, state: FSMContext) -> None:
        raw_phone = (
            message.contact.phone_number
            if message.contact is not None
            else message.text or ""
        )
        phone = normalize_phone(raw_phone)
        if phone is None:
            await message.answer(
                "Не получилось распознать номер. "
                "Отправьте его в формате +7 999 123-45-67"
            )
            return

        await state.update_data(phone=phone)
        await state.set_state(LeadForm.request)
        await message.answer(
            "Коротко опишите запрос. Например: "
            "«Хочу двухкомнатную квартиру до 8 млн, нужна ипотека»",
            reply_markup=ReplyKeyboardRemove(),
        )

    @router.message(LeadForm.request, F.text)
    async def receive_request(message: Message, state: FSMContext) -> None:
        request_text = message.text.strip()
        if len(request_text) < 10:
            await message.answer("Добавьте немного подробностей к запросу")
            return

        data = await state.get_data()
        await state.clear()
        user = message.from_user
        lead = Lead(
            telegram_user_id=user.id,
            telegram_username=user.username,
            name=data["name"],
            phone=data["phone"],
            request=request_text[:1000],
        )

        await message.answer("Обрабатываю заявку...")

        async with ClientSession() as session:
            automation = AutomationClient(
                session, settings.automation_webhook_url
            )

            try:
                result = await automation.submit_lead(lead)
                qualification = result["qualification"]
                delivery_text = "Заявка передана менеджеру."
            except (ClientError, TimeoutError, KeyError, TypeError) as error:
                logging.getLogger(__name__).error(
                    "Automation workflow failed: %s", error
                )
                await save_failed_lead(settings.failed_leads_path, lead)
                delivery_text = (
                    "Автоматизация временно недоступна, поэтому заявка сохранена "
                    "в резерв и не потеряется."
                )
                qualification = {
                    "category": "unknown",
                    "priority": 0,
                    "summary": lead.request[:160],
                    "source": "local_backup",
                }

        await message.answer(
            f"{delivery_text}\n\n"
            f"Категория: {qualification['category']}\n"
            f"Приоритет: {qualification['priority']}/5\n"
            f"Кратко: {qualification['summary']}"
        )

    @router.message()
    async def fallback(message: Message) -> None:
        await message.answer("Чтобы оставить заявку, отправьте /start")

    return router


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    settings = Settings.from_env()
    if not settings.telegram_bot_token:
        raise RuntimeError(
            "TELEGRAM_BOT_TOKEN is empty. Copy .env.example to .env "
            "and add the token from @BotFather."
        )

    bot = Bot(token=settings.telegram_bot_token)
    dispatcher = Dispatcher()
    dispatcher.include_router(create_router(settings))
    await dispatcher.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
