"""Клиент vision-модели для распознавания выражения на фото.

Ключ можно передать из браузера (заголовок X-Vision-Key). Если он не пришёл,
берётся из окружения: VISION_API_KEY или DEEPSEEK_API_KEY.
Провайдер по умолчанию — Polza (OpenAI-совместимый), модель — дешёвая
мультимодальная Qwen4 35B A3B. Меняется через окружение.
"""

from __future__ import annotations

import base64
import os

import httpx
from dotenv import load_dotenv

from .errors import MathError

load_dotenv()

DEFAULT_MODEL = "qwen/qwen4-35b-a3b"
DEFAULT_URL = "https://polza.ai/api/v1/chat/completions"

PROMPT = (
    "Ты распознаёшь математическое выражение на изображении. "
    "Верни только одну строку с выражением в обычном тексте: "
    "числа, x, +, -, *, /, ^, скобки и знак =. "
    "Не используй LaTeX, доллары, code fences и пояснения. "
    "Если выражение не читается, верни ровно UNREADABLE."
)


def _resolve_key(api_key: str | None) -> str:
    key = (api_key or "").strip()
    if not key:
        key = (os.getenv("VISION_API_KEY") or os.getenv("DEEPSEEK_API_KEY") or "").strip()
    if not key:
        raise MathError(
            "VISION_UNAVAILABLE",
            "Не задан API-ключ распознавания",
            503,
        )
    return key


def recognize_expression(
    image: bytes,
    mime_type: str,
    api_key: str | None = None,
) -> str:
    key = _resolve_key(api_key)

    model = os.getenv("VISION_MODEL", DEFAULT_MODEL)
    url = os.getenv("VISION_API_URL", DEFAULT_URL)
    mime = "image/jpeg" if mime_type in {"image/jpg", "image/jpeg"} else mime_type
    data_url = f"data:{mime};base64,{base64.b64encode(image).decode('ascii')}"

    payload = {
        "model": model,
        "temperature": 0,
        "max_tokens": 500,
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
        with httpx.Client(timeout=40.0) as client:
            response = client.post(
                url,
                headers={"Authorization": f"Bearer {key}"},
                json=payload,
            )
    except httpx.HTTPError as exc:
        raise MathError(
            "VISION_UNAVAILABLE",
            "Сервис распознавания временно недоступен",
            503,
        ) from exc

    if response.status_code in {401, 403}:
        raise MathError("VISION_UNAVAILABLE", "Проверьте API-ключ", 503)
    if response.status_code == 429:
        raise MathError(
            "VISION_UNAVAILABLE",
            "Слишком много запросов, попробуйте позже",
            503,
        )
    if response.status_code >= 400:
        raise MathError(
            "VISION_UNAVAILABLE",
            "Модель не приняла изображение. Проверьте, что выбрана vision-модель",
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
        text = str(content or "")

    text = text.strip().replace("$", "").replace("`", "").strip()
    if text.startswith("```"):
        text = text.strip("`").strip()
    text = text.splitlines()[0].strip() if text else ""

    if not text or text.upper().startswith("UNREADABLE"):
        raise MathError("PARSE_ERROR", "Не удалось распознать выражение", 422)
    if len(text) > 300:
        raise MathError("PARSE_ERROR", "Выражение слишком длинное", 422)
    return text


def vision_settings() -> dict[str, str]:
    """Что реально пойдёт в запрос — для отладочной ручки /api/vision-status."""
    return {
        "model": os.getenv("VISION_MODEL", DEFAULT_MODEL),
        "url": os.getenv("VISION_API_URL", DEFAULT_URL),
        "has_env_key": bool(
            (os.getenv("VISION_API_KEY") or os.getenv("DEEPSEEK_API_KEY") or "").strip()
        ),
    }
