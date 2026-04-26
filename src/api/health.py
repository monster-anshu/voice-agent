from fastapi import APIRouter, status


router = APIRouter()


@router.get(
    "/api/v1/voice-agent/health", status_code=status.HTTP_200_OK, tags=["health"]
)
def health():
    return {"status": "ok"}
