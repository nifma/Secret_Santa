from aiogram import Dispatcher

from fluent_loader import get_fluent_localization
from middlewares import L10nMiddleware, LoggingMiddleware

# init locale
locale = get_fluent_localization()

# init dispatcher
dp = Dispatcher()

# Apply middlewares
dp.message.outer_middleware(L10nMiddleware(locale))
dp.pre_checkout_query.outer_middleware(L10nMiddleware(locale))
dp.callback_query.outer_middleware(L10nMiddleware(locale))

dp.message.middleware(LoggingMiddleware())
dp.callback_query.middleware(LoggingMiddleware())
dp.pre_checkout_query.middleware(LoggingMiddleware())
