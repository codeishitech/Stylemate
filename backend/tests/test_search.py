import io
from unittest.mock import MagicMock

from fastapi.testclient import TestClient
from PIL import Image

from app.api.search import _db_dependency, _encoder_dependency
from app.services.vision import InvalidImageError, preprocess_siglip_image
from main import app


def _make_jpeg_bytes(color=(30, 80, 160)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (100, 100), color=color).save(buf, format="JPEG")
    return buf.getvalue()


def _make_rpc_client(rows):
    rpc_call = MagicMock()
    res = MagicMock()
    res.data = rows
    rpc_call.execute.return_value = res

    client = MagicMock()
    client.rpc.return_value = rpc_call
    return client


def test_preprocess_siglip_image_shape_and_range():
    raw = _make_jpeg_bytes((255, 0, 128))
    tensor = preprocess_siglip_image(raw)
    assert tensor.shape == (1, 3, 224, 224)
    assert str(tensor.dtype) == "float32"
    assert tensor.min() >= -1.01
    assert tensor.max() <= 1.01


def test_preprocess_rejects_corrupt_bytes():
    try:
        preprocess_siglip_image(b"not-an-image")
        assert False, "Expected InvalidImageError"
    except InvalidImageError:
        pass


def test_visual_search_returns_ranked_matches():
    sample_match = {
        "id": 8,
        "external_id": "12345",
        "source": "kaggle_myntra",
        "title": "ADIDAS Originals Men Solid Blue Tshirts",
        "brand": None,
        "gender": "Men",
        "master_category": "Apparel",
        "sub_category": "Topwear",
        "article_type": "Tshirts",
        "base_colour": "Blue",
        "season": "Summer",
        "usage": "Casual",
        "year": 2012,
        "price_inr": None,
        "image_path": "topwear/12345.jpg",
        "image_url": "https://example.supabase.co/storage/v1/object/public/product-images/topwear/12345.jpg",
        "search_url": "https://www.myntra.com/ADIDAS%20Originals%20Men%20Solid%20Blue%20Tshirts",
        "similarity": 0.9123,
    }
    mock_client = _make_rpc_client([sample_match])
    mock_encoder = MagicMock()
    mock_encoder.encode_image_bytes.return_value = [0.01] * 768

    app.dependency_overrides[_db_dependency] = lambda: mock_client
    app.dependency_overrides[_encoder_dependency] = lambda: mock_encoder
    try:
        client = TestClient(app)
        res = client.post(
            "/api/search",
            files={"file": ("query.jpg", _make_jpeg_bytes(), "image/jpeg")},
            data={"gender": "Men", "base_colour": "Blue", "limit": "8"},
        )
    finally:
        app.dependency_overrides.clear()

    assert res.status_code == 200
    body = res.json()
    assert len(body["items"]) == 1
    assert body["items"][0]["similarity"] == 0.9123
    assert "encode_ms" in body and "db_ms" in body

    mock_client.rpc.assert_called_once_with(
        "match_products_siglip",
        {
            "query_embedding": [0.01] * 768,
            "match_count": 8,
            "filter_gender": "Men",
            "filter_sub_category": None,
            "filter_base_colour": "Blue",
        },
    )


def test_visual_search_returns_400_for_invalid_image():
    mock_client = _make_rpc_client([])
    mock_encoder = MagicMock()
    mock_encoder.encode_image_bytes.side_effect = InvalidImageError("Invalid image.")

    app.dependency_overrides[_db_dependency] = lambda: mock_client
    app.dependency_overrides[_encoder_dependency] = lambda: mock_encoder
    try:
        client = TestClient(app)
        res = client.post(
            "/api/search",
            files={"file": ("bad.txt", b"hello", "text/plain")},
        )
    finally:
        app.dependency_overrides.clear()

    assert res.status_code == 400
    mock_client.rpc.assert_not_called()


def test_outfit_component_search_queries_three_slots():
    sample_match = {
        "id": 1,
        "external_id": "101",
        "source": "kaggle_myntra",
        "title": "Sample Topwear",
        "brand": None,
        "gender": "Women",
        "master_category": "Apparel",
        "sub_category": "Topwear",
        "article_type": "Tops",
        "base_colour": "White",
        "season": "Summer",
        "usage": "Casual",
        "year": 2012,
        "price_inr": None,
        "image_path": "topwear/101.jpg",
        "image_url": "https://example.supabase.co/storage/v1/object/public/product-images/topwear/101.jpg",
        "search_url": "https://www.myntra.com/Sample",
        "similarity": 0.85,
    }
    mock_client = _make_rpc_client([sample_match])
    mock_encoder = MagicMock()
    mock_encoder.encode_outfit_regions.return_value = [
        ("Topwear", "Upper Body (Topwear)", [0.01] * 768),
        ("Bottomwear", "Lower Body (Bottomwear)", [0.02] * 768),
        ("Shoes", "Footwear (Shoes)", [0.03] * 768),
    ]

    app.dependency_overrides[_db_dependency] = lambda: mock_client
    app.dependency_overrides[_encoder_dependency] = lambda: mock_encoder
    try:
        client = TestClient(app)
        res = client.post(
            "/api/search/outfit",
            files={"file": ("outfit.jpg", _make_jpeg_bytes(), "image/jpeg")},
            data={"gender": "Women", "limit_per_slot": "4"},
        )
    finally:
        app.dependency_overrides.clear()

    assert res.status_code == 200
    body = res.json()
    assert [slot["sub_category"] for slot in body["slots"]] == [
        "Topwear",
        "Bottomwear",
        "Shoes",
    ]
    assert mock_client.rpc.call_count == 3
