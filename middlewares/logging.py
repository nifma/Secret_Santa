from aiogram import BaseMiddleware
from aiogram.types import Message, CallbackQuery, PreCheckoutQuery

from utils import insert_logs


class LoggingMiddleware(BaseMiddleware):
    async def __call__(self, handler, event, data: dict):
        if isinstance(event, Message):
            message = event.text
            insert_logs(event.from_user, "message", message)
        elif isinstance(event, CallbackQuery):
            callback_data = event.data
            insert_logs(event.from_user, "callback_query", callback_data)
        elif isinstance(event, PreCheckoutQuery):
            invoice_payload = event.invoice_payload
            insert_logs(event.from_user, "pre_checkout_query", invoice_payload)

        return await handler(event, data)
