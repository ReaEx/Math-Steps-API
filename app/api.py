from io import BytesIO

from fastapi import APIRouter, File, Form, Header, UploadFile
from PIL import Image

from .errors import MathError
from .math_engine import solve_expression
from .schemas import ErrorResponse, SolveRequest, SolveResponse
from .vision import recognize_expression, vision_settings

Image.MAX_IMAGE_PIXELS = 25_000_000
MAX_BYTES = 5 * 1024 * 1024
ALLOWED_MIME = {"image/jpeg", "image/jpg", "image/png", "image/webp"}

router = APIRouter()


@router.get("/health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/vision-status", tags=["system"])
def vision_status() -> dict[str, object]:
    """Какая модель и адрес используются. Ключ никогда не возвращается."""
    return vision_settings()


@router.post(
    "/solve",
    tags=["solve"],
    response_model=SolveResponse,
    responses={
        400: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
    },
)
def solve(payload: SolveRequest) -> dict:
    return solve_expression(payload.expression, payload.mode)


@router.post(
    "/solve-photo",
    tags=["solve"],
    response_model=SolveResponse,
    responses={
        400: {"model": ErrorResponse},
        413: {"model": ErrorResponse},
        415: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
)
def solve_photo(
    file: UploadFile = File(...),
    mode: str = Form("solve"),
    x_vision_key: str | None = Header(default=None, alias="X-Vision-Key"),
) -> dict:
    if mode not in {"solve", "simplify", "expand"}:
        raise MathError("BAD_REQUEST", "Неизвестный mode", 400)

    mime = (file.content_type or "").lower()
    if mime not in ALLOWED_MIME:
        raise MathError("BAD_IMAGE", "Поддерживаются JPEG, PNG и WEBP", 415)

    data = file.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise MathError("IMAGE_TOO_LARGE", "Файл больше 5 МБ", 413)

    try:
        with Image.open(BytesIO(data)) as image:
            image.verify()
    except Exception as exc:
        raise MathError("BAD_IMAGE", "Файл повреждён или не является изображением", 415) from exc

    expression = recognize_expression(data, mime, x_vision_key)
    return solve_expression(expression, mode)
