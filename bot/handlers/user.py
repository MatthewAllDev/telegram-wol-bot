import logging
from aiogram import Router, F
from aiogram.types import CallbackQuery

from bot.db.crud import get_device_by_id, list_user_devices
from bot.keyboards.user import devices_kb
from bot.services.i18n import t
from bot.services.wol import wake_device

router = Router()
logger = logging.getLogger(__name__)


@router.callback_query(F.data.startswith("wake:"))
async def wake_device_callback(callback: CallbackQuery, db_user, lang: str):
    await callback.answer()
    try:
        device_id = int(callback.data.split(":", 1)[1])
    except (IndexError, ValueError):
        return

    session_factory = callback.bot.db_session_factory
    async with session_factory() as session:
        device = await get_device_by_id(session, device_id)
        user_devices = await list_user_devices(session, db_user.id)
        if not device or device_id not in {d.id for d in user_devices}:
            await callback.message.answer(t("device_not_found", lang))
            return
        wake_device(device.mac_address)
        logger.info("WoL by user %s for device %s", db_user.tg_id, device.mac_address)
        await callback.message.answer(t("wakeup_sent", lang))
        devices = user_devices
    await callback.message.answer(
        t("devices", lang),
        reply_markup=devices_kb(devices, lang, db_user.is_admin),
    )
