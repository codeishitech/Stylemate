from fastapi import APIRouter, Depends, HTTPException
from supabase import Client

from app.core.supabase_client import SupabaseConfigError, get_supabase_client
from app.schemas.recommendation import (
    OutfitRecommendationRequest,
    OutfitRecommendationResponse,
)
from app.services.recommendation import recommend_outfit

router = APIRouter(prefix="/api/recommendations", tags=["recommendations"])


def _db_dependency() -> Client:
    try:
        return get_supabase_client()
    except SupabaseConfigError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/outfit", response_model=OutfitRecommendationResponse)
def get_outfit_recommendations(
    payload: OutfitRecommendationRequest,
    client: Client = Depends(_db_dependency),
) -> OutfitRecommendationResponse:
    result = recommend_outfit(
        client=client,
        anchor_product_id=payload.anchor_product_id,
        limit_per_slot=payload.limit_per_slot,
    )
    if result is None:
        raise HTTPException(status_code=404, detail="Anchor product not found.")
    return result
