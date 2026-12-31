from supabase import Client

from app.schemas.product import Product
from app.schemas.recommendation import (
    OutfitRecommendationResponse,
    OutfitRecommendationSlot,
    RecommendedItem,
)
from app.services.catalogue import PRODUCT_COLUMNS, get_product_by_id

# Complementary wardrobe slots for any anchor sub_category
SLOT_TEMPLATES: dict[str, list[str]] = {
    "Topwear": ["Bottomwear", "Shoes", "Bags"],
    "Bottomwear": ["Topwear", "Shoes", "Bags"],
    "Dress": ["Shoes", "Bags"],
    "Shoes": ["Topwear", "Bottomwear", "Bags"],
    "Flip Flops": ["Topwear", "Bottomwear", "Bags"],
    "Sandal": ["Topwear", "Bottomwear", "Bags"],
    "Bags": ["Topwear", "Bottomwear", "Shoes"],
}
DEFAULT_SLOTS: list[str] = ["Topwear", "Bottomwear", "Shoes"]

NEUTRAL_COLOURS = {
    "black",
    "white",
    "off white",
    "navy blue",
    "grey",
    "grey melange",
    "charcoal",
    "beige",
    "cream",
    "brown",
    "khaki",
    "tan",
    "silver",
}

COMPLEMENTARY_COLOURS: dict[str, set[str]] = {
    "blue": {"white", "black", "beige", "khaki", "grey", "brown", "navy blue"},
    "navy blue": {"white", "beige", "khaki", "grey", "pink", "olive", "brown"},
    "red": {"black", "white", "navy blue", "blue", "grey", "beige"},
    "pink": {"white", "navy blue", "grey", "black", "beige", "blue"},
    "green": {"white", "black", "beige", "khaki", "brown", "navy blue"},
    "olive": {"black", "white", "beige", "khaki", "brown", "navy blue"},
    "yellow": {"navy blue", "blue", "black", "white", "grey"},
    "purple": {"black", "white", "grey", "beige"},
    "maroon": {"beige", "black", "white", "navy blue", "khaki"},
    "orange": {"navy blue", "black", "white", "beige", "blue"},
}


def _compatible_genders(anchor_gender: str | None) -> list[str]:
    if anchor_gender == "Men":
        return ["Men", "Unisex"]
    if anchor_gender == "Women":
        return ["Women", "Unisex"]
    return ["Men", "Women", "Unisex"]


def score_candidate(anchor: Product, candidate: Product) -> tuple[float, str]:
    """Score how well a candidate item pairs with the anchor garment [0, 1]."""
    score = 0.35
    reasons: list[str] = []

    a_col = (anchor.base_colour or "").strip().lower()
    c_col = (candidate.base_colour or "").strip().lower()

    if a_col and c_col:
        if c_col in NEUTRAL_COLOURS or a_col in NEUTRAL_COLOURS:
            score += 0.25
            reasons.append("Neutral pairing")
        elif c_col == a_col:
            score += 0.20
            reasons.append("Tonal match")
        elif c_col in COMPLEMENTARY_COLOURS.get(a_col, set()):
            score += 0.25
            reasons.append("Complementary colour")
        else:
            score += 0.05

    if anchor.usage and candidate.usage:
        if anchor.usage.lower() == candidate.usage.lower():
            score += 0.25
            reasons.append(f"{candidate.usage} match")
        elif "casual" in (anchor.usage.lower(), candidate.usage.lower()):
            score += 0.10

    if anchor.gender and candidate.gender:
        if anchor.gender == candidate.gender:
            score += 0.10
        elif candidate.gender == "Unisex":
            score += 0.07

    if anchor.season and candidate.season and anchor.season == candidate.season:
        score += 0.05

    reason = " · ".join(reasons) if reasons else "Category complement"
    return round(min(score, 0.99), 3), reason


def recommend_outfit(
    client: Client,
    anchor_product_id: int,
    limit_per_slot: int = 6,
) -> OutfitRecommendationResponse | None:
    """Two-stage recommendation: fetch compatible candidates -> rank per slot."""
    anchor = get_product_by_id(client, anchor_product_id)
    if anchor is None:
        return None

    target_slots = SLOT_TEMPLATES.get(anchor.sub_category or "", DEFAULT_SLOTS)
    allowed_genders = _compatible_genders(anchor.gender)

    slots: list[OutfitRecommendationSlot] = []
    for slot_cat in target_slots:
        query = (
            client.table("products")
            .select(PRODUCT_COLUMNS)
            .eq("is_active", True)
            .eq("sub_category", slot_cat)
            .neq("id", anchor.id)
            .in_("gender", allowed_genders)
            .limit(40)
        )
        rows = query.execute().data or []
        candidates = [Product.model_validate(row) for row in rows]

        scored: list[RecommendedItem] = []
        for cand in candidates:
            s, reason = score_candidate(anchor, cand)
            scored.append(RecommendedItem(product=cand, score=s, reason=reason))

        scored.sort(key=lambda item: (-item.score, item.product.id))
        slots.append(
            OutfitRecommendationSlot(
                sub_category=slot_cat,
                items=scored[:limit_per_slot],
            )
        )

    return OutfitRecommendationResponse(anchor=anchor, slots=slots)
