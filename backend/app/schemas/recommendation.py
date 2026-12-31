from pydantic import BaseModel, Field

from app.schemas.product import Product


class OutfitRecommendationRequest(BaseModel):
    anchor_product_id: int = Field(gt=0)
    limit_per_slot: int = Field(default=6, ge=1, le=12)


class RecommendedItem(BaseModel):
    product: Product
    score: float
    reason: str


class OutfitRecommendationSlot(BaseModel):
    sub_category: str
    items: list[RecommendedItem]


class OutfitRecommendationResponse(BaseModel):
    anchor: Product
    slots: list[OutfitRecommendationSlot]
