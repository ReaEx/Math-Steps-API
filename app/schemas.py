from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class SolveRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expression: str = Field(..., min_length=1, max_length=300)
    mode: Literal["solve", "simplify", "expand"]


class Step(BaseModel):
    index: int
    title: str
    latex: str
    explanation: str


class GraphData(BaseModel):
    can_plot: bool
    reason: str | None = None
    expressions: list[dict[str, Any]] = Field(default_factory=list)
    domain: dict[str, float] | None = None
    samples: list[dict[str, float | None]] = Field(default_factory=list)
    features: dict[str, Any] | None = None


class SolveResponse(BaseModel):
    expression: str
    normalized: str
    result: str
    result_latex: str
    steps: list[Step]
    graph_data: GraphData
    warnings: list[str] = Field(default_factory=list)


class ErrorBody(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    error: ErrorBody
