from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_question_validation():
    response = client.post("/questions/ask", json={"question": "hi"})
    assert response.status_code == 422
