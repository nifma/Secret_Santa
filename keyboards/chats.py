from aiogram.types import InlineKeyboardButton, WebAppInfo, InlineKeyboardMarkup
from utils import *


def get_chats_kb(tg_id: int, l10n: FluentLocalization) -> InlineKeyboardMarkup:
    token = generate_jwt_token(tg_id)

    chat_with_ward_btn = InlineKeyboardButton(
        text=l10n.format_value("chat-with-ward-btn"),
        web_app=WebAppInfo(url=f"https://chats.secret.brain-battle.ru/?chat_with=ward&id={token}"))

    chat_with_santa_btn = InlineKeyboardButton(
        text=l10n.format_value("chat-with-santa-btn"),
        web_app=WebAppInfo(url=f"https://chats.secret.brain-battle.ru/?chat_with=santa&id={token}"))

    chats_kb = InlineKeyboardMarkup(inline_keyboard=[[chat_with_ward_btn], [chat_with_santa_btn]])
    return chats_kb
