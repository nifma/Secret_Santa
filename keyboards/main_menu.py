from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

from db import get_secret_info
from fluent_loader import get_fluent_localization

locale = get_fluent_localization()

show_my_info_btn = KeyboardButton(text=locale.format_value("show-my-info-btn"))
delete_registration_btn = KeyboardButton(text=locale.format_value("delete-registration-btn"))
registered_user_kb = ReplyKeyboardMarkup(keyboard=[[show_my_info_btn], [delete_registration_btn]], resize_keyboard=True,
                                         one_time_keyboard=True)

register_btn = KeyboardButton(text=locale.format_value("register-btn"))
non_registered_user_kb = ReplyKeyboardMarkup(keyboard=[[register_btn]], resize_keyboard=True,
                                             one_time_keyboard=True)

open_chats_btn = KeyboardButton(text=locale.format_value("open-chats-msg"))
transfer_gifts_info_btn = KeyboardButton(text=locale.format_value("transfer-gifts-info-btn"))
get_qr_btn = KeyboardButton(text=locale.format_value("get-qr-btn"))
main_kb_after_draw = ReplyKeyboardMarkup(
    keyboard=[[show_my_info_btn], [open_chats_btn], [transfer_gifts_info_btn], [get_qr_btn]],
    resize_keyboard=True,
    one_time_keyboard=True)


def get_main_kb_for_any_user(tg_id: int) -> ReplyKeyboardMarkup:
    user_secret_info = get_secret_info(tg_id)
    if user_secret_info is None:
        return non_registered_user_kb
    return registered_user_kb


def get_main_kb_after_draw() -> ReplyKeyboardMarkup:
    return main_kb_after_draw
