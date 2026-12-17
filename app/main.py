from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from .api import router as api_router
from .errors import MathError

BASE_DIR = Path(__file__).resolve().parent.parent
WEB_DIR = BASE_DIR / "web"

app = FastAPI(title="Math Steps API", version="0.1.0")

# API и докуменация регистрируются до монтирования статики на "/",
# иначе монтирование перехватит /api/*, /docs и /openapi.json.
app.include_router(api_router, prefix="/api")


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(
        status_code=400,
        content={"error": {"code": "BAD_REQUEST", "message": "Проверьте запрос"}},
    )


@app.exception_handler(MathError)
async def math_error_handler(request: Request, exc: MathError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"code": exc.code, "message": exc.message}},
    )


@app.exception_handler(StarletteHTTPException)
async def http_error_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"code": "HTTP_ERROR", "message": str(exc.detail)}},
    )


@app.exception_handler(Exception)
async def internal_error_handler(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content={"error": {"code": "INTERNAL", "message": "Попробуйте ещё раз"}},
    )


# html=True: "/" отдаёт web/index.html, а "/style.css" и "/app.js" — соседние
# файлы из web/. Именно поэтому относительные пути в index.html работают,
# а не 404, как было с mount("/web").
app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")
