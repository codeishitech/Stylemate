-- =============================================================================
-- Stylemate M5 — pgvector Similarity Search RPC Function
-- =============================================================================
-- How to run:
--   1. Open Supabase Dashboard -> SQL Editor -> New query
--   2. Paste this entire file and click "Run"
--
-- What it does:
--   - Takes a 768-d normalized query embedding (Marqo-FashionSigLIP)
--   - Filters active products by optional gender, sub_category, and colour
--     (colour-family ILIKE match, consistent with /api/products)
--   - Ranks by cosine similarity: 1 - (embedding <=> query_embedding)
--   - Raises hnsw.ef_search locally so filtered queries still return full
--     top-K matches on our 680-item catalogue.
-- =============================================================================

CREATE OR REPLACE FUNCTION public.match_products_siglip(
    query_embedding vector(768),
    match_count integer DEFAULT 12,
    filter_gender text DEFAULT NULL,
    filter_sub_category text DEFAULT NULL,
    filter_base_colour text DEFAULT NULL
)
RETURNS TABLE (
    id bigint,
    external_id text,
    source text,
    title text,
    brand text,
    gender text,
    master_category text,
    sub_category text,
    article_type text,
    base_colour text,
    season text,
    usage text,
    year integer,
    price_inr numeric,
    image_path text,
    image_url text,
    search_url text,
    similarity double precision
)
LANGUAGE plpgsql
SECURITY INVOKER
AS $$
BEGIN
    SET LOCAL hnsw.ef_search = 200;

    RETURN QUERY
    SELECT
        p.id,
        p.external_id,
        p.source,
        p.title,
        p.brand,
        p.gender,
        p.master_category,
        p.sub_category,
        p.article_type,
        p.base_colour,
        p.season,
        p.usage,
        p.year,
        p.price_inr,
        p.image_path,
        p.image_url,
        p.search_url,
        (1 - (e.embedding <=> query_embedding))::double precision AS similarity
    FROM public.product_embeddings_siglip AS e
    INNER JOIN public.products AS p
        ON p.id = e.product_id
    WHERE p.is_active = TRUE
      AND (filter_gender IS NULL OR p.gender = filter_gender)
      AND (filter_sub_category IS NULL OR p.sub_category = filter_sub_category)
      AND (filter_base_colour IS NULL OR p.base_colour ILIKE '%' || filter_base_colour || '%')
    ORDER BY e.embedding <=> query_embedding ASC
    LIMIT GREATEST(1, LEAST(match_count, 50));
END;
$$;

GRANT EXECUTE ON FUNCTION public.match_products_siglip(vector, integer, text, text, text)
    TO anon, authenticated, service_role;
