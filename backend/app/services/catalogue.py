from dataclasses import dataclass

from supabase import Client

from app.schemas.product import FilterOptions, Product, ProductListResponse

PRODUCT_COLUMNS = (
    "id, external_id, source, title, brand, gender, master_category, "
    "sub_category, article_type, base_colour, season, usage, year, "
    "price_inr, image_path, image_url, search_url"
)

FILTER_COLUMNS = "sub_category, article_type, base_colour, gender, usage"


@dataclass(frozen=True)
class ProductFilters:
    sub_category: str | None = None
    article_type: str | None = None
    base_colour: str | None = None
    gender: str | None = None
    usage: str | None = None
    q: str | None = None


def _sanitize_search_term(term: str) -> str:
    """Escape SQL LIKE wildcards so user input is matched literally."""
    return term.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def list_products(
    client: Client,
    filters: ProductFilters,
    limit: int = 24,
    offset: int = 0,
) -> ProductListResponse:
    """Fetch a paginated, filtered slice of active products from Supabase."""
    query = (
        client.table("products")
        .select(PRODUCT_COLUMNS, count="exact")
        .eq("is_active", True)
    )

    if filters.sub_category:
        query = query.eq("sub_category", filters.sub_category)
    if filters.article_type:
        query = query.eq("article_type", filters.article_type)
    if filters.base_colour:
        query = query.eq("base_colour", filters.base_colour)
    if filters.gender:
        query = query.eq("gender", filters.gender)
    if filters.usage:
        query = query.eq("usage", filters.usage)
    if filters.q and filters.q.strip():
        escaped = _sanitize_search_term(filters.q)
        query = query.ilike("title", f"%{escaped}%")

    response = query.order("id").range(offset, offset + limit - 1).execute()
    rows = response.data or []
    items = [Product.model_validate(row) for row in rows]
    total = response.count if response.count is not None else len(items)

    return ProductListResponse(
        items=items,
        total=total,
        limit=limit,
        offset=offset,
    )


def get_product_by_id(client: Client, product_id: int) -> Product | None:
    """Fetch a single active product by primary key, or None if not found."""
    response = (
        client.table("products")
        .select(PRODUCT_COLUMNS)
        .eq("id", product_id)
        .eq("is_active", True)
        .maybe_single()
        .execute()
    )
    if not response or not response.data:
        return None
    return Product.model_validate(response.data)


def get_filter_options(client: Client) -> FilterOptions:
    """Return distinct available filter values from active products.

    Note: Fine for a curated 500–1,000 item MVP catalogue. If the catalogue
    grows past ~10,000 rows, replace with a Postgres SQL DISTINCT RPC function.
    """
    response = (
        client.table("products")
        .select(FILTER_COLUMNS)
        .eq("is_active", True)
        .execute()
    )
    rows = response.data or []

    def unique_sorted(column: str) -> list[str]:
        return sorted({row[column] for row in rows if row.get(column)})

    return FilterOptions(
        sub_categories=unique_sorted("sub_category"),
        article_types=unique_sorted("article_type"),
        base_colours=unique_sorted("base_colour"),
        genders=unique_sorted("gender"),
        usages=unique_sorted("usage"),
    )
