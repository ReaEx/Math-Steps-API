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

### Фото
Ключ распознавания можно ввести прямо на странице: он уходит в заголовке X-Vision-Key и на сервере не сохраняется. Либо задать в .env:
- VISION_API_KEY=
- VISION_MODEL=qwen/qwen4-35b-a3b
- VISION_API_URL=https://polza.ai/api/v1/chat/completions

Без ключа ручной ввод работает, /api/solve-photo возвращает 503 VISION_UNAVAILABLE.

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
Каждый корень подставляется в исходное уравнение, а simplify/expand сверяется с исходником: при провале проверки — 500 INTERNAL, а не неверный ответ.

## Ошибки
Единый формат:
json
{"error": {"code": "BAD_REQUEST", "message": "Проверьте запрос"}}


| HTTP | Код | Когда |
|---|---|---|
| 400 | BAD_REQUEST | Нет expression, пустая строка (в том числе из пробелов), неизвестный mode, лишние поля, длина > 300 |
| 413 | IMAGE_TOO_LARGE | Файл больше 5 МБ |
| 415 | BAD_IMAGE | Не JPEG/PNG/WEBP или файл повреждён |
| 422 | PARSE_ERROR | Не удалось разобрать или распознать выражение |
| 422 | TOO_COMPLEX | Длина или степень выше лимита |
| 422 | UNSUPPORTED | Две переменные, дроби с x, функции, степень 3+ для solve |
| 500 | INTERNAL | Непредвиденная ошибка или провал проверки результата |
| 503 | VISION_UNAVAILABLE | Нет ключа или vision API недоступен |

## Тесты
- pytest -q — 93 теста
- tests/test_api.py — HTTP: контракт, валидация, коды ошибок, статика, фото (22)
- tests/test_math.py — golden-кейсы движка по §4.6 (71)

## Ограничения математики
- одна переменная x
- степень 1-4 для simplify/expand, 1-2 для solve
- дроби с x в знаменателе, функции sin/sqrt, системы — 422 UNSUPPORTED
- длина выражения ≤ 300 символов, узлов ≤ 200, степень ≤ 4
- app/math_engine.py — движок зоны B, модуль C может заменить его без изменения HTTP-контракта
