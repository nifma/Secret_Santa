import asyncio

import aiogram.types.user
import aiohttp
import structlog
from aiogram import Bot
from aiogram.types import Message
from fluent.runtime import FluentLocalization
from jose import jwt
from structlog.typing import FilteringBoundLogger

from config_reader import BotConfig, get_config
from db import conn_pool, execute_query, fetch_query, get_secret_info
from keyboards.confirm import get_confirm_kb, locale
from keyboards.main_menu import get_main_kb_after_draw

import qrcode
import io

_logger = structlog.get_logger(__name__)


def _sign_jwt(payload: dict[str, int | str]) -> str:
    config = get_config(model=BotConfig, root_key="bot")
    return jwt.encode(payload, config.JWT_TOKEN.get_secret_value(), algorithm="HS256")


def generate_jwt_token(tg_id: int) -> str:
    payload = {
        "telegram_id": tg_id,
    }
    return _sign_jwt(payload)


def generate_jwt_token_for_qr(tg_id: int) -> str:
    payload = {
        "tg_id": tg_id,
        "type": "person"
    }
    return _sign_jwt(payload)


def remove_prefix(text, prefix):
    if text.lower().startswith(prefix.lower()):
        return text[len(prefix):]
    return text  # or whatever


def add_new_user(user: aiogram.types.user.User):
    execute_query(conn_pool, "INSERT INTO users (tg_id, tg_username, tg_full_name, status, last_actions) "
                             "VALUES (%s, %s, %s, 'Главное меню', DEFAULT)"
                             "ON DUPLICATE KEY UPDATE "
                             "tg_username = VALUES(tg_username),"
                             "tg_full_name = VALUES(tg_full_name),"
                             "last_actions = CURRENT_TIMESTAMP",
                  [user.id, user.username, user.full_name])


def get_user_status(tg_id: int) -> str:
    return fetch_query(conn_pool, "SELECT status FROM users WHERE tg_id = %s", [tg_id])[0][0]


def set_user_status(tg_id: int, status: str):
    execute_query(conn_pool, "UPDATE users SET status = %s, last_actions = CURRENT_TIMESTAMP WHERE tg_id = %s",
                  [status, tg_id])


def insert_logs(user: aiogram.types.user.User, event_type: str, message: str):
    execute_query(conn_pool,
                  "INSERT INTO logs (tg_id, tg_username, tg_full_name, event_type, data) VALUES (%s, %s, %s, %s, %s)",
                  [user.id, user.username, user.full_name, event_type, message])
    execute_query(conn_pool,
                  "UPDATE users SET tg_username = %s, tg_full_name = %s, last_actions = CURRENT_TIMESTAMP WHERE tg_id = %s",
                  [user.username, user.full_name, user.id])


def is_user_registered(tg_id: int) -> bool:
    secret_info = get_secret_info(tg_id)
    if secret_info is None:
        return False
    return True


async def get_eljur_info(tg_id: int) -> dict | None:
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=5)) as session:
            async with session.get(f"SOME_API_URL") as response:
                response.raise_for_status()
                info = await response.json(content_type=None)
        if not isinstance(info, dict):
            raise ValueError("Expected an object from Eljur")
        result = info.get("result")
        if info.get("found") or result:
            if not isinstance(result, dict) or not isinstance(result.get("fullname"), str):
                raise ValueError("Eljur returned an invalid profile")
            grade = result.get("grade")
            if grade is not None and not isinstance(grade, str):
                raise ValueError("Eljur returned an invalid grade")
        return info
    except (aiohttp.ClientError, TimeoutError, ValueError) as error:
        await _logger.awarning("Eljur request failed", error_type=type(error).__name__)
        return None


def get_my_info_msg(tg_id: int, l10n: FluentLocalization,
                    is_confirmation: bool = False, draw_was_held=False,
                    *, eljur_info: dict | None = None):
    user_secret_info = get_secret_info(tg_id)

    if draw_was_held and user_secret_info:
        ward_secret_info = get_secret_info(user_secret_info[4])

    result = eljur_info.get("result") if eljur_info else None

    # fallback на secret_info
    if result:
        fullname = result.get("fullname", "")
        grade = result.get("grade", "")
        wishes = user_secret_info[3] if user_secret_info else ""
    else:
        fullname = user_secret_info[1] if user_secret_info else ""
        grade = user_secret_info[2] if user_secret_info else ""
        wishes = user_secret_info[3] if user_secret_info else ""

    msg_text = l10n.format_value("register-info-msg").replace("{full_name}", fullname)

    if not grade:
        msg_text = msg_text.replace("<b>Класс:</b> {grade}\n", "")
    else:
        msg_text = msg_text.replace("{grade}", grade)

    if not wishes:
        msg_text = msg_text.replace("<b>Пожелания:</b> {wishes}", "")
    else:
        msg_text = msg_text.replace("{wishes}", wishes) + "\n"

    if is_confirmation:
        msg_text += "\n" + l10n.format_value("register-confirm-msg")

    if draw_was_held and user_secret_info:
        msg_text += (
            f"\n<b>Данные Подопечного</b>\n"
            f"<b>ФИО:</b> {ward_secret_info[1]}\n"
            f"<b>Класс:</b> {ward_secret_info[2]}\n"
            f"<b>Пожелания:</b> {ward_secret_info[3]}"
        )

    return msg_text


