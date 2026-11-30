from fastapi import APIRouter

from app.models.log import LogAnalysisRequest
from app.services.log_analyzer import analyze_logs

router = APIRouter(prefix="/api/v1", tags=["Analysis"])


@router.post("/analyze")
async def analyze_log_batch(request: LogAnalysisRequest):
    analysis = analyze_logs(request.logs)

    return {
        "success": True,
        "message": "Log analysis completed successfully",
        "data": analysis
    }
