import logging
import re

from aiogram import Router, F
from aiogram.exceptions import TelegramBadRequest
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.types import CallbackQuery, Message

from bot.db.crud import (
    assign_device_to_user,
    create_device,
    delete_device,
    get_device_by_id,
    get_device_by_mac,
    list_user_devices,
    list_devices,
    list_users,
    set_user_admin,
    set_user_display_name,
    unassign_device_from_user,
)
from bot.db.models import User
from bot.keyboards.admin import admin_main_kb, admin_devices_kb, admin_users_kb, devices_kb, users_kb
from bot.keyboards.user import devices_kb as user_devices_kb, user_main_kb
from bot.services.i18n import t
from bot.services.wol import wake_device

router = Router()
logger = logging.getLogger(__name__)

MAC_REGEX = re.compile(r"^([0-9A-Fa-f]{2}[:\-]){5}([0-9A-Fa-f]{2})$")


class AdminStates(StatesGroup):
    add_mac = State()
    add_name = State()
    select_user_for_assign = State()
    select_device_for_assign = State()
    select_user_for_unassign = State()
    select_device_for_unassign = State()
    select_user_for_rename = State()
    rename_user = State()
    select_user_for_set_admin = State()
    select_user_for_unset_admin = State()
    select_device_for_delete = State()
    select_device_for_wake = State()


def _is_admin(user) -> bool:
    return bool(user and user.is_admin)


def _is_superadmin(bot, user) -> bool:
    return bool(user and user.tg_id in bot.superadmins)


async def _show_user_menu(callback: CallbackQuery, db_user, lang: str) -> None:
    session_factory = callback.bot.db_session_factory
    async with session_factory() as session:
        devices = await list_user_devices(session, db_user.id)
    if devices:
        text = t("devices", lang)
        markup = user_devices_kb(devices, lang, db_user.is_admin)
    else:
        text = t("no_devices", lang)
        markup = user_main_kb(lang, db_user.is_admin)
    try:
        await callback.message.edit_text(text, reply_markup=markup)
    except TelegramBadRequest:
        await callback.message.answer(text, reply_markup=markup)


async def _show_admin_panel(callback: CallbackQuery, lang: str) -> None:
    try:
        await callback.message.edit_text(
            t("admin_panel", lang),
            reply_markup=admin_main_kb(lang),
        )
    except TelegramBadRequest:
        await callback.message.answer(t("admin_panel", lang), reply_markup=admin_main_kb(lang))


@router.callback_query(F.data == "admin")
async def admin_panel(callback: CallbackQuery, db_user, lang: str):
    await callback.answer()
    if not _is_admin(db_user):
        await callback.message.answer(t("admin_only", lang))
        return
    await _show_admin_panel(callback, lang)


@router.callback_query(F.data == "admin:back_main")
async def admin_back_main(callback: CallbackQuery, state: FSMContext, db_user, lang: str):
    await callback.answer()
    await state.clear()
    if not _is_admin(db_user):
        await callback.message.answer(t("admin_only", lang))
        return
    await _show_user_menu(callback, db_user, lang)


@router.callback_query(F.data == "admin:back_panel")
async def admin_back_panel(callback: CallbackQuery, state: FSMContext, db_user, lang: str):
    await callback.answer()
    await state.clear()
    if not _is_admin(db_user):
        await callback.message.answer(t("admin_only", lang))
        return
    await _show_admin_panel(callback, lang)


@router.callback_query(F.data == "admin:back_devices")
async def admin_back_devices(callback: CallbackQuery, state: FSMContext, db_user, lang: str):
    await callback.answer()
    await state.clear()
    if not _is_admin(db_user):
        await callback.message.answer(t("admin_only", lang))
        return
    try:
        await callback.message.edit_text(t("manage_devices", lang), reply_markup=admin_devices_kb(lang))
    except TelegramBadRequest:
        await callback.message.answer(t("manage_devices", lang), reply_markup=admin_devices_kb(lang))


