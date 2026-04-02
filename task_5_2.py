import uuid
from fastapi import FastAPI, Response, Cookie, HTTPException
from pydantic import BaseModel
from typing import Optional
from itsdangerous import URLSafeSerializer, BadSignature

app = FastAPI()

SECRET_KEY = "super-secret-key-change-in-production"
serializer = URLSafeSerializer(SECRET_KEY)

USERS_DB = {
    "user123": {
        "user_id": str(uuid.uuid4()),
        "password": "password123",
        "name": "John Doe",
        "email": "user123@example.com",
    }
}


class LoginData(BaseModel):
    username: str
    password: str


def create_session_token(user_id: str) -> str:
    # Формат: <user_id>.<signature>  — itsdangerous делает это автоматически
    return serializer.dumps(user_id)


def verify_session_token(token: str) -> str:
    # Возвращает user_id если подпись верна, иначе выбрасывает BadSignature
    return serializer.loads(token)


@app.post("/login")
def login(data: LoginData, response: Response):
    user = USERS_DB.get(data.username)
    if not user or user["password"] != data.password:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = create_session_token(user["user_id"])

    response.set_cookie(
        key="session_token",
        value=token,
        httponly=True,
        secure=False,       # True при HTTPS
        samesite="lax",
        max_age=3600,       # 1 час
    )
    return {"message": "Login successful"}


@app.get("/profile")
def get_profile(session_token: Optional[str] = Cookie(default=None)):
    if session_token is None:
        raise HTTPException(status_code=401, detail={"message": "Unauthorized"})

    try:
        user_id = verify_session_token(session_token)
    except BadSignature:
        raise HTTPException(status_code=401, detail={"message": "Unauthorized"})

    # Находим пользователя по user_id
    user = next((u for u in USERS_DB.values() if u["user_id"] == user_id), None)
    if not user:
        raise HTTPException(status_code=401, detail={"message": "Unauthorized"})

    return {
        "user_id": user_id,
        "name": user["name"],
        "email": user["email"],
    }
