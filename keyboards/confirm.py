from aiogram.types import InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from fluent_loader import get_fluent_localization

locale = get_fluent_localization()

yes_btn = KeyboardButton(text=locale.format_value("yes-btn"))
no_btn = KeyboardButton(text=locale.format_value("no-btn"))
confirm_kb = ReplyKeyboardMarkup(keyboard=[[yes_btn], [no_btn]], resize_keyboard=True,
                                 one_time_keyboard=True)

def get_confirm_kb() -> ReplyKeyboardMarkup:
    return confirm_kb
