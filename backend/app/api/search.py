import time

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from supabase import Client

from app.core.config import get_settings
from app.core.supabase_client import SupabaseConfigError, get_supabase_client
from app.schemas.search import (
    OutfitSearchResponse,
    OutfitSearchSlot,
    SearchMatch,
    VisualSearchResponse,
)
from app.services.vision import InvalidImageError, SigLIPOnnxEncoder, get_vision_encoder

router = APIRouter(prefix="/api/search", tags=["search"])


def _db_dependency() -> Client:
    try:
        return get_supabase_client()
    except SupabaseConfigError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


def _encoder_dependency() -> SigLIPOnnxEncoder:
    return get_vision_encoder()


@router.post("", response_model=VisualSearchResponse)
async def visual_search(
    file: UploadFile = File(...),
    gender: str | None = Form(default=None),
    sub_category: str | None = Form(default=None),
    base_colour: str | None = Form(default=None),
    limit: int = Form(default=12, ge=1, le=24),
    client: Client = Depends(_db_dependency),
    encoder: SigLIPOnnxEncoder = Depends(_encoder_dependency),
) -> VisualSearchResponse:
    """Encode an uploaded fashion image and retrieve top-K visually similar products."""
    image_bytes = await file.read()

    t0 = time.perf_counter()
    try:
        embedding = encoder.encode_image_bytes(image_bytes)
    except InvalidImageError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    encode_ms = round((time.perf_counter() - t0) * 1000, 1)

    t1 = time.perf_counter()
    rpc_params = {
        "query_embedding": embedding,
        "match_count": limit,
        "filter_gender": gender.strip() if gender and gender.strip() else None,
        "filter_sub_category": (
            sub_category.strip() if sub_category and sub_category.strip() else None
        ),
        "filter_base_colour": (
            base_colour.strip() if base_colour and base_colour.strip() else None
        ),
    }
    response = client.rpc("match_products_siglip", rpc_params).execute()
    db_ms = round((time.perf_counter() - t1) * 1000, 1)

    rows = response.data or []
    items = [SearchMatch.model_validate(row) for row in rows]
    settings = get_settings()

    return VisualSearchResponse(
        items=items,
        model=f"{settings.active_model_name} (ONNX INT8)",
        encode_ms=encode_ms,
        db_ms=db_ms,
    )


@router.post("/outfit", response_model=OutfitSearchResponse)
async def outfit_component_search(
    file: UploadFile = File(...),
    gender: str | None = Form(default=None),
    limit_per_slot: int = Form(default=6, ge=1, le=12),
    client: Client = Depends(_db_dependency),
    encoder: SigLIPOnnxEncoder = Depends(_encoder_dependency),
) -> OutfitSearchResponse:
    """Crop a full-outfit photo into Upper/Lower/Footwear slots and shop each piece."""
    image_bytes = await file.read()

    t0 = time.perf_counter()
    try:
        region_embeddings = encoder.encode_outfit_regions(image_bytes)
    except InvalidImageError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    encode_ms = round((time.perf_counter() - t0) * 1000, 1)

    clean_gender = gender.strip() if gender and gender.strip() else None
    slots: list[OutfitSearchSlot] = []

    t1 = time.perf_counter()
    for sub_category, label, embedding in region_embeddings:
        rpc_params = {
            "query_embedding": embedding,
            "match_count": limit_per_slot,
            "filter_gender": clean_gender,
            "filter_sub_category": sub_category,
            "filter_base_colour": None,
        }
        response = client.rpc("match_products_siglip", rpc_params).execute()
        rows = response.data or []
        slots.append(
            OutfitSearchSlot(
                sub_category=sub_category,
                label=label,
                items=[SearchMatch.model_validate(row) for row in rows],
            )
        )
    db_ms = round((time.perf_counter() - t1) * 1000, 1)

    settings = get_settings()
    return OutfitSearchResponse(
        slots=slots,
        model=f"{settings.active_model_name} (ONNX INT8)",
        encode_ms=encode_ms,
        db_ms=db_ms,
    )
