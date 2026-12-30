import type {
  FilterOptions,
  ProductListResponse,
  ProductQuery,
} from "../types/product";

export interface HealthResponse {
  status: string;
}

const API_BASE_URL = (import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000").replace(/\/+$/, "");

async function fetchJson<T>(path: string, timeoutMs = 10_000): Promise<T> {
  const controller = new AbortController();
  const timeoutId = window.setTimeout(() => controller.abort(), timeoutMs);

  try {
    const response = await fetch(`${API_BASE_URL}${path}`, {
      method: "GET",
      signal: controller.signal,
    });

    if (!response.ok) {
      let detail = `Backend responded with HTTP ${response.status}`;
      try {
        const body = (await response.json()) as { detail?: unknown };
        if (typeof body.detail === "string" && body.detail.trim()) {
          detail = body.detail;
        }
      } catch {
        // Ignore non-JSON error bodies
      }
      throw new Error(detail);
    }

    return (await response.json()) as T;
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") {
      throw new Error("Request timed out while contacting the backend.");
    }
    throw error instanceof Error
      ? error
      : new Error("Could not connect to backend.");
  } finally {
    window.clearTimeout(timeoutId);
  }
}

export async function checkBackendHealth(): Promise<HealthResponse> {
  const data = await fetchJson<unknown>("/health");
  if (
    typeof data !== "object" ||
    data === null ||
    typeof (data as { status?: unknown }).status !== "string"
  ) {
    throw new Error("Unexpected response format from backend.");
  }
  return { status: (data as { status: string }).status };
}

export async function fetchFilterOptions(): Promise<FilterOptions> {
  return fetchJson<FilterOptions>("/api/products/filters");
}

export async function fetchProducts(query: ProductQuery): Promise<ProductListResponse> {
  const params = new URLSearchParams();

  if (query.sub_category) params.set("sub_category", query.sub_category);
  if (query.article_type) params.set("article_type", query.article_type);
  if (query.base_colour) params.set("base_colour", query.base_colour);
  if (query.gender) params.set("gender", query.gender);
  if (query.usage) params.set("usage", query.usage);
  if (query.q?.trim()) params.set("q", query.q.trim());
  if (query.limit !== undefined) params.set("limit", String(query.limit));
  if (query.offset !== undefined) params.set("offset", String(query.offset));

  const qs = params.toString();
  return fetchJson<ProductListResponse>(`/api/products${qs ? `?${qs}` : ""}`);
}
