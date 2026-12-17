from fastapi import APIRouter, HTTPException, status

from apps.fbx_api.schemas import CustomTokenRequest, CustomTokenResponse
from fbx_platform.auth import create_custom_token_from_id_token

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/custom-token", response_model=CustomTokenResponse)
def exchange_id_token_for_custom_token(body: CustomTokenRequest) -> CustomTokenResponse:
    """Exchange a short-lived Firebase ID token (from Next.js) for a custom token (Flutter web)."""
    try:
        custom_token = create_custom_token_from_id_token(body.id_token)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Could not mint custom token: {exc}",
        ) from exc
    return CustomTokenResponse(custom_token=custom_token)