@router.callback_query(F.data == "admin:back_users")
async def admin_back_users(callback: CallbackQuery, state: FSMContext, db_user, lang: str):
    await callback.answer()
    await state.clear()
    if not _is_admin(db_user):
        await callback.message.answer(t("admin_only", lang))
        return
    try:
        await callback.message.edit_text(t("manage_users", lang), reply_markup=admin_users_kb(lang))
    except TelegramBadRequest:
        await callback.message.answer(t("manage_users", lang), reply_markup=admin_users_kb(lang))


@router.callback_query(F.data == "admin:manage_devices")
async def admin_manage_devices(callback: CallbackQuery, db_user, lang: str):
    await callback.answer()
    if not _is_admin(db_user):
        await callback.message.answer(t("admin_only", lang))
        return
    try:
        await callback.message.edit_text(t("manage_devices", lang), reply_markup=admin_devices_kb(lang))
    except TelegramBadRequest:
        await callback.message.answer(t("manage_devices", lang), reply_markup=admin_devices_kb(lang))


@router.callback_query(F.data == "admin:manage_users")
async def admin_manage_users(callback: CallbackQuery, db_user, lang: str):
    await callback.answer()
    if not _is_admin(db_user):
        await callback.message.answer(t("admin_only", lang))
        return
    try:
        await callback.message.edit_text(t("manage_users", lang), reply_markup=admin_users_kb(lang))
    except TelegramBadRequest:
        await callback.message.answer(t("manage_users", lang), reply_markup=admin_users_kb(lang))


@router.callback_query(F.data == "admin:add_device")
async def admin_add_device(callback: CallbackQuery, state: FSMContext, db_user, lang: str):
    await callback.answer()
    if not _is_superadmin(callback.bot, db_user):
        await callback.message.answer(t("admin_only", lang))
        return
    await state.set_state(AdminStates.add_mac)
    await callback.message.answer(t("enter_mac", lang))


@router.message(AdminStates.add_mac)
async def admin_add_device_mac(message: Message, state: FSMContext, db_user, lang: str):
    if not _is_superadmin(message.bot, db_user):
        await message.answer(t("admin_only", lang))
        return
    mac = message.text.strip()
    if not MAC_REGEX.match(mac):
        await message.answer(t("invalid_mac", lang))
        return
    await state.update_data(mac=mac.replace("-", ":").lower())
    await state.set_state(AdminStates.add_name)
    await message.answer(t("enter_device_name", lang))


@router.message(AdminStates.add_name)
async def admin_add_device_name(message: Message, state: FSMContext, db_user, lang: str):
    if not _is_superadmin(message.bot, db_user):
        await message.answer(t("admin_only", lang))
        return
    data = await state.get_data()
    mac = data.get("mac")
    name = message.text.strip()
    session_factory = message.bot.db_session_factory
    async with session_factory() as session:
        exists = await get_device_by_mac(session, mac)
        if exists:
            await message.answer(t("device_exists", lang))
            await state.clear()
            return
        device = await create_device(session, mac, name)
    logger.info("Device added by admin %s: %s", db_user.tg_id, device.mac_address)
    await state.clear()
    await message.answer(t("device_added", lang), reply_markup=admin_main_kb(lang))


@router.callback_query(F.data == "admin:delete_device")
async def admin_delete_device(callback: CallbackQuery, state: FSMContext, db_user, lang: str):
    await callback.answer()
    if not _is_superadmin(callback.bot, db_user):
        await callback.message.answer(t("admin_only", lang))
        return
    session_factory = callback.bot.db_session_factory
    async with session_factory() as session:
        devices = await list_devices(session)
    await state.set_state(AdminStates.select_device_for_delete)
    await callback.message.answer(
        t("select_device", lang),
        reply_markup=devices_kb(devices, "admin:delete", lang, "admin:back_devices"),
    )


