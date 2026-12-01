from collections import Counter

from app.models.log import LogEntry


def analyze_logs(logs: list[LogEntry]) -> dict:
    """Analyze a batch of application logs and return summary statistics."""

    total_logs = len(logs)

    # Count logs by severity.
    severity_counts = Counter(
        log.level for log in logs
    )

    # Count logs by service.
    service_counts = Counter(
        log.service for log in logs
    )

    # Count occurrences of each event.
    event_counts = Counter(
        log.event for log in logs
    )

    # Collect warnings and errors.
    issues = [
        {
            "level": log.level,
            "service": log.service,
            "event": log.event,
            "message": log.message,
            "timestamp": log.timestamp,
            "requestId": log.requestId
        }
        for log in logs
        if log.level in ("WARN", "ERROR")
    ]

    return {
        "totalLogs": total_logs,
        "severity": {
            "INFO": severity_counts.get("INFO", 0),
            "WARN": severity_counts.get("WARN", 0),
            "ERROR": severity_counts.get("ERROR", 0)
        },
        "services": dict(service_counts),
        "events": dict(event_counts),
        "issues": issues
    }
