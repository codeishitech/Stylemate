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
