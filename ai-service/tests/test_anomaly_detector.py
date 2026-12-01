
from datetime import datetime, timezone

from app.models.log import LogEntry
from app.services.anomaly_detector import detect_anomalies


def create_log(
    level="INFO",
    service="ecommerce-api",
    event="TEST_EVENT",
    duration_ms=None
):
    return LogEntry(
        timestamp=datetime.now(timezone.utc),
        level=level,
        service=service,
        event=event,
        message="Test log message",
        durationMs=duration_ms
    )


def test_error_spike():
    logs = [
        create_log(level="ERROR"),
        create_log(level="ERROR"),
        create_log(level="ERROR")
    ]

    anomalies = detect_anomalies(logs)

    assert any(
        anomaly["type"] == "ERROR_SPIKE"
        for anomaly in anomalies
    )


def test_repeated_failures():
    logs = [
        create_log(level="ERROR", event="PAYMENT_FAILED"),
        create_log(level="ERROR", event="PAYMENT_FAILED"),
        create_log(level="ERROR", event="PAYMENT_FAILED")
    ]

    anomalies = detect_anomalies(logs)

    assert any(
        anomaly["type"] == "REPEATED_FAILURE"
        for anomaly in anomalies
    )


def test_slow_request():
    logs = [
        create_log(duration_ms=3500)
    ]

    anomalies = detect_anomalies(logs)

    assert any(
        anomaly["type"] == "SLOW_REQUEST"
        for anomaly in anomalies
    )


def test_database_connection_failures():
    logs = [
        create_log(
            level="ERROR",
            service="database-service",
            event="DATABASE_CONNECTION_FAILED"
        ),
        create_log(
            level="ERROR",
            service="database-service",
            event="DATABASE_CONNECTION_FAILED"
        )
    ]

    anomalies = detect_anomalies(logs)

    assert any(
        anomaly["type"] == "DATABASE_CONNECTION_FAILURES"
        for anomaly in anomalies
    )


def test_no_anomalies():
    logs = [
        create_log(),
        create_log(level="INFO", event="USER_LOGIN")
    ]

    anomalies = detect_anomalies(logs)

    assert anomalies == []
