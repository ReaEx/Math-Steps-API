from fastapi import APIRouter

from .math_stub import solve_expression
from .schemas import ErrorResponse, SolveRequest, SolveResponse

router = APIRouter()


@router.get("/health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.post(
    "/solve",
    tags=["solve"],
    response_model=SolveResponse,
    responses={
        422: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
    },
)
def solve(payload: SolveRequest) -> dict:
    return solve_expression(payload.expression, payload.mode)
