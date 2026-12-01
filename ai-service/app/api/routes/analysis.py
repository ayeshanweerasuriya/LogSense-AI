
from fastapi import APIRouter

from app.models.log import LogAnalysisRequest
from app.services.anomaly_detector import detect_anomalies
from app.services.incident_correlator import correlate_incidents
from app.services.log_analyzer import analyze_logs

router = APIRouter(prefix="/api/v1", tags=["Analysis"])


@router.post("/analyze")
async def analyze_log_batch(request: LogAnalysisRequest):
    analysis = analyze_logs(request.logs)

    anomalies = detect_anomalies(request.logs)

    incidents = correlate_incidents(anomalies)

    return {
        "success": True,
        "message": "Log analysis completed successfully",
        "data": {
            **analysis,
            "anomalies": anomalies,
            "anomalyCount": len(anomalies),
            "incidents": incidents,
            "incidentCount": len(incidents)
        }
    }
