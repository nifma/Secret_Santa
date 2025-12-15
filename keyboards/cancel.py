from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from fluent_loader import get_fluent_localization

locale = get_fluent_localization()

cancel_btn = KeyboardButton(text=locale.format_value("cancel-btn"))
cancel_kb = ReplyKeyboardMarkup(keyboard=[[cancel_btn]], resize_keyboard=True,
                                 one_time_keyboard=True)

def get_cancel_kb() -> ReplyKeyboardMarkup:
    return cancel_kb
