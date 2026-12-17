"""Минимальный клиент vision-модели для распознавания выражения на фото."""

from __future__ import annotations

import base64
import os

import httpx
from dotenv import load_dotenv

from .errors import MathError

load_dotenv()

PROMPT = (
    "Ты распознаёшь математическое выражение на изображении. "
    "Верни только одну строку с выражением в обычном тексте: "
    "числа, x, +, -, *, /, ^, скобки и знак =. "
    "Не используй LaTeX, доллары, code fences и пояснения. "
    "Если выражение не читается, верни ровно UNREADABLE."
)


def recognize_expression(image: bytes, mime_type: str) -> str:
    api_key = os.getenv("VISION_API_KEY") or os.getenv("DEEPSEEK_API_KEY")
    if not api_key:
        raise MathError(
            "VISION_UNAVAILABLE",
            "Не задан DEEPSEEK_API_KEY",
            503,
        )

    model = os.getenv("VISION_MODEL", "deepseek-flash")
    url = os.getenv(
        "VISION_API_URL",
        "https://api.deepseek.com/chat/completions",
    )
    mime = "image/jpeg" if mime_type in {"image/jpg", "image/jpeg"} else mime_type
    data_url = f"data:{mime};base64,{base64.b64encode(image).decode('ascii')}"

    payload = {
        "model": model,
        "temperature": 0,
        "max_tokens": 200,
        "messages": [
            {"role": "system", "content": PROMPT},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": "Распознай выражение."},
                    {"type": "image_url", "image_url": {"url": data_url}},
                ],
            },
        ],
    }

    try:
        with httpx.Client(timeout=25.0) as client:
            response = client.post(
                url,
                headers={"Authorization": f"Bearer {api_key}"},
                json=payload,
            )
    except httpx.HTTPError as exc:
        raise MathError(
            "VISION_UNAVAILABLE",
            "Сервис распознавания временно недоступен",
            503,
        ) from exc

    if response.status_code == 401:
        raise MathError("VISION_UNAVAILABLE", "Проверьте DEEPSEEK_API_KEY", 503)
    if response.status_code >= 400:
        raise MathError(
            "VISION_UNAVAILABLE",
            "Сервис распознавания временно недоступен",
            503,
        )

    try:
        content = response.json()["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        raise MathError("PARSE_ERROR", "Не удалось распознать выражение", 422) from exc

    if isinstance(content, list):
        text = "".join(
            str(part.get("text", ""))
            for part in content
            if isinstance(part, dict)
        )
    else:
        text = str(content)

    text = text.strip().replace("$", "").replace("`", "").strip()
    if text.startswith("```"):
        text = text.strip("`").strip()
    text = text.splitlines()[0].strip() if text else ""

    if not text or text.upper().startswith("UNREADABLE"):
        raise MathError("PARSE_ERROR", "Не удалось распознать выражение", 422)
    if len(text) > 300:
        raise MathError("PARSE_ERROR", "Выражение слишком длинное", 422)
    return text
