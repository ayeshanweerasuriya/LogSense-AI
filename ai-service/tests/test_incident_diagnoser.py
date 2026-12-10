import asyncio
import json
from unittest.mock import AsyncMock, patch

import pytest

from app.models.log import LogEntry
from app.services.incident_diagnoser import (
    build_incident_context,
    diagnose_incidents,
    validate_diagnoses,
)


INCIDENTS = [
    {
        "incidentId": "INC-001",
        "severity": "HIGH",
        "affectedServices": ["payment-api"],
        "anomalies": [
            {
                "type": "ERROR_SPIKE",
                "severity": "HIGH",
                "service": "payment-api"
            }
        ]
    }
]

LOGS = [
    LogEntry(
        timestamp="2026-12-11T10:00:00Z",
        level="ERROR",
        service="payment-api",
        event="PAYMENT_FAILED",
        message="Payment processing failed"
    ),
    LogEntry(
        timestamp="2026-12-11T10:01:00Z",
        level="WARN",
        service="payment-api",
        event="SLOW_PAYMENT",
        message="Payment processing took too long"
    ),
    LogEntry(
        timestamp="2026-12-11T10:02:00Z",
        level="INFO",
        service="payment-api",
        event="PAYMENT_STARTED",
        message="Payment started"
    ),
    LogEntry(
        timestamp="2026-12-11T10:03:00Z",
        level="ERROR",
        service="inventory-api",
        event="STOCK_ERROR",
        message="Inventory error"
    )
]


VALID_RESPONSE = {
    "diagnoses": [
        {
            "incidentId": "INC-001",
            "explanation": "The payment service is experiencing repeated failures.",
            "recommendations": [
                "Inspect payment service error logs.",
                "Check database connectivity."
            ]
        }
    ]
}


def test_build_incident_context_includes_relevant_logs():
    context = build_incident_context(INCIDENTS, LOGS)

    assert len(context["incidents"]) == 1

    incident = context["incidents"][0]

    assert incident["incidentId"] == "INC-001"
    assert incident["severity"] == "HIGH"
    assert len(incident["relevantLogs"]) == 2

    assert all(
        log["level"] in ("WARN", "ERROR")
        for log in incident["relevantLogs"]
    )

    assert all(
        log["service"] == "payment-api"
        for log in incident["relevantLogs"]
    )


def test_build_incident_context_limits_logs_to_twenty():
    logs = [
        LogEntry(
            timestamp=f"2026-12-11T10:{minute:02d}:00Z",
            level="ERROR",
            service="payment-api",
            event="PAYMENT_FAILED",
            message=f"Payment failure {minute}"
        )
        for minute in range(30)
    ]

    context = build_incident_context(INCIDENTS, logs)

    assert len(context["incidents"][0]["relevantLogs"]) == 20


def test_validate_diagnoses_accepts_valid_response():
    response = json.dumps(VALID_RESPONSE)

    result = validate_diagnoses(response, INCIDENTS)

    assert result == VALID_RESPONSE["diagnoses"]


def test_validate_diagnoses_rejects_invalid_json():
    with pytest.raises(ValueError, match="invalid JSON"):
        validate_diagnoses("{invalid json", INCIDENTS)


def test_validate_diagnoses_rejects_non_object_response():
    with pytest.raises(ValueError, match="JSON object"):
        validate_diagnoses("[]", INCIDENTS)


def test_validate_diagnoses_rejects_missing_diagnoses():
    with pytest.raises(ValueError, match="diagnoses list"):
        validate_diagnoses("{}", INCIDENTS)


def test_validate_diagnoses_rejects_unknown_incident_id():
    response = json.dumps({
        "diagnoses": [
            {
                **VALID_RESPONSE["diagnoses"][0],
                "incidentId": "INC-999"
            }
        ]
    })

    with pytest.raises(ValueError, match="unknown or invalid"):
        validate_diagnoses(response, INCIDENTS)


def test_validate_diagnoses_rejects_non_string_incident_id():
    response = json.dumps({
        "diagnoses": [
            {
                **VALID_RESPONSE["diagnoses"][0],
                "incidentId": ["INC-001"]
            }
        ]
    })

    with pytest.raises(ValueError, match="unknown or invalid"):
        validate_diagnoses(response, INCIDENTS)


def test_validate_diagnoses_rejects_duplicate_incident_ids():
    diagnosis = VALID_RESPONSE["diagnoses"][0]

    response = json.dumps({
        "diagnoses": [diagnosis, diagnosis]
    })

    with pytest.raises(ValueError, match="Duplicate"):
        validate_diagnoses(response, INCIDENTS)


def test_validate_diagnoses_rejects_empty_explanation():
    response = json.dumps({
        "diagnoses": [
            {
                **VALID_RESPONSE["diagnoses"][0],
                "explanation": " "
            }
        ]
    })

    with pytest.raises(ValueError, match="explanation"):
        validate_diagnoses(response, INCIDENTS)


def test_validate_diagnoses_rejects_invalid_recommendations():
    response = json.dumps({
        "diagnoses": [
            {
                **VALID_RESPONSE["diagnoses"][0],
                "recommendations": []
            }
        ]
    })

    with pytest.raises(ValueError, match="Recommendations"):
        validate_diagnoses(response, INCIDENTS)


def test_validate_diagnoses_rejects_missing_incident_diagnosis():
    incidents = INCIDENTS + [
        {
            "incidentId": "INC-002",
            "severity": "MEDIUM",
            "affectedServices": ["inventory-api"],
            "anomalies": []
        }
    ]

    response = json.dumps(VALID_RESPONSE)

    with pytest.raises(ValueError, match="every incident"):
        validate_diagnoses(response, incidents)


def test_diagnose_incidents_returns_empty_without_calling_ollama():
    with patch(
        "app.services.incident_diagnoser.generate_response",
        new_callable=AsyncMock
    ) as mock_generate:
        result = asyncio.run(diagnose_incidents([], LOGS))

    assert result == []
    mock_generate.assert_not_awaited()


def test_diagnose_incidents_uses_ollama_response():
    with patch(
        "app.services.incident_diagnoser.generate_response",
        new_callable=AsyncMock
    ) as mock_generate:
        mock_generate.return_value = json.dumps(VALID_RESPONSE)

        result = asyncio.run(diagnose_incidents(INCIDENTS, LOGS))

    assert result == VALID_RESPONSE["diagnoses"]
    mock_generate.assert_awaited_once()

    messages = mock_generate.await_args.args[0]

    assert messages[0]["role"] == "system"
    assert messages[1]["role"] == "user"

    supplied_context = json.loads(messages[1]["content"])

    assert supplied_context["incidents"][0]["incidentId"] == "INC-001"
