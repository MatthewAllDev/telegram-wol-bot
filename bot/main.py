import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from dotenv import load_dotenv

from bot.config import load_config
from bot.db.session import create_engine, create_session_factory, init_db
from bot.handlers import admin, common, user
from bot.logger import setup_logging
from bot.middlewares.register import RegisterUserMiddleware
from bot.services.network_scan import network_scan_loop


logger = logging.getLogger(__name__)


def setup_routers(dp: Dispatcher) -> None:
    dp.include_router(common.router)
    dp.include_router(user.router)
    dp.include_router(admin.router)


async def main() -> None:
    load_dotenv()
    config = load_config()
    setup_logging(config.log_path, config.log_max_bytes, config.log_backup_count)

    logger.info("Starting bot")

    engine = create_engine(config.database_path)
    await init_db(engine)
    session_factory = create_session_factory(engine)

    bot = Bot(token=config.bot_token)
    dp = Dispatcher(storage=MemoryStorage())

    dp.message.middleware(RegisterUserMiddleware(session_factory, config.superadmins))
    dp.callback_query.middleware(RegisterUserMiddleware(session_factory, config.superadmins))

    setup_routers(dp)

    bot.db_session_factory = session_factory
    bot.superadmins = set(config.superadmins)

    stop_event = asyncio.Event()
    scan_task = asyncio.create_task(
        network_scan_loop(session_factory, config.scan_interval, config.scan_cidr, stop_event)
    )

    try:
        await dp.start_polling(bot)
    finally:
        stop_event.set()
        scan_task.cancel()
        try:
            await scan_task
        except asyncio.CancelledError:
            pass
        await engine.dispose()
        logger.info("Bot stopped")


if __name__ == "__main__":
    asyncio.run(main())
