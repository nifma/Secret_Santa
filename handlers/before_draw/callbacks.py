from aiogram import Router, F
from aiogram.types import CallbackQuery

from keyboards.main_menu import get_main_kb_for_any_user
from utils import *

router = Router()

@router.callback_query(lambda callback: callback.data == "cancel_registration")
async def cancel_callback_handler(callback: CallbackQuery, l10n: FluentLocalization):
    await callback.message.delete()
    set_user_status(callback.from_user.id, l10n.format_value("main-menu-status"))
    await callback.bot.send_message(callback.from_user.id, l10n.format_value("back-to-main-menu-msg"),
                         reply_markup=get_main_kb_for_any_user(callback.from_user.id))
    return
