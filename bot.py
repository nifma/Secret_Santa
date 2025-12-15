import asyncio

import structlog
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from config_reader import get_config, BotConfig, LogConfig
from logs import get_structlog_config
from structlog.typing import FilteringBoundLogger

from dispatcher import dp
import handlers

from db import *
from utils import notification_worker


async def main():
    # init logging
    log_config: LogConfig = get_config(model=LogConfig, root_key="logs")
    structlog.configure(**get_structlog_config(log_config))

    # get bot config
    bot_config: BotConfig = get_config(model=BotConfig, root_key="bot")

    # init bot object
    bot = Bot(
        token=bot_config.token.get_secret_value(),  # get token as secret, so it will be hidden in logs
        default=DefaultBotProperties(
            parse_mode=ParseMode.HTML  # ParseMode (HTML or MARKDOWN_V2 is preferable)
        )
    )

    # start the logger
    logger: FilteringBoundLogger = structlog.get_logger()

    asyncio.create_task(notification_worker(bot, logger))

    await logger.ainfo("Starting the bot...")

    # start polling
    try:
        await bot.delete_webhook(drop_pending_updates=False)
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
