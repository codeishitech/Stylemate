from pydantic import BaseModel

from app.schemas.product import Product


class SearchMatch(Product):
    """Product record augmented with cosine similarity score [0, 1]."""

    similarity: float


class VisualSearchResponse(BaseModel):
    items: list[SearchMatch]
    model: str
    encode_ms: float
    db_ms: float


class OutfitSearchSlot(BaseModel):
    sub_category: str
    label: str
    items: list[SearchMatch]


class OutfitSearchResponse(BaseModel):
    slots: list[OutfitSearchSlot]
    model: str
    encode_ms: float
    db_ms: float
