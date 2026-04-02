import re
from fastapi import FastAPI, Header, HTTPException
from typing import Optional

app = FastAPI()

# Паттерн для валидации Accept-Language
# Примеры валидных: "en", "en-US", "en-US,en;q=0.9,es;q=0.8", "*"
ACCEPT_LANGUAGE_PATTERN = re.compile(
    r"^(\*|[a-zA-Z]{1,8}(-[a-zA-Z0-9]{1,8})*)"
    r"(;q=0(\.\d{1,3})?)?"
    r"(,\s*(\*|[a-zA-Z]{1,8}(-[a-zA-Z0-9]{1,8})*)(;q=0(\.\d{1,3})?)?)*$"
)


@app.get("/headers")
def get_headers(
    user_agent: Optional[str] = Header(default=None),
    accept_language: Optional[str] = Header(default=None),
):
    # Проверка обязательных заголовков
    if user_agent is None:
        raise HTTPException(status_code=400, detail="Missing required header: User-Agent")
    if accept_language is None:
        raise HTTPException(status_code=400, detail="Missing required header: Accept-Language")

    # Валидация формата Accept-Language
    if not ACCEPT_LANGUAGE_PATTERN.match(accept_language):
        raise HTTPException(
            status_code=400,
            detail=f"Invalid Accept-Language format: '{accept_language}'"
        )

    return {
        "User-Agent": user_agent,
        "Accept-Language": accept_language,
    }
