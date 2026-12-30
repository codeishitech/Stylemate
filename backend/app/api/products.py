from fastapi import APIRouter, Depends, HTTPException, Query
from supabase import Client

from app.core.supabase_client import SupabaseConfigError, get_supabase_client
from app.schemas.product import FilterOptions, Product, ProductListResponse
from app.services.catalogue import (
    ProductFilters,
    get_filter_options,
    get_product_by_id,
    list_products,
)

router = APIRouter(prefix="/api/products", tags=["products"])


def _db_dependency() -> Client:
    try:
        return get_supabase_client()
    except SupabaseConfigError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


# IMPORTANT: Declare static path "/filters" BEFORE "/{product_id}" so FastAPI
# does not try to parse "filters" as an integer ID (which would return 422).
@router.get("/filters", response_model=FilterOptions)
def read_filter_options(client: Client = Depends(_db_dependency)) -> FilterOptions:
    return get_filter_options(client)


@router.get("", response_model=ProductListResponse)
def read_products(
    sub_category: str | None = Query(default=None, max_length=60),
    article_type: str | None = Query(default=None, max_length=60),
    base_colour: str | None = Query(default=None, max_length=40),
    gender: str | None = Query(default=None, max_length=30),
    usage: str | None = Query(default=None, max_length=40),
    q: str | None = Query(default=None, max_length=100),
    limit: int = Query(default=24, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    client: Client = Depends(_db_dependency),
) -> ProductListResponse:
    filters = ProductFilters(
        sub_category=sub_category,
        article_type=article_type,
        base_colour=base_colour,
        gender=gender,
        usage=usage,
        q=q,
    )
    return list_products(client=client, filters=filters, limit=limit, offset=offset)


@router.get("/{product_id}", response_model=Product)
def read_product(
    product_id: int,
    client: Client = Depends(_db_dependency),
) -> Product:
    product = get_product_by_id(client=client, product_id=product_id)
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found.")
    return product
