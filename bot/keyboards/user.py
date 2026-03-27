from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from bot.services.i18n import t


def user_main_kb(lang: str | None, has_admin: bool) -> InlineKeyboardMarkup:
    buttons = [[InlineKeyboardButton(text=t("refresh", lang), callback_data="refresh")]]
    if has_admin:
        buttons.append([InlineKeyboardButton(text=t("admin_panel", lang), callback_data="admin")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def devices_kb(devices, lang: str | None, has_admin: bool) -> InlineKeyboardMarkup:
    rows = []
    for device in devices:
        status = t("status_online", lang) if device.is_online else t("status_offline", lang)
        text = f"{device.display_name} [{status}]"
        rows.append([
            InlineKeyboardButton(text=text, callback_data=f"wake:{device.id}")
        ])
    rows.append([InlineKeyboardButton(text=t("refresh", lang), callback_data="refresh")])
    if has_admin:
        rows.append([InlineKeyboardButton(text=t("admin_panel", lang), callback_data="admin")])
    return InlineKeyboardMarkup(inline_keyboard=rows)
