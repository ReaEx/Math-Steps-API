from __future__ import annotations

import sympy as sp

from math.parser import X


def plain_expr(expr) -> str:
    return sp.sstr(expr).replace("**", "^").replace("*", "")


def linear_steps(lhs, rhs, poly):
    a, b = poly.all_coeffs()
    root = sp.simplify(-b / a)
    standard = sp.expand(lhs - rhs)
    steps = [
        {
            "index": 1,
            "title": "Переносим всё в одну часть",
            "latex": sp.latex(sp.Eq(standard, 0)),
            "explanation": "Приводим уравнение к виду ax + b = 0.",
        },
        {
            "index": 2,
            "title": "Переносим число",
            "latex": sp.latex(sp.Eq(a * X, -b)),
            "explanation": f"Свободный член {sp.latex(b)} переносим вправо.",
        },
        {
            "index": 3,
            "title": "Делим на коэффициент",
            "latex": sp.latex(sp.Eq(X, root)),
            "explanation": f"Делим обе части на {plain_expr(a)}.",
        },
        {
            "index": 4,
            "title": "Проверяем корень",
            "latex": f"{sp.latex(sp.simplify(lhs.subs(X, root)))} = {sp.latex(sp.simplify(rhs.subs(X, root)))}",
            "explanation": "Подставляем корень в исходное уравнение.",
        },
    ]
    return steps, root


def quadratic_steps(lhs, rhs, poly):
    a, b, c = poly.all_coeffs()
    standard = sp.expand(lhs - rhs)
    discriminant = sp.simplify(b * b - 4 * a * c)
    steps = [
        {
            "index": 1,
            "title": "Стандартный вид",
            "latex": sp.latex(sp.Eq(standard, 0)),
            "explanation": "Переносим всё в левую часть и сравниваем с ax^2 + bx + c = 0.",
        },
        {
            "index": 2,
            "title": "Коэффициенты",
            "latex": f"a = {sp.latex(a)},\\ b = {sp.latex(b)},\\ c = {sp.latex(c)}",
            "explanation": "Выписываем a, b и c.",
        },
        {
            "index": 3,
            "title": "Дискриминант",
            "latex": (
                f"D = {sp.latex(b)}^2 - 4 \\cdot {sp.latex(a)} \\cdot "
                f"{sp.latex(c)} = {sp.latex(discriminant)}"
            ),
            "explanation": "Считаем D = b^2 - 4ac.",
        },
    ]
    if discriminant.is_negative or (discriminant.is_real and float(discriminant) < 0):
        steps.append(
            {
                "index": 4,
                "title": "Проверяем дискриминант",
                "latex": f"D = {sp.latex(discriminant)} < 0",
                "explanation": "D < 0 — действительных корней нет.",
            }
        )
        return steps, "нет действительных корней", "\\varnothing", []

    if discriminant == 0:
        root = sp.simplify(-b / (2 * a))
        steps.append(
            {
                "index": 4,
                "title": "Находим корень",
                "latex": sp.latex(sp.Eq(X, root)),
                "explanation": "При D = 0 корень один.",
            }
        )
        return steps, f"x = {plain_expr(root)}", sp.latex(sp.Eq(X, root)), [root]

    root1 = sp.simplify((-b - sp.sqrt(discriminant)) / (2 * a))
    root2 = sp.simplify((-b + sp.sqrt(discriminant)) / (2 * a))
    steps.append(
        {
            "index": 4,
            "title": "Формула корней",
            "latex": (
                f"x_{{1,2}} = \\frac{{-({sp.latex(b)}) \\pm "
                f"\\sqrt{{{sp.latex(discriminant)}}}}}"
                f"{{2 \\cdot {sp.latex(a)}}}"
            ),
            "explanation": "Подставляем коэффициенты в формулу корней.",
        }
    )
    steps.append(
        {
            "index": 5,
            "title": "Ответ",
            "latex": f"x_1 = {sp.latex(root1)},\\ x_2 = {sp.latex(root2)}",
            "explanation": "Указываем оба корня.",
        }
    )
    return (
        steps,
        f"x_1 = {plain_expr(root1)}, x_2 = {plain_expr(root2)}",
        f"{sp.latex(sp.Eq(X, root1))},\\ {sp.latex(sp.Eq(X, root2))}",
        [root1, root2],
    )