import re
from datetime import datetime
from typing import Annotated
from fastapi import FastAPI, Response
from pydantic import BaseModel, field_validator, Field

app = FastAPI()

ACCEPT_LANGUAGE_PATTERN = re.compile(
    r"^(\*|[a-zA-Z]{1,8}(-[a-zA-Z0-9]{1,8})*)"
    r"(;q=0(\.\d{1,3})?)?"
    r"(,\s*(\*|[a-zA-Z]{1,8}(-[a-zA-Z0-9]{1,8})*)(;q=0(\.\d{1,3})?)?)*$"
)


class CommonHeaders(BaseModel):
    # FastAPI читает заголовки с подчёркиваниями и автоматически
    # маппит их из HTTP-заголовков с дефисами (user_agent → User-Agent)
    user_agent: str = Field(alias="user-agent")
    accept_language: str = Field(alias="accept-language")

    model_config = {"populate_by_name": True}

    @field_validator("accept_language")
    @classmethod
    def validate_accept_language(cls, v: str) -> str:
        if not ACCEPT_LANGUAGE_PATTERN.match(v):
            raise ValueError(f"Invalid Accept-Language format: '{v}'")
        return v


@app.get("/headers")
def get_headers(headers: Annotated[CommonHeaders, Header()]):
    return {
        "User-Agent": headers.user_agent,
        "Accept-Language": headers.accept_language,
    }


@app.get("/info")
def get_info(headers: Annotated[CommonHeaders, Header()], response: Response):
    response.headers["X-Server-Time"] = datetime.now().isoformat(timespec="seconds")
    return {
        "message": "Добро пожаловать! Ваши заголовки успешно обработаны.",
        "headers": {
            "User-Agent": headers.user_agent,
            "Accept-Language": headers.accept_language,
        },
    }
