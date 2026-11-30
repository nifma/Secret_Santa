import structlog
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import ReplyKeyboardRemove, BufferedInputFile

from fluent_loader import get_fluent_localization
from keyboards.chats import get_chats_kb
from keyboards.main_menu import get_main_kb_for_any_user, get_main_kb_after_draw
from utils import *

locale = get_fluent_localization()

# Declare router
router = Router()
router.message.filter(F.chat.type == "private")

# Declare logger
logger = structlog.get_logger()


# Declare handlers
@router.message(lambda message: not is_user_registered(message.from_user.id))
async def not_registered_handler(message: Message, l10n: FluentLocalization):
    add_new_user(message.from_user)
    await message.answer(l10n.format_value("no-registration-msg"))


@router.message(Command('start'))
async def cmd_start_handler(message: Message, l10n: FluentLocalization):
    set_user_status(message.from_user.id, locale.format_value("main-menu-status"))
    await message.answer(l10n.format_value("welcome-after-draw-msg"),
                         reply_markup=get_main_kb_after_draw())


@router.message(lambda message: is_user_registered(message.from_user.id) and
                                message.text == locale.format_value("show-my-info-btn"))
async def show_my_info_handler(message: Message, l10n: FluentLocalization):
    eljur_info = await get_eljur_info(message.from_user.id)
    await message.answer(
        get_my_info_msg(message.from_user.id, l10n, draw_was_held=True, eljur_info=eljur_info),
        reply_markup=get_main_kb_after_draw(),
    )


@router.message(lambda message: is_user_registered(message.from_user.id) and
                                message.text == locale.format_value("open-chats-msg"))
async def chats_handler(message: Message, l10n: FluentLocalization):
    await message.answer(l10n.format_value("chats-msg"),
                         reply_markup=get_chats_kb(message.from_user.id, l10n))
    await message.answer(l10n.format_value("main-menu-msg"), reply_markup=get_main_kb_after_draw())


@router.message(lambda message: is_user_registered(message.from_user.id) and
                                message.text == locale.format_value("transfer-gifts-info-btn"))
async def transfer_gifts_info_handler(message: Message, l10n: FluentLocalization):
    await message.answer(l10n.format_value("transfer-gifts-info-msg"),
                         reply_markup=get_main_kb_after_draw())


@router.message(lambda message: is_user_registered(message.from_user.id) and
                                message.text == locale.format_value("get-qr-btn"))
async def transfer_gifts_info_handler(message: Message, l10n: FluentLocalization):
    data = generate_jwt_token_for_qr(message.from_user.id)
    qr_binary = generate_qr(data)
    await message.answer_photo(
        photo=BufferedInputFile(qr_binary, filename="qrcode.png"),
        caption=l10n.format_value("get-qr-msg"),
        reply_markup=get_main_kb_after_draw()
    )

@router.message()
async def not_handled_handler(message: Message, l10n: FluentLocalization):
    await message.answer(l10n.format_value("dont-understood"))
