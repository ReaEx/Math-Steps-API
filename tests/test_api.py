import base64

import pytest
from fastapi.testclient import TestClient

from app.errors import MathError
from app.main import app
from app.vision import recognize_expression

client = TestClient(app)

TINY_PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAIAAAD91JpzAAAAE0lEQVR4nGP8//8/AwMDEwMYAAAkBgMBXaJOiAAAAABJRU5ErkJggg=="
)

TOP_LEVEL_KEYS = {
    "expression",
    "normalized",
    "result",
    "result_latex",
    "steps",
    "graph_data",
    "warnings",
}


def fake_recognize(data, mime, api_key=None):
    return "2x+3=7"


def test_health() -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_index() -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert "Math Steps API" in response.text


def test_static_assets_served_from_root() -> None:
    for asset in ("/style.css", "/app.js", "/mock_solve.json"):
        response = client.get(asset)
        assert response.status_code == 200, asset


def test_vision_status_hides_key(monkeypatch) -> None:
    monkeypatch.setenv("VISION_API_KEY", "super-secret-key")
    response = client.get("/api/vision-status")
    assert response.status_code == 200
    body = response.json()
    assert "super-secret-key" not in response.text
    assert body["has_env_key"] is True


def test_solve_linear() -> None:
    response = client.post(
        "/api/solve",
        json={"expression": "2x+3=7", "mode": "solve"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["result"] == "x = 2"
    assert len(body["steps"]) == 4
    assert body["graph_data"]["can_plot"] is True
    assert body["graph_data"]["kind"] == "equation"


def test_solve_quadratic() -> None:
    response = client.post(
        "/api/solve",
        json={"expression": "x^2-5x+6=0", "mode": "solve"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["result"] == "x_1 = 2, x_2 = 3"
    assert len(body["steps"]) == 5


def test_quadratic_no_real_roots() -> None:
    response = client.post(
        "/api/solve",
        json={"expression": "x^2+1=0", "mode": "solve"},
    )
    assert response.status_code == 200
    assert response.json()["result"] == "нет действительных корней"


def test_quadratic_zero_discriminant() -> None:
    response = client.post(
        "/api/solve",
        json={"expression": "x^2-4x+4=0", "mode": "solve"},
    )
    assert response.status_code == 200
    assert response.json()["result"] == "x = 2"


def test_simplify() -> None:
    response = client.post(
        "/api/solve",
        json={"expression": "2x+3x-4", "mode": "simplify"},
    )
    assert response.status_code == 200
    assert response.json()["result"] == "5x - 4"


def test_expand() -> None:
    response = client.post(
        "/api/solve",
        json={"expression": "(x+2)^2", "mode": "expand"},
    )
    assert response.status_code == 200
    assert response.json()["result"] == "x^2 + 4x + 4"


def test_graph_data() -> None:
    response = client.post(
        "/api/solve",
        json={"expression": "x^2-4", "mode": "simplify"},
    )
    assert response.status_code == 200
    graph = response.json()["graph_data"]
    assert graph["can_plot"] is True
    assert graph["kind"] == "function"
    assert len(graph["samples"]) > 100


def test_unsupported() -> None:
    response = client.post(
        "/api/solve",
        json={"expression": "x^3=1", "mode": "solve"},
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "UNSUPPORTED"


def test_missing_expression() -> None:
    response = client.post("/api/solve", json={"mode": "solve"})
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "BAD_REQUEST"


def test_unknown_mode() -> None:
    response = client.post(
        "/api/solve",
        json={"expression": "2x+3=7", "mode": "unknown"},
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "BAD_REQUEST"


def test_photo_solve(monkeypatch) -> None:
    monkeypatch.setattr("app.api.recognize_expression", fake_recognize)
    response = client.post(
        "/api/solve-photo",
        files={"file": ("equation.png", TINY_PNG, "image/png")},
        data={"mode": "solve"},
    )
    assert response.status_code == 200
    assert response.json()["result"] == "x = 2"


def test_photo_uses_key_from_header(monkeypatch) -> None:
    seen = {}

    def spy(data, mime, api_key=None):
        seen["key"] = api_key
        return "2x+3=7"

    monkeypatch.setattr("app.api.recognize_expression", spy)
    response = client.post(
        "/api/solve-photo",
        files={"file": ("equation.png", TINY_PNG, "image/png")},
        data={"mode": "solve"},
        headers={"X-Vision-Key": "user-key-123"},
    )
    assert response.status_code == 200
    assert seen["key"] == "user-key-123"


def test_photo_bad_mime() -> None:
    response = client.post(
        "/api/solve-photo",
        files={"file": ("equation.txt", b"2x+3=7", "text/plain")},
    )
    assert response.status_code == 415
    assert response.json()["error"]["code"] == "BAD_IMAGE"


def test_photo_too_large(monkeypatch) -> None:
    monkeypatch.setattr("app.api.recognize_expression", fake_recognize)
    big = b"\x00" * (5 * 1024 * 1024 + 1)
    response = client.post(
        "/api/solve-photo",
        files={"file": ("big.png", big, "image/png")},
    )
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "IMAGE_TOO_LARGE"


def test_photo_bad_mode(monkeypatch) -> None:
    monkeypatch.setattr("app.api.recognize_expression", fake_recognize)
    response = client.post(
        "/api/solve-photo",
        files={"file": ("equation.png", TINY_PNG, "image/png")},
        data={"mode": "unknown"},
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "BAD_REQUEST"


def test_photo_without_any_key(monkeypatch) -> None:
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    monkeypatch.delenv("VISION_API_KEY", raising=False)
    with pytest.raises(MathError) as exc_info:
        recognize_expression(TINY_PNG, "image/png")
    assert exc_info.value.status_code == 503
    assert exc_info.value.code == "VISION_UNAVAILABLE"


def test_photo_key_from_argument_overrides_env(monkeypatch) -> None:
    import httpx

    monkeypatch.setenv("VISION_API_KEY", "env-key")
    captured = {}

    def fake_post(self, url, headers=None, json=None, **kwargs):
        captured["auth"] = headers["Authorization"]
        request = httpx.Request("POST", url)
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": "2x+3=7"}}]},
            request=request,
        )

    monkeypatch.setattr(httpx.Client, "post", fake_post)
    result = recognize_expression(TINY_PNG, "image/png", "user-key-123")
    assert result == "2x+3=7"
    assert captured["auth"] == "Bearer user-key-123"


def test_photo_invalid_key_returns_503(monkeypatch) -> None:
    import httpx

    def fake_post(self, url, headers=None, json=None, **kwargs):
        request = httpx.Request("POST", url)
        return httpx.Response(401, json={"error": "bad key"}, request=request)

    monkeypatch.setattr(httpx.Client, "post", fake_post)
    with pytest.raises(MathError) as exc_info:
        recognize_expression(TINY_PNG, "image/png", "wrong-key")
    assert exc_info.value.status_code == 503


def test_photo_vision_api_down(monkeypatch) -> None:
    import httpx

    def boom(self, *args, **kwargs):
        raise httpx.ConnectError("down")

    monkeypatch.setattr(httpx.Client, "post", boom)
    with pytest.raises(MathError) as exc_info:
        recognize_expression(TINY_PNG, "image/png", "any-key")
    assert exc_info.value.status_code == 503


def test_contract_keys() -> None:
    response = client.post(
        "/api/solve",
        json={"expression": "2x+3=7", "mode": "solve"},
    )
    assert set(response.json()) == TOP_LEVEL_KEYS


def test_blank_expression() -> None:
    for expression in ("", "   ", "\t\n "):
        response = client.post(
            "/api/solve",
            json={"expression": expression, "mode": "solve"},
        )
        assert response.status_code == 400, expression
        assert response.json()["error"]["code"] == "BAD_REQUEST"


def test_extra_field() -> None:
    response = client.post(
        "/api/solve",
        json={"expression": "2x+3=7", "mode": "solve", "unexpected": 1},
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "BAD_REQUEST"


def test_internal_error(monkeypatch) -> None:
    def boom(expression: str, mode: str) -> dict:
        raise RuntimeError("boom")

    monkeypatch.setattr("app.api.solve_expression", boom)
    quiet_client = TestClient(app, raise_server_exceptions=False)
    response = quiet_client.post(
        "/api/solve",
        json={"expression": "2x+3=7", "mode": "solve"},
    )
    assert response.status_code == 500
    assert response.json() == {
        "error": {"code": "INTERNAL", "message": "Попробуйте ещё раз"}
    }