@router.callback_query(F.data == "admin:wake_device")
async def admin_wake_device(callback: CallbackQuery, state: FSMContext, db_user, lang: str):
    await callback.answer()
    if not _is_admin(db_user):
        await callback.message.answer(t("admin_only", lang))
        return
    session_factory = callback.bot.db_session_factory
    async with session_factory() as session:
        devices = await list_devices(session)
    await state.set_state(AdminStates.select_device_for_wake)
    await callback.message.answer(
        t("select_device", lang),
        reply_markup=devices_kb(
            devices,
            "admin:wake",
            lang,
            "admin:back_panel",
            show_status=True,
        ),
    )


@router.callback_query(F.data.startswith("admin:wake:"))
async def admin_wake_device_confirm(callback: CallbackQuery, state: FSMContext, db_user, lang: str):
    await callback.answer()
    if not _is_admin(db_user):
        await callback.message.answer(t("admin_only", lang))
        return
    device_id = int(callback.data.split(":", 2)[2])
    session_factory = callback.bot.db_session_factory
    async with session_factory() as session:
        device = await get_device_by_id(session, device_id)
        if not device:
            await callback.message.answer(t("device_not_found", lang))
            return
    wake_device(device.mac_address)
    logger.info("WoL by admin %s for device %s", db_user.tg_id, device.mac_address)
    await state.clear()
    await callback.message.answer(t("wakeup_sent", lang), reply_markup=admin_main_kb(lang))


@router.callback_query(F.data.startswith("admin:delete:"))
async def admin_delete_device_confirm(callback: CallbackQuery, state: FSMContext, db_user, lang: str):
    await callback.answer()
    if not _is_superadmin(callback.bot, db_user):
        await callback.message.answer(t("admin_only", lang))
        return
    device_id = int(callback.data.split(":", 2)[2])
    session_factory = callback.bot.db_session_factory
    async with session_factory() as session:
        device = await get_device_by_id(session, device_id)
        if not device:
            await callback.message.answer(t("device_not_found", lang))
            return
        await delete_device(session, device)
    logger.info("Device deleted by admin %s: %s", db_user.tg_id, device_id)
    await state.clear()
    await callback.message.answer(t("device_deleted", lang), reply_markup=admin_main_kb(lang))


@router.callback_query(F.data == "admin:assign_device")
async def admin_assign_device(callback: CallbackQuery, state: FSMContext, db_user, lang: str):
    await callback.answer()
    if not _is_admin(db_user):
        await callback.message.answer(t("admin_only", lang))
        return
    session_factory = callback.bot.db_session_factory
    async with session_factory() as session:
        users = await list_users(session)
    await state.set_state(AdminStates.select_user_for_assign)
    await callback.message.answer(
        t("select_user", lang),
        reply_markup=users_kb(users, "admin:assign_user", lang, "admin:back_devices"),
    )


@router.callback_query(F.data.startswith("admin:assign_user:"))
async def admin_assign_device_user(callback: CallbackQuery, state: FSMContext, db_user, lang: str):
    await callback.answer()
    if not _is_admin(db_user):
        await callback.message.answer(t("admin_only", lang))
        return
    user_id = int(callback.data.split(":", 2)[2])
    await state.update_data(user_id=user_id)
    session_factory = callback.bot.db_session_factory
    async with session_factory() as session:
        devices = await list_devices(session)
    await state.set_state(AdminStates.select_device_for_assign)
    await callback.message.answer(
        t("select_device", lang),
        reply_markup=devices_kb(devices, "admin:assign_device", lang, "admin:back_devices"),
    )


