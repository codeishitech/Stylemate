from unittest.mock import MagicMock

from fastapi.testclient import TestClient

from app.api.recommendations import _db_dependency
from app.schemas.product import Product
from app.services.recommendation import score_candidate
from main import app


def _make_product(
    pid: int,
    sub_category: str,
    base_colour: str,
    gender: str = "Men",
    usage: str = "Casual",
) -> Product:
    return Product(
        id=pid,
        external_id=str(pid),
        source="kaggle_myntra",
        title=f"Item {pid}",
        gender=gender,
        sub_category=sub_category,
        article_type=sub_category,
        base_colour=base_colour,
        usage=usage,
        image_url=f"https://example.com/{pid}.jpg",
    )


def test_score_candidate_prefers_neutral_and_matching_usage():
    anchor = _make_product(1, "Topwear", "Blue", gender="Men", usage="Casual")
    good = _make_product(2, "Bottomwear", "Black", gender="Men", usage="Casual")
    weak = _make_product(3, "Bottomwear", "Orange", gender="Unisex", usage="Formal")

    good_score, good_reason = score_candidate(anchor, good)
    weak_score, _ = score_candidate(anchor, weak)

    assert good_score > weak_score
    assert "Neutral pairing" in good_reason
    assert "Casual match" in good_reason


def test_outfit_recommendation_endpoint_returns_ranked_slots():
    anchor_row = _make_product(1, "Topwear", "Navy Blue", gender="Women", usage="Casual").model_dump()
    shoes_casual = _make_product(2, "Shoes", "White", gender="Women", usage="Casual").model_dump()
    shoes_formal = _make_product(3, "Shoes", "Green", gender="Unisex", usage="Formal").model_dump()

    anchor_query = MagicMock()
    for m in ("select", "eq", "maybe_single"):
        getattr(anchor_query, m).return_value = anchor_query
    anchor_res = MagicMock()
    anchor_res.data = anchor_row
    anchor_query.execute.return_value = anchor_res

    slot_query = MagicMock()
    for m in ("select", "eq", "neq", "in_", "limit"):
        getattr(slot_query, m).return_value = slot_query
    slot_res = MagicMock()
    slot_res.data = [shoes_formal, shoes_casual]
    slot_query.execute.return_value = slot_res

    client_mock = MagicMock()
    client_mock.table.side_effect = [anchor_query, slot_query, slot_query, slot_query]

    app.dependency_overrides[_db_dependency] = lambda: client_mock
    try:
        client = TestClient(app)
        res = client.post(
            "/api/recommendations/outfit",
            json={"anchor_product_id": 1, "limit_per_slot": 4},
        )
    finally:
        app.dependency_overrides.clear()

    assert res.status_code == 200
    body = res.json()
    assert body["anchor"]["id"] == 1
    assert [slot["sub_category"] for slot in body["slots"]] == ["Bottomwear", "Shoes", "Bags"]
    # Higher-scoring white casual shoe ranks ahead of green formal shoe
    assert body["slots"][0]["items"][0]["product"]["id"] == 2


def test_outfit_recommendation_returns_404_for_missing_anchor():
    anchor_query = MagicMock()
    for m in ("select", "eq", "maybe_single"):
        getattr(anchor_query, m).return_value = anchor_query
    anchor_res = MagicMock()
    anchor_res.data = None
    anchor_query.execute.return_value = anchor_res

    client_mock = MagicMock()
    client_mock.table.return_value = anchor_query

    app.dependency_overrides[_db_dependency] = lambda: client_mock
    try:
        client = TestClient(app)
        res = client.post("/api/recommendations/outfit", json={"anchor_product_id": 99999})
    finally:
        app.dependency_overrides.clear()

    assert res.status_code == 404
