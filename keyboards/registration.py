from aiogram.types import InlineKeyboardButton, WebAppInfo, InlineKeyboardMarkup
from utils import *


def get_web_auth_kb(tg_id: int, l10n: FluentLocalization) -> InlineKeyboardMarkup:
    token = generate_jwt_token(tg_id)
    web_auth_btn = InlineKeyboardButton(
        text=l10n.format_value("web-auth-btn"),
        web_app=WebAppInfo(url=f"https://sunoco1234.fvds.ru/authentication?token={token}&redirect_to=nifma2bot"))
    cancel_btn = InlineKeyboardButton(
        text=l10n.format_value("cancel-btn"),
        callback_data="cancel_registration"
    )
    web_auth_kb = InlineKeyboardMarkup(inline_keyboard=[[web_auth_btn], [cancel_btn]])
    return web_auth_kb
