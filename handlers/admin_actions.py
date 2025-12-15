import structlog
from aiogram import Router, F, Bot
from aiogram.exceptions import AiogramError
from aiogram.filters import Command, CommandStart, CommandObject
from aiogram.types import Message, InlineKeyboardMarkup, ReplyKeyboardRemove, InputFile, BufferedInputFile
from aiogram.utils.keyboard import InlineKeyboardBuilder

from fluent.runtime import FluentLocalization

from db import *
from filters.is_owner import IsOwnerFilter
from keyboards.main_menu import get_main_kb_for_any_user, get_main_kb_after_draw
from utils import *

# Declare router
router = Router()
router.message.filter(F.chat.type == "private",
                      IsOwnerFilter(is_owner=True))  # allow bot admin actions only for bot owner

# Declare handlers
logger = structlog.get_logger()


# Handlers:
@router.message(Command("ping"))
async def cmd_ping_bot(message: Message, l10n: FluentLocalization):
    await message.reply(l10n.format_value("ping-msg"))


@router.message(Command("mailing"))
async def mailing_handler(message: Message, l10n: FluentLocalization):
    try:
        first_line = message.text.split("\n")[0]
        sql_request = message.text.replace(first_line, "")
        users_for_mailing = fetch_query(conn_pool, sql_request)

        mailing_argument = first_line.replace("/mailing ", "")

        msg_for_mailing = message.reply_to_message
        if msg_for_mailing is None:
            await message.reply(l10n.format_value("mailing-error-msg") + "\nСообщение для пересылки отсутствует.")
            return

        success_users_num = len(users_for_mailing)
        for user in users_for_mailing:
            try:
                if mailing_argument == "main-menu":
                    if not was_draw_held():
                        await message.reply_to_message.copy_to(user[0], reply_markup=get_main_kb_for_any_user(user[0]))
                    else:
                        await message.reply_to_message.copy_to(user[0], reply_markup=get_main_kb_after_draw())
                    set_user_status(user[0], l10n.format_value("main-menu-status"))
                elif mailing_argument == "remove":
                    await message.reply_to_message.copy_to(user[0], reply_markup=ReplyKeyboardRemove())
                    set_user_status(user[0], l10n.format_value("without-kb-status"))
                else:
                    await message.reply_to_message.copy_to(user[0])
            except Exception as e:
                success_users_num -= 1
                err_msg_text = (l10n.format_value("mailing-exact-user-error-msg").replace("{id}", str(user[0])) +
                                "\n" + str(e))
                await message.reply(err_msg_text)

        await message.reply(l10n.format_value("mailing-end-msg")
                            .replace("{all_users}", str(len(users_for_mailing)))
                            .replace("{success_users}", str(success_users_num)))
    except Exception as e:
        await message.reply(l10n.format_value("mailing-error-msg") + "\n" + str(e))


@router.message(Command("mailing_draw"))
async def mailing_draw_handler(message: Message, l10n: FluentLocalization):
    try:
        users_for_mailing = fetch_query(conn_pool, "SELECT * FROM secret")

        success_users_num = len(users_for_mailing)
        for user in users_for_mailing:
            try:
                ward_info = get_secret_info(user[4])
                msg_for_mailing = (l10n.format_value("mailing-draw-msg")
                                   .replace("{ward_name}", str(ward_info[1]) + " (" + str(ward_info[2]) + ")")
                                   .replace("{ward_wishes}", str(ward_info[3])))
                msg_for_mailing2 = l10n.format_value("mailing-draw-msg2")
                await message.bot.send_message(user[0], msg_for_mailing, reply_markup=get_main_kb_after_draw(),
                                               disable_notification=True)
                await message.bot.send_message(user[0], msg_for_mailing2, reply_markup=get_main_kb_after_draw(),
                                               disable_notification=True)
                set_user_status(user[0], l10n.format_value("main-menu-status"))
            except Exception as e:
                success_users_num -= 1
                err_msg_text = (l10n.format_value("mailing-exact-user-error-msg").replace("{id}", str(user[0])) +
                                "\n" + str(e))
                await message.reply(err_msg_text)

        await message.reply(l10n.format_value("mailing-end-msg")
                            .replace("{all_users}", str(len(users_for_mailing)))
                            .replace("{success_users}", str(success_users_num)))
    except Exception as e:
        await message.reply(l10n.format_value("mailing-error-msg") + "\n" + str(e))


@router.message(Command("mailing_end"))
async def mailing_draw_handler(message: Message, l10n: FluentLocalization):
    try:
        users_for_mailing = fetch_query(conn_pool, "SELECT * FROM secret")

        success_users_num = len(users_for_mailing)
        for user in users_for_mailing:
            try:
                santa_tg_id = fetch_query(conn_pool, "SELECT tg_id FROM secret WHERE ward_tg_id = %s", [user[0]])[0][0]
                santa_info = get_secret_info(santa_tg_id)

                msg_for_mailing = message.reply_to_message.html_text
                msg_for_mailing = (msg_for_mailing
                                   .replace("{santa_name}", str(santa_info[1]) + " (" + str(santa_info[2]) + ")"))
                await message.bot.send_message(user[0], msg_for_mailing, reply_markup=ReplyKeyboardRemove(),
                                               disable_notification=True)
                set_user_status(user[0], l10n.format_value("without-kb-status"))
            except Exception as e:
                success_users_num -= 1
                err_msg_text = (l10n.format_value("mailing-exact-user-error-msg").replace("{id}", str(user[0])) +
                                "\n" + str(e))
                await message.reply(err_msg_text)

        await message.reply(l10n.format_value("mailing-end-msg")
                            .replace("{all_users}", str(len(users_for_mailing)))
                            .replace("{success_users}", str(success_users_num)))
    except Exception as e:
        await message.reply(l10n.format_value("mailing-error-msg") + "\n" + str(e))


@router.message(Command("qr"))
async def transfer_gifts_info_handler(message: Message, l10n: FluentLocalization):
    try:
        id_for_qr = int(message.text.replace("/qr", ""))
    except ValueError:
        await message.reply(l10n.format_value("wrong-id-msg"))
    else:
        data = generate_jwt_token_for_qr(id_for_qr)
        qr_binary = generate_qr(data)
        await message.reply_photo(
            photo=BufferedInputFile(qr_binary, filename="qrcode.png"),
            reply_markup=get_main_kb_after_draw()
        )
