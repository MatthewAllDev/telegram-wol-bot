from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.types import Message, CallbackQuery

from bot.db.crud import list_user_devices
from bot.keyboards.user import devices_kb, user_main_kb
from bot.services.i18n import t

router = Router()


async def _send_main(message: Message, user, lang: str) -> None:
    session_factory = message.bot.db_session_factory
    async with session_factory() as session:
        devices = await list_user_devices(session, user.id)
    if not devices:
        await message.answer(t("no_devices", lang), reply_markup=user_main_kb(lang, user.is_admin))
        return
    await message.answer(
        t("devices", lang),
        reply_markup=devices_kb(devices, lang, user.is_admin),
    )


@router.message(CommandStart())
async def cmd_start(message: Message, db_user, lang: str):
    await message.answer(t("welcome", lang))
    await _send_main(message, db_user, lang)


@router.callback_query(F.data == "refresh")
async def refresh_callback(callback: CallbackQuery, db_user, lang: str):
    await callback.answer()
    session_factory = callback.bot.db_session_factory
    async with session_factory() as session:
        devices = await list_user_devices(session, db_user.id)
    if not devices:
        await callback.message.answer(
            t("no_devices", lang),
            reply_markup=user_main_kb(lang, db_user.is_admin),
        )
        return
    await callback.message.answer(
        t("devices", lang),
        reply_markup=devices_kb(devices, lang, db_user.is_admin),
    )
