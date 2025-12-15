from jose import jwt

from utils import generate_jwt_token_for_qr


def generate_jwt_token(telegram_id: int) -> str:
    payload = {
        "tg_id": telegram_id,
        "type": "person"
    }
    return jwt.encode(payload, "EVERYDAY_IM_SHUFFLING_DSIUGDSDS", algorithm="HS256")

print(generate_jwt_token_for_qr(6130686152))
print(generate_jwt_token(6130686152))