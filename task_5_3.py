import uuid
import time
import hmac
import hashlib
from fastapi import FastAPI, Cookie, Response
from pydantic import BaseModel
from typing import Optional

app = FastAPI()

SECRET_KEY = "super-secret-key-change-in-production"

SESSION_LIFETIME = 300      # 5 минут — максимальное время без активности
RENEW_THRESHOLD = 180       # 3 минуты — минимальное время для продления

USERS_DB = {
    "user123": {
        "user_id": "d92d5e6e-98a1-4c2a-b3c7-5d5e8d7f8e9a",
        "password": "password123",
        "name": "John Doe",
        "email": "user123@example.com",
    }
}


# ---------- Подпись ----------

def sign(user_id: str, timestamp: int) -> str:
    """Создаёт HMAC-подпись для пары user_id + timestamp."""
    message = f"{user_id}.{timestamp}".encode()
    return hmac.new(SECRET_KEY.encode(), message, hashlib.sha256).hexdigest()


def create_token(user_id: str, timestamp: int) -> str:
    """Формирует токен: <user_id>.<timestamp>.<signature>"""
    signature = sign(user_id, timestamp)
    return f"{user_id}.{timestamp}.{signature}"


def parse_token(token: str) -> tuple[str, int, str]:
    """
    Разбирает токен на части.
    UUID содержит дефисы, поэтому разбиваем справа: последние два сегмента —
    signature и timestamp, всё остальное — user_id.
    """
    parts = token.rsplit(".", 2)
    if len(parts) != 3:
        raise ValueError("Invalid token format")
    user_id, raw_ts, signature = parts
    return user_id, int(raw_ts), signature


def verify_token(token: str) -> tuple[str, int]:
    """
    Проверяет подпись и возвращает (user_id, timestamp).
    Выбрасывает ValueError при любой проблеме.
    """
    try:
        user_id, timestamp, signature = parse_token(token)
    except (ValueError, TypeError):
        raise ValueError("Invalid token format")

    expected = sign(user_id, timestamp)
    if not hmac.compare_digest(expected, signature):
        raise ValueError("Invalid signature")

    return user_id, timestamp


# ---------- Вспомогательная функция установки куки ----------

def set_session_cookie(response: Response, user_id: str, timestamp: int) -> None:
    token = create_token(user_id, timestamp)
    response.set_cookie(
        key="session_token",
        value=token,
        httponly=True,
        secure=False,       # True при HTTPS
        samesite="lax",
        max_age=SESSION_LIFETIME,
    )


# ---------- Маршруты ----------

class LoginData(BaseModel):
    username: str
    password: str


@app.post("/login")
def login(data: LoginData, response: Response):
    user = USERS_DB.get(data.username)
    if not user or user["password"] != data.password:
        response.status_code = 401
        return {"message": "Invalid credentials"}

    now = int(time.time())
    set_session_cookie(response, user["user_id"], now)
    return {"message": "Login successful"}


@app.get("/profile")
def get_profile(
    response: Response,
    session_token: Optional[str] = Cookie(default=None),
):
    # 1. Токен отсутствует
    if session_token is None:
        response.status_code = 401
        return {"message": "Unauthorized"}

    # 2. Проверяем подпись
    try:
        user_id, last_active = verify_token(session_token)
    except ValueError:
        response.status_code = 401
        return {"message": "Invalid session"}

    now = int(time.time())
    elapsed = now - last_active

    # 3. Сессия истекла (> 5 минут)
    if elapsed >= SESSION_LIFETIME:
        response.status_code = 401
        return {"message": "Session expired"}

    # 4. Находим пользователя
    user = next((u for u in USERS_DB.values() if u["user_id"] == user_id), None)
    if not user:
        response.status_code = 401
        return {"message": "Invalid session"}

    # 5. Продлеваем куку только если прошло >= 3 минут (но < 5)
    if elapsed >= RENEW_THRESHOLD:
        set_session_cookie(response, user_id, now)

    return {
        "user_id": user_id,
        "name": user["name"],
        "email": user["email"],
        "session_age_seconds": elapsed,
    }