@router.callback_query(F.data.startswith("admin:assign_device:"))
async def admin_assign_device_device(callback: CallbackQuery, state: FSMContext, db_user, lang: str):
    await callback.answer()
    if not _is_admin(db_user):
        await callback.message.answer(t("admin_only", lang))
        return
    device_id = int(callback.data.split(":", 2)[2])
    data = await state.get_data()
    user_id = data.get("user_id")
    if not user_id:
        await callback.message.answer(t("user_not_found", lang))
        return
    session_factory = callback.bot.db_session_factory
    async with session_factory() as session:
        user = await session.get(User, user_id)
        device = await get_device_by_id(session, device_id)
        if not user:
            await callback.message.answer(t("user_not_found", lang))
            return
        if not device:
            await callback.message.answer(t("device_not_found", lang))
            return
        await assign_device_to_user(session, user, device)
    logger.info("Device assigned by admin %s: device=%s user=%s", db_user.tg_id, device_id, user_id)
    await state.clear()
    await callback.message.answer(t("device_assigned", lang), reply_markup=admin_main_kb(lang))


@router.callback_query(F.data == "admin:unassign_device")
async def admin_unassign_device(callback: CallbackQuery, state: FSMContext, db_user, lang: str):
    await callback.answer()
    if not _is_admin(db_user):
        await callback.message.answer(t("admin_only", lang))
        return
    session_factory = callback.bot.db_session_factory
    async with session_factory() as session:
        users = await list_users(session)
    await state.set_state(AdminStates.select_user_for_unassign)
    await callback.message.answer(
        t("select_user", lang),
        reply_markup=users_kb(users, "admin:unassign_user", lang, "admin:back_devices"),
    )


@router.callback_query(F.data.startswith("admin:unassign_user:"))
async def admin_unassign_device_user(callback: CallbackQuery, state: FSMContext, db_user, lang: str):
    await callback.answer()
    if not _is_admin(db_user):
        await callback.message.answer(t("admin_only", lang))
        return
    user_id = int(callback.data.split(":", 2)[2])
    await state.update_data(user_id=user_id)
    session_factory = callback.bot.db_session_factory
    async with session_factory() as session:
        devices = await list_user_devices(session, user_id)
    await state.set_state(AdminStates.select_device_for_unassign)
    await callback.message.answer(
        t("select_device", lang),
        reply_markup=devices_kb(devices, "admin:unassign_device", lang, "admin:back_devices"),
    )


@router.callback_query(F.data.startswith("admin:unassign_device:"))
async def admin_unassign_device_device(callback: CallbackQuery, state: FSMContext, db_user, lang: str):
    await callback.answer()
    if not _is_admin(db_user):
        await callback.message.answer(t("admin_only", lang))
        return
    device_id = int(callback.data.split(":", 2)[2])
    data = await state.get_data()
    user_id = data.get("user_id")
    if not user_id:
        await callback.message.answer(t("user_not_found", lang))
        return
    session_factory = callback.bot.db_session_factory
    async with session_factory() as session:
        user = await session.get(User, user_id)
        device = await get_device_by_id(session, device_id)
        if not user:
            await callback.message.answer(t("user_not_found", lang))
            return
        if not device:
            await callback.message.answer(t("device_not_found", lang))
            return
        await unassign_device_from_user(session, user, device)
    logger.info("Device unassigned by admin %s: device=%s user=%s", db_user.tg_id, device_id, user_id)
    await state.clear()
    await callback.message.answer(t("device_unassigned", lang), reply_markup=admin_main_kb(lang))


@router.callback_query(F.data == "admin:rename_user")
async def admin_rename_user(callback: CallbackQuery, state: FSMContext, db_user, lang: str):
    await callback.answer()
    if not _is_admin(db_user):
        await callback.message.answer(t("admin_only", lang))
        return
    session_factory = callback.bot.db_session_factory
    async with session_factory() as session:
        users = await list_users(session)
    await state.set_state(AdminStates.select_user_for_rename)
    await callback.message.answer(
        t("select_user", lang),
        reply_markup=users_kb(users, "admin:rename_pick", lang, "admin:back_users"),
    )


