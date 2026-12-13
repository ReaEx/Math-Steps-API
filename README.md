# Math Steps API

Backend сервиса пошагового решения уравнений: текст → ответ, шаги, данные для графика.

## Стек

- Python 3.12+
- FastAPI + Pydantic
- SymPy
- pytest + httpx

## Запуск
- python -m venv .venv
- .venv\Scripts\activate
- pip install -r requirements.txt
- uvicorn app.main:app --reload

####  
- http://127.0.0.1:8000 — страница
- http://127.0.0.1:8000/docs — Swagger UI
- http://127.0.0.1:8000/api/health — health-check



### Режимы

| mode | Что делает | Пример |
|---|---|---|
| solve | Решает уравнение относительно x | 2x+3=7 → x = 2 |
| simplify | Приводит полином к короткому виду | 2x+3x-4 → 5x - 4 |
| expand | Раскрывает скобки и степени | (x+2)^2 → x^2 + 4x + 4 |

### graph_data

| Поле | Тип | Что внутри |
|---|---|---|
| can_plot | bool | Можно ли строить график |
| kind | "function", "equation", "none" | Что строим |
| expressions | array | [{latex, js}] - js для mathjs |
| domain | object | {xmin: -10, xmax: 10} |
| samples | array | Точки {x, y} для fallback, до 201 |
| features | object | roots, y_intercept |
| reason | string, null | Почему график не строится |

Для уравнения строится y = lhs - rhs (kind: "equation"), корни в features.roots.
Для simplify/expand режим шагов не предусмотрен: steps  пустой массив.

## Ошибки
Единый формат:
json
{"error": {"code": "BAD_REQUEST", "message": "Проверьте запрос"}}


| HTTP | Код | Когда |
|---|---|---|
| 400 | BAD_REQUEST | Нет expression, пустая строка (в том числе из пробелов), неизвестный mode, лишние поля, длина > 300 |
| 422 | UNSUPPORTED | Выражение вне демо-заглушки |
| 500 | INTERNAL | Непредвиденная ошибка |

