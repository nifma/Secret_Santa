import structlog
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import ReplyKeyboardRemove

from fluent_loader import get_fluent_localization
from keyboards.cancel import get_cancel_kb
from keyboards.main_menu import get_main_kb_for_any_user
from keyboards.registration import get_web_auth_kb
from utils import *

locale = get_fluent_localization()

# Declare router
router = Router()
router.message.filter(F.chat.type == "private")

# Declare logger
logger = structlog.get_logger()


# Declare handlers
@router.message(Command('start'))
async def cmd_start_handler(message: Message, l10n: FluentLocalization):
    add_new_user(message.from_user)

    user_status = get_user_status(message.from_user.id)
    if message.text == '/start OK':
        if user_status == l10n.format_value("register-auth-status"):
            await registration_auth_confirm(message, l10n)
        else:
            await message.delete()
        return

    if user_status not in [l10n.format_value("main-menu-status"), l10n.format_value("unknown-status")]:
        await message.delete()
        return

    set_user_status(message.from_user.id, locale.format_value("main-menu-status"))
    await message.answer(l10n.format_value("welcome-msg"), reply_markup=get_main_kb_for_any_user(message.from_user.id))


@router.message(lambda message: is_user_registered(message.from_user.id) and
                                message.text == locale.format_value("show-my-info-btn"))
async def show_my_info_handler(message: Message, l10n: FluentLocalization):
    eljur_info = await get_eljur_info(message.from_user.id)
    await message.answer(get_my_info_msg(message.from_user.id, l10n, eljur_info=eljur_info),
                         reply_markup=get_main_kb_for_any_user(message.from_user.id))


@router.message(lambda message: is_user_registered(message.from_user.id) and
                                message.text == locale.format_value("delete-registration-btn"))
async def delete_registration_handler(message: Message, l10n: FluentLocalization):
    set_user_status(message.from_user.id, l10n.format_value("delete-registration-confirm-status"))
    await message.answer(l10n.format_value("delete-registration-confirm-msg"),
                         reply_markup=get_confirm_kb())


@router.message(lambda message: get_user_status(message.from_user.id) == locale.format_value(
    "delete-registration-confirm-status") and
                                message.text == locale.format_value("yes-btn"))
async def confirm_delete_registration_handler(message: Message, l10n: FluentLocalization):
    delete_registration(message.from_user.id)
    set_user_status(message.from_user.id, l10n.format_value("main-menu-status"))
    await message.answer(l10n.format_value("delete-registration-msg"),
                         reply_markup=get_main_kb_for_any_user(message.from_user.id))


@router.message(lambda message: get_user_status(message.from_user.id) == locale.format_value("delete-registration-confirm-status") and
                    message.text == locale.format_value("no-btn"))
async def reject_delete_registration_handler(message: Message, l10n: FluentLocalization):
    set_user_status(message.from_user.id, l10n.format_value("main-menu-status"))
    await message.answer(l10n.format_value("back-to-main-menu-msg"),
                         reply_markup=get_main_kb_for_any_user(message.from_user.id))


@router.message(lambda message: not is_user_registered(message.from_user.id) and
                                message.text == locale.format_value("register-btn"))
async def start_registration_handler(message: Message, l10n: FluentLocalization):
    await message.answer(l10n.format_value("register-start-msg"), reply_markup=ReplyKeyboardRemove())
    eljur_info = await get_eljur_info(message.from_user.id)
    if eljur_info is None:
        await message.answer(
            l10n.format_value("eljur-unavailable-msg"),
            reply_markup=get_main_kb_for_any_user(message.from_user.id),
        )
        return

    if not eljur_info.get("found"):
        set_user_status(message.from_user.id, locale.format_value("register-auth-status"))
        auth_kb = get_web_auth_kb(message.from_user.id, l10n)
        await message.answer(l10n.format_value("register-msg"), reply_markup=auth_kb)
    else:
        await registration_auth_confirm(message, l10n, eljur_info)


@router.message(
    lambda message: get_user_status(message.from_user.id) == locale.format_value("register-auth-confirm-status") and
                    message.text == locale.format_value("yes-btn"))
async def registration_confirm_eljur_info_handler(message: Message, l10n: FluentLocalization):
    eljur_info = await get_eljur_info(message.from_user.id)
    if eljur_info is None:
        await message.answer(l10n.format_value("eljur-unavailable-msg"))
        return
    result = eljur_info.get("result")
    if not result:
        await message.answer(l10n.format_value("register-auth-wrong-data-msg"))
        return

    if get_user_status(message.from_user.id) != locale.format_value("register-auth-confirm-status"):
        return

    try:
        grade = result.get("grade")
        if grade and int(grade[:-1]) < 8:
            set_user_status(message.from_user.id, locale.format_value("main-menu-status"))
            await message.answer(
                l10n.format_value("register-wrong-grade"),
                reply_markup=get_main_kb_for_any_user(message.from_user.id)
            )
            return
    except ValueError:
        pass

    set_user_status(message.from_user.id, l10n.format_value("register-input-wishes-status"))
    await message.answer(
        l10n.format_value("register-input-wishes-msg"),
        reply_markup=ReplyKeyboardRemove()
    )


@router.message(
    lambda message: get_user_status(message.from_user.id) == locale.format_value("register-confirm-status") and
                    message.text == locale.format_value("no-btn"))
async def registration_confirmation_reject_handler(message: Message, l10n: FluentLocalization):
    delete_registration(message.from_user.id)
    set_user_status(message.from_user.id, l10n.format_value("main-menu-status"))
    await message.answer(l10n.format_value("back-to-main-menu-msg"),
                         reply_markup=get_main_kb_for_any_user(message.from_user.id))


@router.message(
    lambda message: get_user_status(message.from_user.id) == locale.format_value("register-auth-confirm-status") and
                    message.text == locale.format_value("no-btn"))
async def registration_auth_confirmation_reject_handler(message: Message, l10n: FluentLocalization):
    set_user_status(message.from_user.id, l10n.format_value("main-menu-status"))
    await message.answer(l10n.format_value("register-auth-wrong-data-msg"),
                         reply_markup=get_main_kb_for_any_user(message.from_user.id))


@router.message(
    lambda message: get_user_status(message.from_user.id) == locale.format_value("register-input-wishes-status"))
async def registration_input_wishes_handler(message: Message, l10n: FluentLocalization):
    eljur_info = await get_eljur_info(message.from_user.id)
    if eljur_info is None:
        await message.answer(l10n.format_value("eljur-unavailable-msg"))
        return
    result = eljur_info.get("result")
    if not result:
        await message.answer(l10n.format_value("register-auth-wrong-data-msg"))
        return

    if get_user_status(message.from_user.id) != locale.format_value("register-input-wishes-status"):
        return

    insert_registration(message.from_user.id, message.html_text, result)
    set_user_status(message.from_user.id, l10n.format_value("register-confirm-status"))
    await message.answer(
        get_my_info_msg(message.from_user.id, l10n, True, eljur_info=eljur_info),
        reply_markup=get_confirm_kb(),
    )


@router.message(
    lambda message: get_user_status(message.from_user.id) == locale.format_value("register-confirm-status") and
                    message.text == locale.format_value("yes-btn"))
async def registration_confirm_handler(message: Message, l10n: FluentLocalization):
    set_user_status(message.from_user.id, locale.format_value("main-menu-status"))
    await message.answer(l10n.format_value("register-end-msg"),
                         reply_markup=get_main_kb_for_any_user(message.from_user.id))


@router.message()
async def not_handled_handler(message: Message, l10n: FluentLocalization):
    await message.answer(l10n.format_value("dont-understood"))