async def registration_auth_confirm(
    message: Message, l10n: FluentLocalization, eljur_info: dict | None = None
):
    if eljur_info is None:
        eljur_info = await get_eljur_info(message.from_user.id)
    if eljur_info is None:
        await message.answer(l10n.format_value("eljur-unavailable-msg"))
        return
    if not eljur_info.get("result"):
        await message.answer(l10n.format_value("register-auth-wrong-data-msg"))
        return

    msg_text = get_my_info_msg(message.from_user.id, l10n, True, eljur_info=eljur_info)
    set_user_status(message.from_user.id, l10n.format_value("register-auth-confirm-status"))
    await message.answer(msg_text, reply_markup=get_confirm_kb())


def insert_registration(tg_id: int, wishes: str, result: dict):
    execute_query(
        conn_pool,
        "INSERT INTO secret(tg_id, name, grade, wishes) VALUES (%s, %s, %s, %s)",
        [tg_id, result["fullname"], result.get("grade"), wishes]
    )


def delete_registration(tg_id: int):
    execute_query(conn_pool, "DELETE FROM secret WHERE tg_id = %s", [tg_id])


async def check_messages_notifications(bot: Bot, logger: FilteringBoundLogger):
    try:
        messages = fetch_query(conn_pool, "SELECT * FROM messages WHERE notification_was_sent = FALSE")
        for message in messages:
            try:
                await bot.send_message(message[2], locale.format_value("message-from-" + message[3] + "-msg"),
                                       reply_markup=get_main_kb_after_draw())
                execute_query(conn_pool, "UPDATE messages SET notification_was_sent = TRUE WHERE id = %s", [message[0]])
                await logger.ainfo(f"Message's notification was sent. Message ID: {message[0]}")
            except Exception as e:
                await logger.aerror("Error in sending message's notification", error=str(e))

    except Exception as e:
        await logger.aerror("Error in checking message's notifications", error=str(e))


async def check_gifts_for_user_were_delivered_notifications(bot: Bot, logger: FilteringBoundLogger):
    try:
        messages = fetch_query(conn_pool, f"SELECT * FROM secret "
                                          f"WHERE gift_status = '{locale.format_value('gift-in-storage-status')}' "
                                          f"AND notification_status = '{locale.format_value('no-notification-status')}'")
        for message in messages:
            try:
                await bot.send_message(message[4], locale.format_value("gift-for-you-was-delivered-msg"),
                                       reply_markup=get_main_kb_after_draw())
                execute_query(conn_pool, f"UPDATE secret "
                                         f"SET notification_status = '{locale.format_value('notification-about-gift-was-delivered-status')}' "
                                         f"WHERE tg_id = %s", [message[0]])
                await logger.ainfo(f"New gift's notification was sent. Message ID: {message[0]}")
            except Exception as e:
                await logger.aerror("Error in sending new gift's notification", error=str(e))

    except Exception as e:
        await logger.aerror("Error in checking new gift's notifications", error=str(e))


async def check_gifts_for_ward_were_delivered_notifications(bot: Bot, logger: FilteringBoundLogger):
    try:
        messages = fetch_query(conn_pool, f"SELECT * FROM secret "
                                          f"WHERE gift_status = '{locale.format_value('gift-was-delivered-status')}' "
                                          f"AND notification_status = '{locale.format_value('notification-about-gift-was-delivered-status')}'")
        for message in messages:
            try:
                await bot.send_message(message[0], locale.format_value("gift-for-ward-was-delivered-msg"),
                                       reply_markup=get_main_kb_after_draw())
                await bot.send_message(message[4], locale.format_value("gift-for-ward-was-taken-msg"),
                                       reply_markup=get_main_kb_after_draw())
                execute_query(conn_pool,
                              f"UPDATE secret SET notification_status = '{locale.format_value('notification-about-gift-was-taken-status')}' WHERE tg_id = %s",
                              [message[0]])
                await logger.ainfo(f"Gift was delivered notification was sent. Message ID: {message[0]}")
            except Exception as e:
                await logger.aerror("Error in sending gift was delivered notification", error=str(e))
    except Exception as e:
        await logger.aerror("Error in checking gift was delivered notifications", error=str(e))


async def notification_worker(bot: Bot, logger: FilteringBoundLogger):
    while True:
        await check_messages_notifications(bot, logger)
        await check_gifts_for_user_were_delivered_notifications(bot, logger)
        await check_gifts_for_ward_were_delivered_notifications(bot, logger)
        await asyncio.sleep(60)


def was_draw_held() -> bool:
    bot_config: BotConfig = get_config(model=BotConfig, root_key="bot")
    return bot_config.draw_was_held


def generate_qr(data: str) -> bytes:
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=3,
    )
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    buffer.seek(0)
    return buffer.getvalue()
