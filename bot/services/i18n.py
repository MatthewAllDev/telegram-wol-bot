from typing import Dict


MESSAGES: Dict[str, Dict[str, str]] = {
    "en": {
        "welcome": "Welcome!",
        "no_devices": "You have no access / devices yet.",
        "refresh": "Refresh",
        "devices": "Your devices:",
        "admin_panel": "Admin panel",
        "admin_only": "This action is only for administrators.",
        "device_added": "Device added.",
        "device_deleted": "Device deleted.",
        "device_assigned": "Device assigned.",
        "device_unassigned": "Device unassigned.",
        "invalid_mac": "Invalid MAC address format.",
        "enter_mac": "Enter MAC address (AA:BB:CC:DD:EE:FF).",
        "enter_device_name": "Enter device display name.",
        "enter_user_id": "Enter user TG ID.",
        "enter_user_name": "Enter new display name.",
        "user_not_found": "User not found.",
        "device_not_found": "Device not found.",
        "device_exists": "Device with this MAC already exists.",
        "user_updated": "User updated.",
        "wakeup_sent": "Wake-on-LAN sent.",
        "select_device": "Select device:",
        "select_user": "Select user:",
        "set_admin": "Admin granted.",
        "unset_admin": "Admin removed.",
        "status_online": "ONLINE",
        "status_offline": "OFFLINE",
        "scan_running": "Network scan is running.",
        "back": "Back",
        "cancel": "Cancel",
        "add_device": "Add device",
        "delete_device": "Delete device",
        "assign_device": "Assign device",
        "unassign_device": "Unassign device",
        "manage_devices": "Manage devices",
        "manage_users": "Manage users",
        "set_admin_btn": "Grant admin",
        "unset_admin_btn": "Remove admin",
        "rename_user": "Rename user",
        "admin_users": "Users",
        "admin_devices": "Devices",
        "admin_wake_device": "Wake any device",
    },
    "ru": {
        "welcome": "Привет!",
        "no_devices": "У вас нет доступа / устройств пока нет.",
        "refresh": "Обновить",
        "devices": "Ваши устройства:",
        "admin_panel": "Панель администратора",
        "admin_only": "Это действие доступно только администраторам.",
        "device_added": "Устройство добавлено.",
        "device_deleted": "Устройство удалено.",
        "device_assigned": "Устройство назначено.",
        "device_unassigned": "Устройство снято с пользователя.",
        "invalid_mac": "Неверный формат MAC-адреса.",
        "enter_mac": "Введите MAC-адрес (AA:BB:CC:DD:EE:FF).",
        "enter_device_name": "Введите имя устройства.",
        "enter_user_id": "Введите TG ID пользователя.",
        "enter_user_name": "Введите новое отображаемое имя.",
        "user_not_found": "Пользователь не найден.",
        "device_not_found": "Устройство не найдено.",
        "device_exists": "Устройство с таким MAC уже существует.",
        "user_updated": "Пользователь обновлён.",
        "wakeup_sent": "Wake-on-LAN отправлен.",
        "select_device": "Выберите устройство:",
        "select_user": "Выберите пользователя:",
        "set_admin": "Администратор назначен.",
        "unset_admin": "Права администратора сняты.",
        "status_online": "ONLINE",
        "status_offline": "OFFLINE",
        "scan_running": "Скан сети запущен.",
        "back": "Назад",
        "cancel": "Отмена",
        "add_device": "Добавить устройство",
        "delete_device": "Удалить устройство",
        "assign_device": "Назначить устройство",
        "unassign_device": "Снять устройство",
        "manage_devices": "Управление устройствами",
        "manage_users": "Управление пользователями",
        "set_admin_btn": "Сделать админом",
        "unset_admin_btn": "Снять админа",
        "rename_user": "Переименовать пользователя",
        "admin_users": "Пользователи",
        "admin_devices": "Устройства",
        "admin_wake_device": "Разбудить устройство",
    },
}


def get_lang(lang_code: str | None) -> str:
    if not lang_code:
        return "en"
    if lang_code.startswith("ru"):
        return "ru"
    return "en"


def t(key: str, lang_code: str | None) -> str:
    lang = get_lang(lang_code)
    return MESSAGES.get(lang, MESSAGES["en"]).get(key, key)
