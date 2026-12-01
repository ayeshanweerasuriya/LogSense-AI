
SEVERITY_RANK = {
    "LOW": 1,
    "MEDIUM": 2,
    "HIGH": 3,
    "CRITICAL": 4
}


def get_affected_services(anomaly: dict) -> set[str]:
    """Extract affected services from an anomaly."""

    services = set()

    if anomaly.get("service"):
        services.add(anomaly["service"])

    services.update(anomaly.get("services", []))

    return services


def correlate_incidents(anomalies: list[dict]) -> list[dict]:
    """Group anomalies affecting common services into incidents."""

    if not anomalies:
        return []

    # Each anomaly initially belongs to its own group.
    parents = list(range(len(anomalies)))

    def find(index: int) -> int:
        if parents[index] != index:
            parents[index] = find(parents[index])

        return parents[index]

    def union(first: int, second: int) -> None:
        first_root = find(first)
        second_root = find(second)

        if first_root != second_root:
            parents[second_root] = first_root

    # Connect anomalies that share affected services.
    for first in range(len(anomalies)):
        first_services = get_affected_services(anomalies[first])

        for second in range(first + 1, len(anomalies)):
            second_services = get_affected_services(anomalies[second])

            if first_services.intersection(second_services):
                union(first, second)

    # Collect anomalies into their connected groups.
    groups = {}

    for index, anomaly in enumerate(anomalies):
        root = find(index)
        groups.setdefault(root, []).append(anomaly)

    incidents = []

    for incident_number, grouped_anomalies in enumerate(
        groups.values(),
        start=1
    ):
        affected_services = sorted({
            service
            for anomaly in grouped_anomalies
            for service in get_affected_services(anomaly)
        })

        severity = max(
            (
                anomaly["severity"]
                for anomaly in grouped_anomalies
            ),
            key=lambda value: SEVERITY_RANK[value]
        )

        incidents.append({
            "incidentId": f"INC-{incident_number:03d}",
            "severity": severity,
            "affectedServices": affected_services,
            "anomalyCount": len(grouped_anomalies),
            "anomalies": grouped_anomalies
        })

    return incidents
