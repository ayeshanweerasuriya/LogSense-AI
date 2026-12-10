
import logging

from fastapi import APIRouter

from app.models.log import LogAnalysisRequest
from app.services.anomaly_detector import detect_anomalies
from app.services.incident_correlator import correlate_incidents
from app.services.incident_diagnoser import diagnose_incidents
from app.services.log_analyzer import analyze_logs
from app.services.ollama_client import OllamaClientError

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["Analysis"])


@router.post("/analyze")
async def analyze_log_batch(request: LogAnalysisRequest):
    analysis = analyze_logs(request.logs)

    anomalies = detect_anomalies(request.logs)

    incidents = correlate_incidents(anomalies)

    diagnoses = []
    diagnosis_status = "not_required"

    if incidents:
        try:
            diagnoses = await diagnose_incidents(incidents, request.logs)
            diagnosis_status = "completed"

        except (OllamaClientError, ValueError):
            logger.exception("AI incident diagnosis failed")
            diagnosis_status = "unavailable"

    return {
        "success": True,
        "message": "Log analysis completed successfully",
        "data": {
            **analysis,
            "anomalies": anomalies,
            "anomalyCount": len(anomalies),
            "incidents": incidents,
            "incidentCount": len(incidents),
            "diagnoses": diagnoses,
            "diagnosisStatus": diagnosis_status
        }
    }
