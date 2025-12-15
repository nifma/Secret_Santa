from dispatcher import dp

from . import admin_actions
from handlers.before_draw import personal_actions
from handlers.before_draw import callbacks
from handlers.after_draw import personal_actions

from config_reader import *

# Include required routers
dp.include_router(admin_actions.router)

bot_config: BotConfig = get_config(model=BotConfig, root_key="bot")
if not bot_config.draw_was_held:
    dp.include_router(before_draw.personal_actions.router)
    dp.include_router(before_draw.callbacks.router)
else:
    dp.include_router(after_draw.personal_actions.router)