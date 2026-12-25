from __future__ import annotations

import re
import sympy as sp

from math.parser import X

_JS_ALLOWED = re.compile(r"^[0-9xX+\-*/^().\s]*$")


def _js_expression(expr) -> str | None:
    raw = sp.sstr(expr).replace("**", "^").replace(" ", "")
    if not _JS_ALLOWED.match(raw):
        return None
    for tok in re.findall(r"[A-Za-z_]+", raw):
        if tok.lower() not in {"x", "pi"}:
            return None
    return raw


def _samples(expr, xmin: float = -10.0, xmax: float = 10.0, count: int = 201) -> list[dict]:
    step = (xmax - xmin) / (count - 1)
    out = []
    for i in range(count):
        xv = xmin + i * step
        yv = expr.subs(X, xv)
        if getattr(yv, "is_real", False):
            try:
                out.append({"x": round(xv, 2), "y": round(float(yv), 6)})
            except (TypeError, ValueError):
                continue
    return out


def _real_roots(expr) -> list[float]:
    roots = []
    try:
        for root in sp.solve(expr, X):
            if getattr(root, "is_real", False):
                try:
                    roots.append(round(float(root), 6))
                except (TypeError, ValueError):
                    continue
    except Exception:
        pass
    return roots


def _y_intercept(expr) -> float | None:
    y0 = expr.subs(X, 0)
    if getattr(y0, "is_real", False):
        try:
            return round(float(y0), 6)
        except (TypeError, ValueError):
            return None
    return None


def build_graph(expr, kind: str) -> dict:
    if not expr.has(X):
        return {"can_plot": False, "kind": "none", "reason": "В выражении нет x."}
    js = _js_expression(expr)
    if js is None:
        return {
            "can_plot": False,
            "kind": "none",
            "reason": "Выражение содержит функции, которые не поддерживаются на графике.",
        }
    try:
        samples = _samples(expr)
        roots = _real_roots(expr)
        y_intercept = _y_intercept(expr)
    except Exception:
        return {
            "can_plot": False,
            "kind": "none",
            "reason": "Не удалось подготовить данные графика.",
        }
    return {
        "can_plot": True,
        "kind": kind,
        "expressions": [{"latex": sp.latex(expr), "js": js}],
        "domain": {"xmin": -10, "xmax": 10},
        "samples": samples,
        "features": {"roots": roots, "y_intercept": y_intercept},
        "reason": None,
    }