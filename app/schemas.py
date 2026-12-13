from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Expression = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=300),
]


class SolveRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expression: Expression
    mode: Literal["solve", "simplify", "expand"]


class Step(BaseModel):
    index: int
    title: str
    latex: str
    explanation: str


class GraphData(BaseModel):
    can_plot: bool
    kind: Literal["function", "equation", "none"] = "none"
    reason: str | None = None
    expressions: list[dict[str, Any]] = Field(default_factory=list)
    domain: dict[str, int | float] | None = None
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
