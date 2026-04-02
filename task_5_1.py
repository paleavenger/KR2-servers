import uuid
from fastapi import FastAPI, Response, Cookie, HTTPException
from pydantic import BaseModel
from typing import Optional

app = FastAPI()

# Простая БД пользователей
USERS_DB = {
    "user123": {
        "password": "password123",
        "name": "John Doe",
        "email": "user123@example.com",
    }
}

# Хранилище сессий: token -> username
sessions: dict[str, str] = {}


class LoginData(BaseModel):
    username: str
    password: str


@app.post("/login")
def login(data: LoginData, response: Response):
    user = USERS_DB.get(data.username)
    if not user or user["password"] != data.password:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = str(uuid.uuid4())
    sessions[token] = data.username

    response.set_cookie(
        key="session_token",
        value=token,
        httponly=True,   # недоступен из JS
        secure=False,    # поставить True при HTTPS
        samesite="lax",
    )
    return {"message": "Login successful"}


@app.get("/user")
def get_user(session_token: Optional[str] = Cookie(default=None)):
    if session_token is None or session_token not in sessions:
        raise HTTPException(status_code=401, detail={"message": "Unauthorized"})

    username = sessions[session_token]
    user = USERS_DB[username]
    return {
        "username": username,
        "name": user["name"],
        "email": user["email"],
    }
