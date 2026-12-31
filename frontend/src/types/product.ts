export interface Product {
  id: number;
  external_id: string;
  source: string;
  title: string;
  brand: string | null;
  gender: string | null;
  master_category: string | null;
  sub_category: string | null;
  article_type: string | null;
  base_colour: string | null;
  season: string | null;
  usage: string | null;
  year: number | null;
  price_inr: number | null;
  image_path: string | null;
  image_url: string;
  search_url: string | null;
}

export interface ProductListResponse {
  items: Product[];
  total: number;
  limit: number;
  offset: number;
}

export interface FilterOptions {
  sub_categories: string[];
  article_types: string[];
  base_colours: string[];
  genders: string[];
  usages: string[];
}

export interface ProductQuery {
  sub_category?: string;
  article_type?: string;
  base_colour?: string;
  gender?: string;
  usage?: string;
  q?: string;
  limit?: number;
  offset?: number;
}

export interface SearchMatch extends Product {
  similarity: number;
}

export interface VisualSearchResponse {
  items: SearchMatch[];
  model: string;
  encode_ms: number;
  db_ms: number;
}

export interface OutfitSearchSlot {
  sub_category: string;
  label: string;
  items: SearchMatch[];
}

export interface OutfitSearchResponse {
  slots: OutfitSearchSlot[];
  model: string;
  encode_ms: number;
  db_ms: number;
}

export interface RecommendedItem {
  product: Product;
  score: number;
  reason: string;
}

export interface OutfitRecommendationSlot {
  sub_category: string;
  items: RecommendedItem[];
}

export interface OutfitRecommendationResponse {
  anchor: Product;
  slots: OutfitRecommendationSlot[];
}

export interface SavedLook {
  id: string;
  createdAt: string;
  anchor: Product;
  pieces: { sub_category: string; product: Product; reason: string }[];
}
