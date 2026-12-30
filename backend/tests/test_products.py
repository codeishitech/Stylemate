from unittest.mock import MagicMock

from fastapi.testclient import TestClient

from app.api.products import _db_dependency
from app.core.supabase_client import SupabaseConfigError
from main import app

SAMPLE_ROW = {
    "id": 1,
    "external_id": "15970",
    "source": "kaggle_myntra",
    "title": "Turtle Check Men Navy Blue Shirt",
    "brand": None,
    "gender": "Men",
    "master_category": "Apparel",
    "sub_category": "Topwear",
    "article_type": "Shirts",
    "base_colour": "Navy Blue",
    "season": "Fall",
    "usage": "Casual",
    "year": 2011,
    "price_inr": None,
    "image_path": "topwear/15970.jpg",
    "image_url": "https://example.supabase.co/storage/v1/object/public/product-images/topwear/15970.jpg",
    "search_url": "https://www.myntra.com/Turtle%20Check%20Men%20Navy%20Blue%20Shirt",
}


def _make_mock_client(data, count=None):
    """Build a chainable mock matching supabase-py's PostgREST query builder."""
    query = MagicMock()
    for method in ("select", "eq", "ilike", "order", "range", "maybe_single"):
        getattr(query, method).return_value = query

    response = MagicMock()
    response.data = data
    response.count = count
    query.execute.return_value = response

    client = MagicMock()
    client.table.return_value = query
    return client, query


def test_list_products_returns_paginated_response():
    mock_client, query = _make_mock_client([SAMPLE_ROW], count=1)
    app.dependency_overrides[_db_dependency] = lambda: mock_client
    try:
        client = TestClient(app)
        res = client.get("/api/products?limit=12&offset=0&base_colour=Navy+Blue&q=Shirt")
    finally:
        app.dependency_overrides.clear()

    assert res.status_code == 200
    body = res.json()
    assert body["total"] == 1
    assert body["limit"] == 12
    assert body["offset"] == 0
    assert body["items"][0]["external_id"] == "15970"
    query.eq.assert_any_call("base_colour", "Navy Blue")
    query.ilike.assert_called_once_with("title", "%Shirt%")
    query.range.assert_called_once_with(0, 11)


def test_list_products_escapes_sql_wildcards():
    mock_client, query = _make_mock_client([], count=0)
    app.dependency_overrides[_db_dependency] = lambda: mock_client
    try:
        client = TestClient(app)
        res = client.get("/api/products?q=100%25_cotton")
    finally:
        app.dependency_overrides.clear()

    assert res.status_code == 200
    query.ilike.assert_called_once_with("title", "%100\\%\\_cotton%")


def test_list_products_rejects_invalid_limit():
    mock_client, _ = _make_mock_client([], count=0)
    app.dependency_overrides[_db_dependency] = lambda: mock_client
    try:
        client = TestClient(app)
        res = client.get("/api/products?limit=500")
    finally:
        app.dependency_overrides.clear()

    assert res.status_code == 422


def test_read_filter_options_returns_sorted_unique_values():
    rows = [
        {"sub_category": "Topwear", "article_type": "Shirts", "base_colour": "White", "gender": "Men", "usage": "Casual"},
        {"sub_category": "Shoes", "article_type": "Casual Shoes", "base_colour": "Black", "gender": "Women", "usage": "Casual"},
        {"sub_category": "Topwear", "article_type": "Tshirts", "base_colour": "Black", "gender": "Men", "usage": None},
    ]
    mock_client, _ = _make_mock_client(rows)
    app.dependency_overrides[_db_dependency] = lambda: mock_client
    try:
        client = TestClient(app)
        res = client.get("/api/products/filters")
    finally:
        app.dependency_overrides.clear()

    assert res.status_code == 200
    assert res.json() == {
        "sub_categories": ["Shoes", "Topwear"],
        "article_types": ["Casual Shoes", "Shirts", "Tshirts"],
        "base_colours": ["Black", "White"],
        "genders": ["Men", "Women"],
        "usages": ["Casual"],
    }


def test_read_product_by_id_found():
    mock_client, _ = _make_mock_client(SAMPLE_ROW)
    app.dependency_overrides[_db_dependency] = lambda: mock_client
    try:
        client = TestClient(app)
        res = client.get("/api/products/1")
    finally:
        app.dependency_overrides.clear()

    assert res.status_code == 200
    assert res.json()["title"] == SAMPLE_ROW["title"]


def test_read_product_by_id_not_found():
    mock_client, _ = _make_mock_client(None)
    app.dependency_overrides[_db_dependency] = lambda: mock_client
    try:
        client = TestClient(app)
        res = client.get("/api/products/99999")
    finally:
        app.dependency_overrides.clear()

    assert res.status_code == 404


def test_products_returns_503_when_supabase_not_configured(monkeypatch):
    def raise_missing():
        raise SupabaseConfigError("SUPABASE_URL and SUPABASE_ANON_KEY must be set.")

    monkeypatch.setattr("app.api.products.get_supabase_client", raise_missing)
    client = TestClient(app)
    res = client.get("/api/products")
    assert res.status_code == 503
