from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from bot.services.i18n import t


def admin_main_kb(lang: str | None) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text=t("admin_wake_device", lang), callback_data="admin:wake_device")],
        [InlineKeyboardButton(text=t("manage_devices", lang), callback_data="admin:manage_devices")],
        [InlineKeyboardButton(text=t("manage_users", lang), callback_data="admin:manage_users")],
        [InlineKeyboardButton(text=t("back", lang), callback_data="admin:back_main")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def admin_devices_kb(lang: str | None) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text=t("add_device", lang), callback_data="admin:add_device")],
        [InlineKeyboardButton(text=t("delete_device", lang), callback_data="admin:delete_device")],
        [InlineKeyboardButton(text=t("assign_device", lang), callback_data="admin:assign_device")],
        [InlineKeyboardButton(text=t("unassign_device", lang), callback_data="admin:unassign_device")],
        [InlineKeyboardButton(text=t("back", lang), callback_data="admin:back_panel")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def admin_users_kb(lang: str | None) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text=t("rename_user", lang), callback_data="admin:rename_user")],
        [InlineKeyboardButton(text=t("set_admin_btn", lang), callback_data="admin:set_admin")],
        [InlineKeyboardButton(text=t("unset_admin_btn", lang), callback_data="admin:unset_admin")],
        [InlineKeyboardButton(text=t("back", lang), callback_data="admin:back_panel")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def users_kb(users, prefix: str, lang: str | None, back_callback: str) -> InlineKeyboardMarkup:
    rows = []
    for user in users:
        label = user.display_name or user.tg_username or str(user.tg_id)
        rows.append([
            InlineKeyboardButton(
                text=f"{label} ({user.tg_id})",
                callback_data=f"{prefix}:{user.id}",
            )
        ])
    rows.append([InlineKeyboardButton(text=t("back", lang), callback_data=back_callback)])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def devices_kb(
    devices,
    prefix: str,
    lang: str | None,
    back_callback: str,
    show_status: bool = False,
) -> InlineKeyboardMarkup:
    rows = []
    for device in devices:
        text = f"{device.display_name} ({device.mac_address})"
        if show_status:
            status = t("status_online", lang) if device.is_online else t("status_offline", lang)
            text = f"{text} [{status}]"
        rows.append([
            InlineKeyboardButton(
                text=text,
                callback_data=f"{prefix}:{device.id}",
            )
        ])
    rows.append([InlineKeyboardButton(text=t("back", lang), callback_data=back_callback)])
    return InlineKeyboardMarkup(inline_keyboard=rows)
