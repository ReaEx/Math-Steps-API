from fastapi import APIRouter

from .math_stub import solve_expression
from .schemas import ErrorResponse, SolveRequest, SolveResponse

router = APIRouter()

ERROR_RESPONSES = {
    400: {"model": ErrorResponse, "description": "Некорректный запрос"},
    422: {"model": ErrorResponse, "description": "Выражение не поддерживается"},
    500: {"model": ErrorResponse, "description": "Внутренняя ошибка сервера"},
}


@router.get("/health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.post(
    "/solve",
    tags=["solve"],
    response_model=SolveResponse,
    responses=ERROR_RESPONSES,
)
def solve(payload: SolveRequest) -> dict:
    return solve_expression(payload.expression, payload.mode)
