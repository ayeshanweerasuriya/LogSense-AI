
from collections import Counter

from app.models.log import LogEntry


def detect_anomalies(logs: list[LogEntry]) -> list[dict]:
    """Detect suspicious patterns in a batch of application logs."""

    anomalies = []

    # Group logs by service.
    service_logs = {}

    for log in logs:
        service_logs.setdefault(log.service, []).append(log)

    # Rule 1: Detect error spikes within individual services.
    for service, entries in service_logs.items():
        error_logs = [
            log for log in entries
            if log.level == "ERROR"
        ]

        if len(error_logs) >= 3:
            anomalies.append({
                "type": "ERROR_SPIKE",
                "severity": "HIGH",
                "service": service,
                "count": len(error_logs),
                "description": (
                    f"{len(error_logs)} errors detected "
                    f"for service '{service}'"
                )
            })

    # Rule 2: Detect repeated occurrences of the same error event.
    error_events = Counter(
        (log.service, log.event)
        for log in logs
        if log.level == "ERROR"
    )

    for (service, event), count in error_events.items():
        if count >= 3:
            anomalies.append({
                "type": "REPEATED_FAILURE",
                "severity": "HIGH",
                "service": service,
                "event": event,
                "count": count,
                "description": (
                    f"Event '{event}' occurred {count} times "
                    f"as an error in service '{service}'"
                )
            })

    # Rule 3: Detect slow requests.
    for log in logs:
        if log.durationMs is not None and log.durationMs > 2000:
            anomalies.append({
                "type": "SLOW_REQUEST",
                "severity": "MEDIUM",
                "service": log.service,
                "event": log.event,
                "durationMs": log.durationMs,
                "requestId": log.requestId,
                "description": (
                    f"Request duration of {log.durationMs} ms "
                    f"exceeded the 2000 ms threshold"
                )
            })

    # Rule 4: Detect repeated database connection failures.
    database_failures = [
        log for log in logs
        if log.level == "ERROR"
        and "DATABASE_CONNECTION_FAILED" in log.event
    ]

    if len(database_failures) >= 2:
        anomalies.append({
            "type": "DATABASE_CONNECTION_FAILURES",
            "severity": "CRITICAL",
            "count": len(database_failures),
            "services": sorted({
                log.service for log in database_failures
            }),
            "description": (
                f"{len(database_failures)} database connection "
                "failures detected"
            )
        })

    return anomalies
