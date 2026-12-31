from dataclasses import dataclass
import re

from supabase import Client

from app.schemas.product import FilterOptions, Product, ProductListResponse

PRODUCT_COLUMNS = (
    "id, external_id, source, title, brand, gender, master_category, "
    "sub_category, article_type, base_colour, season, usage, year, "
    "price_inr, image_path, image_url, search_url"
)

FILTER_COLUMNS = "sub_category, article_type, base_colour, gender, usage"
SEARCHABLE_COLUMNS = ("title", "article_type", "sub_category", "base_colour")
MAX_SEARCH_TOKENS = 5

# Common fashion spelling variants so "tshirt" matches "T-shirt", "T-Shirts", "Tshirts", etc.
_TOKEN_VARIANTS: dict[str, tuple[str, ...]] = {
    "tshirt": ("tshirt", "t-shirt", "t shirt"),
    "tshirts": ("tshirt", "t-shirt", "t shirt"),
    "t-shirt": ("tshirt", "t-shirt", "t shirt"),
    "t-shirts": ("tshirt", "t-shirt", "t shirt"),
    "sweatshirt": ("sweatshirt", "sweat shirt", "sweat-shirt"),
    "sweatshirts": ("sweatshirt", "sweat shirt", "sweat-shirt"),
    "flipflop": ("flipflop", "flip flop", "flip-flop"),
    "flipflops": ("flipflop", "flip flop", "flip-flop"),
    "trackpant": ("trackpant", "track pant", "track-pant"),
    "trackpants": ("trackpant", "track pant", "track-pant"),
}


@dataclass(frozen=True)
class ProductFilters:
    sub_category: str | None = None
    article_type: str | None = None
    base_colour: str | None = None
    gender: str | None = None
    usage: str | None = None
    q: str | None = None


def _sanitize_filter_value(term: str) -> str:
    """Strip PostgREST logical-filter syntax chars and escape SQL LIKE wildcards."""
    # PostgREST `.or_(...)` treats `,`, `(`, `)`, and quotes as syntax delimiters.
    cleaned = re.sub(r'[,()"\']+', " ", term).strip()
    return cleaned.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _expand_search_token(raw_token: str) -> list[str]:
    """Expand a single query word into safe spelling variants."""
    token = raw_token.lower()
    if token in _TOKEN_VARIANTS:
        return list(_TOKEN_VARIANTS[token])

    variants = [token]
    if "-" in token:
        variants.append(token.replace("-", ""))
        variants.append(token.replace("-", " "))
    # Simple plural fallback ("shirts" -> "shirt", "shoes" -> "shoe")
    if len(token) > 3 and token.endswith("s") and not token.endswith("ss"):
        variants.append(token[:-1])

    # Deduplicate while preserving order
    return list(dict.fromkeys(v for v in variants if v))


def _build_token_or_clause(token: str) -> str | None:
    """Build a PostgREST OR filter matching a token across key searchable columns."""
    variants = _expand_search_token(token)
    clauses: list[str] = []
    for variant in variants:
        safe = _sanitize_filter_value(variant)
        if not safe:
            continue
        for column in SEARCHABLE_COLUMNS:
            clauses.append(f"{column}.ilike.%{safe}%")
    return ",".join(clauses) if clauses else None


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
        # Colour-family matching: selecting "Blue" also matches "Navy Blue", "Royal Blue", etc.
        safe_colour = _sanitize_filter_value(filters.base_colour)
        if safe_colour:
            query = query.ilike("base_colour", f"%{safe_colour}%")
    if filters.gender:
        query = query.eq("gender", filters.gender)
    if filters.usage:
        query = query.eq("usage", filters.usage)
    if filters.q and filters.q.strip():
        tokens = filters.q.strip().split()[:MAX_SEARCH_TOKENS]
        for token in tokens:
            or_clause = _build_token_or_clause(token)
            if or_clause:
                # Multiple `.or_()` calls are AND-ed together by PostgREST.
                query = query.or_(or_clause)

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
