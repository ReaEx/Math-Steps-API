from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health() -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_index() -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert "Math Steps API" in response.text


def test_solve_linear() -> None:
    response = client.post(
        "/api/solve",
        json={"expression": "2x+3=7", "mode": "solve"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["result"] == "x = 2"
    assert len(body["steps"]) == 3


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


def test_unsupported() -> None:
    response = client.post(
        "/api/solve",
        json={"expression": "x^2=4", "mode": "solve"},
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
