from pydantic import BaseModel, ConfigDict


class Product(BaseModel):
    """Public product representation returned by catalogue endpoints."""

    model_config = ConfigDict(extra="ignore")

    id: int
    external_id: str
    source: str
    title: str
    brand: str | None = None
    gender: str | None = None
    master_category: str | None = None
    sub_category: str | None = None
    article_type: str | None = None
    base_colour: str | None = None
    season: str | None = None
    usage: str | None = None
    year: int | None = None
    price_inr: float | None = None
    image_path: str | None = None
    image_url: str
    search_url: str | None = None


class ProductListResponse(BaseModel):
    items: list[Product]
    total: int
    limit: int
    offset: int


class FilterOptions(BaseModel):
    sub_categories: list[str]
    article_types: list[str]
    base_colours: list[str]
    genders: list[str]
    usages: list[str]
