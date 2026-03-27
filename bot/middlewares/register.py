import logging
from typing import Callable, Dict, Any, Awaitable

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject

from bot.db.crud import create_user, get_user_by_tg_id
from bot.services.i18n import get_lang


logger = logging.getLogger(__name__)


class RegisterUserMiddleware(BaseMiddleware):
    def __init__(self, session_factory, superadmins: list[int]):
        self.session_factory = session_factory
        self.superadmins = set(superadmins)

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        tg_user = data.get("event_from_user")
        if tg_user:
            async with self.session_factory() as session:
                user = await get_user_by_tg_id(session, tg_user.id)
                if not user:
                    user = await create_user(
                        session=session,
                        tg_id=tg_user.id,
                        tg_username=tg_user.username,
                        display_name=tg_user.full_name,
                        is_admin=tg_user.id in self.superadmins,
                    )
                    logger.info("User registered: %s", tg_user.id)
                else:
                    updated = False
                    if tg_user.username != user.tg_username:
                        user.tg_username = tg_user.username
                        updated = True
                    if not user.display_name:
                        user.display_name = tg_user.full_name
                        updated = True
                    if tg_user.id in self.superadmins and not user.is_admin:
                        user.is_admin = True
                        updated = True
                    if updated:
                        await session.commit()
            data["db_user"] = user
            data["lang"] = get_lang(tg_user.language_code)
        return await handler(event, data)