@router.callback_query(F.data.startswith("admin:rename_pick:"))
async def admin_rename_pick(callback: CallbackQuery, state: FSMContext, db_user, lang: str):
    await callback.answer()
    if not _is_admin(db_user):
        await callback.message.answer(t("admin_only", lang))
        return
    user_id = int(callback.data.split(":", 2)[2])
    await state.update_data(user_id=user_id)
    await state.set_state(AdminStates.rename_user)
    await callback.message.answer(t("enter_user_name", lang))


@router.message(AdminStates.rename_user)
async def admin_rename_user_apply(message: Message, state: FSMContext, db_user, lang: str):
    if not _is_admin(db_user):
        await message.answer(t("admin_only", lang))
        return
    data = await state.get_data()
    user_id = data.get("user_id")
    new_name = message.text.strip()
    session_factory = message.bot.db_session_factory
    async with session_factory() as session:
        user = await session.get(User, user_id)
        if not user:
            await message.answer(t("user_not_found", lang))
            return
        await set_user_display_name(session, user, new_name)
    logger.info("User renamed by admin %s: user=%s", db_user.tg_id, user_id)
    await state.clear()
    await message.answer(t("user_updated", lang), reply_markup=admin_main_kb(lang))


@router.callback_query(F.data == "admin:set_admin")
async def admin_set_admin(callback: CallbackQuery, state: FSMContext, db_user, lang: str):
    await callback.answer()
    if not _is_superadmin(callback.bot, db_user):
        await callback.message.answer(t("admin_only", lang))
        return
    session_factory = callback.bot.db_session_factory
    async with session_factory() as session:
        users = await list_users(session)
    await state.set_state(AdminStates.select_user_for_set_admin)
    await callback.message.answer(
        t("select_user", lang),
        reply_markup=users_kb(users, "admin:set_admin_pick", lang, "admin:back_users"),
    )


@router.callback_query(F.data.startswith("admin:set_admin_pick:"))
async def admin_set_admin_pick(callback: CallbackQuery, state: FSMContext, db_user, lang: str):
    await callback.answer()
    if not _is_superadmin(callback.bot, db_user):
        await callback.message.answer(t("admin_only", lang))
        return
    user_id = int(callback.data.split(":", 2)[2])
    session_factory = callback.bot.db_session_factory
    async with session_factory() as session:
        user = await session.get(User, user_id)
        if not user:
            await callback.message.answer(t("user_not_found", lang))
            return
        await set_user_admin(session, user, True)
    logger.info("Admin granted by %s to user %s", db_user.tg_id, user_id)
    await state.clear()
    await callback.message.answer(t("set_admin", lang), reply_markup=admin_main_kb(lang))


@router.callback_query(F.data == "admin:unset_admin")
async def admin_unset_admin(callback: CallbackQuery, state: FSMContext, db_user, lang: str):
    await callback.answer()
    if not _is_superadmin(callback.bot, db_user):
        await callback.message.answer(t("admin_only", lang))
        return
    session_factory = callback.bot.db_session_factory
    async with session_factory() as session:
        users = await list_users(session)
    await state.set_state(AdminStates.select_user_for_unset_admin)
    await callback.message.answer(
        t("select_user", lang),
        reply_markup=users_kb(users, "admin:unset_admin_pick", lang, "admin:back_users"),
    )


@router.callback_query(F.data.startswith("admin:unset_admin_pick:"))
async def admin_unset_admin_pick(callback: CallbackQuery, state: FSMContext, db_user, lang: str):
    await callback.answer()
    if not _is_superadmin(callback.bot, db_user):
        await callback.message.answer(t("admin_only", lang))
        return
    user_id = int(callback.data.split(":", 2)[2])
    session_factory = callback.bot.db_session_factory
    async with session_factory() as session:
        user = await session.get(User, user_id)
        if not user:
            await callback.message.answer(t("user_not_found", lang))
            return
        await set_user_admin(session, user, False)
    logger.info("Admin removed by %s from user %s", db_user.tg_id, user_id)
    await state.clear()
    await callback.message.answer(t("unset_admin", lang), reply_markup=admin_main_kb(lang))
