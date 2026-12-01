from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def create_log(
    level="INFO",
    service="test-service",
    event="TEST_EVENT",
    message="Test log message",
    duration_ms=None
):
    log = {
        "timestamp": "2026-12-01T10:00:00Z",
        "level": level,
        "service": service,
        "event": event,
        "message": message
    }

    if duration_ms is not None:
        log["durationMs"] = duration_ms

    return log


def test_analyze_valid_logs():
    response = client.post(
        "/api/v1/analyze",
        json={
            "logs": [
                create_log(),
                create_log(level="WARN"),
                create_log(level="ERROR"),
                create_log(
                    level="ERROR",
                    event="PAYMENT_FAILED",
                    duration_ms=3500
                )
            ]
        }
    )

    assert response.status_code == 200

    body = response.json()

    assert body["success"] is True
    assert body["data"]["totalLogs"] == 4
    assert body["data"]["severity"] == {
        "INFO": 1,
        "WARN": 1,
        "ERROR": 2
    }
    assert body["data"]["anomalyCount"] == 1
    assert body["data"]["incidentCount"] == 1


def test_analyze_empty_batch():
    response = client.post(
        "/api/v1/analyze",
        json={"logs": []}
    )

    assert response.status_code == 422


def test_analyze_batch_exceeding_limit():
    logs = [create_log() for _ in range(501)]

    response = client.post(
        "/api/v1/analyze",
        json={"logs": logs}
    )

    assert response.status_code == 422


def test_analyze_rejects_invalid_log_level():
    response = client.post(
        "/api/v1/analyze",
        json={
            "logs": [
                create_log(level="DEBUG")
            ]
        }
    )

    assert response.status_code == 422


def test_analyze_rejects_timestamp_without_timezone():
    log = create_log()
    log["timestamp"] = "2026-12-01T10:00:00"

    response = client.post(
        "/api/v1/analyze",
        json={"logs": [log]}
    )

    assert response.status_code == 422
