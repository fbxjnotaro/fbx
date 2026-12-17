from fastapi import APIRouter

from apps.fbx_api.schemas import LanguageResponse
from fbx_platform.locales import LANGUAGE_CATALOG

router = APIRouter(prefix="/i18n", tags=["i18n"])


@router.get("/languages", response_model=list[LanguageResponse])
def list_languages() -> list[LanguageResponse]:
    return [LanguageResponse(**entry) for entry in LANGUAGE_CATALOG]
