
from app.services.incident_correlator import correlate_incidents


def test_correlates_anomalies_with_same_service():
    anomalies = [
        {
            "type": "ERROR_SPIKE",
            "severity": "HIGH",
            "service": "ecommerce-api"
        },
        {
            "type": "REPEATED_FAILURE",
            "severity": "HIGH",
            "service": "ecommerce-api"
        }
    ]

    incidents = correlate_incidents(anomalies)

    assert len(incidents) == 1
    assert incidents[0]["anomalyCount"] == 2
    assert incidents[0]["affectedServices"] == ["ecommerce-api"]


def test_keeps_unrelated_services_separate():
    anomalies = [
        {
            "type": "ERROR_SPIKE",
            "severity": "HIGH",
            "service": "ecommerce-api"
        },
        {
            "type": "SLOW_REQUEST",
            "severity": "MEDIUM",
            "service": "payment-service"
        }
    ]

    incidents = correlate_incidents(anomalies)

    assert len(incidents) == 2


def test_correlates_through_shared_services():
    anomalies = [
        {
            "type": "ERROR_SPIKE",
            "severity": "HIGH",
            "service": "ecommerce-api"
        },
        {
            "type": "DATABASE_CONNECTION_FAILURES",
            "severity": "CRITICAL",
            "services": ["ecommerce-api", "database-service"]
        },
        {
            "type": "REPEATED_FAILURE",
            "severity": "HIGH",
            "service": "database-service"
        }
    ]

    incidents = correlate_incidents(anomalies)

    assert len(incidents) == 1
    assert incidents[0]["anomalyCount"] == 3
    assert incidents[0]["severity"] == "CRITICAL"

    assert incidents[0]["affectedServices"] == [
        "database-service",
        "ecommerce-api"
    ]


def test_returns_empty_list_without_anomalies():
    incidents = correlate_incidents([])

    assert incidents == []


def test_incident_severity_uses_highest_anomaly_severity():
    anomalies = [
        {
            "type": "SLOW_REQUEST",
            "severity": "MEDIUM",
            "service": "ecommerce-api"
        },
        {
            "type": "ERROR_SPIKE",
            "severity": "HIGH",
            "service": "ecommerce-api"
        }
    ]

    incidents = correlate_incidents(anomalies)

    assert incidents[0]["severity"] == "HIGH"
