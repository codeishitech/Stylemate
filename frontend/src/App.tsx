import { useEffect, useState } from "react";
import FilterBar from "./components/FilterBar";
import OutfitBuilder from "./components/OutfitBuilder";
import ProductCard from "./components/ProductCard";
import ShopTheLook from "./components/ShopTheLook";
import {
  checkBackendHealth,
  fetchFilterOptions,
  fetchProducts,
} from "./services/api";
import type { FilterOptions, Product, ProductQuery } from "./types/product";

type View = "home" | "discover" | "shop" | "wardrobe";

type ConnectionState =
  | { kind: "idle"; message: string }
  | { kind: "loading"; message: string }
  | { kind: "connected"; message: string }
  | { kind: "error"; message: string };

const PAGE_SIZE = 24;

export default function App() {
  const [view, setView] = useState<View>("home");
  const [connection, setConnection] = useState<ConnectionState>({
    kind: "idle",
    message: "Backend not checked yet.",
  });

  const [filterOptions, setFilterOptions] = useState<FilterOptions | null>(null);
  const [searchInput, setSearchInput] = useState("");
  const [filters, setFilters] = useState<ProductQuery>({
    limit: PAGE_SIZE,
    offset: 0,
  });
  const [products, setProducts] = useState<Product[]>([]);
  const [total, setTotal] = useState(0);
  const [catalogLoading, setCatalogLoading] = useState(false);
  const [catalogError, setCatalogError] = useState<string | null>(null);
  const [styleAnchor, setStyleAnchor] = useState<Product | null>(null);

  function openOutfitBuilder(product: Product) {
    setStyleAnchor(product);
    setView("wardrobe");
  }

  // Debounce search typing by 250ms so typing "tshirt" triggers 1 request instead of 6.
  useEffect(() => {
    const timer = window.setTimeout(() => {
      const normalized = searchInput.trim() || undefined;
      setFilters((prev) =>
        prev.q === normalized ? prev : { ...prev, q: normalized, offset: 0 }
      );
    }, 250);
    return () => window.clearTimeout(timer);
  }, [searchInput]);

  async function handleCheckBackend() {
    setConnection({ kind: "loading", message: "Checking backend connection..." });

    try {
      const result = await checkBackendHealth();
      setConnection({
        kind: "connected",
        message: `Backend connected: ${result.status}`,
      });
    } catch (error) {
      const message =
        error instanceof Error ? error.message : "Could not connect to backend.";
      setConnection({ kind: "error", message });
    }
  }

  useEffect(() => {
    if (view === "home" || filterOptions !== null) return;

    let cancelled = false;
    fetchFilterOptions()
      .then((opts) => {
        if (!cancelled) setFilterOptions(opts);
      })
      .catch(() => {
        // Error surface is handled by the active view's fetch state
      });

    return () => {
      cancelled = true;
    };
  }, [view, filterOptions]);

  useEffect(() => {
    if (view !== "discover") return;

    let cancelled = false;
    setCatalogLoading(true);
    setCatalogError(null);

    fetchProducts(filters)
      .then((res) => {
        if (!cancelled) {
          setProducts(res.items);
          setTotal(res.total);
        }
      })
      .catch((error) => {
        if (!cancelled) {
          setCatalogError(
            error instanceof Error ? error.message : "Could not load catalogue."
          );
          setProducts([]);
          setTotal(0);
        }
      })
      .finally(() => {
        if (!cancelled) setCatalogLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [view, filters]);

  const offset = filters.offset ?? 0;
  const hasPrev = offset > 0;
  const hasNext = offset + PAGE_SIZE < total;

  const statusColor =
    connection.kind === "connected"
      ? "text-emerald-800"
      : connection.kind === "error"
        ? "text-red-700"
        : "text-muted";

  return (
    <div className="min-h-screen bg-cream text-espresso">
      <header className="flex items-center justify-between border-b border-espresso/10 px-[8%] py-5">
        <button
          type="button"
          onClick={() => setView("home")}
          className="cursor-pointer text-2xl font-bold tracking-tight"
        >
          Stylemate.
        </button>

        <nav aria-label="Primary" className="flex items-center gap-7 text-sm">
          <button
            type="button"
            onClick={() => setView("discover")}
            className={`cursor-pointer transition-colors hover:text-espresso ${
              view === "discover"
                ? "font-semibold text-espresso underline underline-offset-4"
                : "text-muted"
            }`}
          >
            Discover
          </button>
          <button
            type="button"
            onClick={() => setView("shop")}
            className={`cursor-pointer transition-colors hover:text-espresso ${
              view === "shop"
                ? "font-semibold text-espresso underline underline-offset-4"
                : "text-muted"
            }`}
          >
            Shop the Look
          </button>
          <button
            type="button"
            onClick={() => setView("wardrobe")}
            className={`cursor-pointer transition-colors hover:text-espresso ${
              view === "wardrobe"
                ? "font-semibold text-espresso underline underline-offset-4"
                : "text-muted"
            }`}
          >
            My Wardrobe
          </button>
        </nav>
      </header>

      {view === "shop" ? (
        <ShopTheLook options={filterOptions} onStyleThis={openOutfitBuilder} />
      ) : view === "wardrobe" ? (
        <OutfitBuilder initialAnchor={styleAnchor} />
      ) : view === "home" ? (
        <main className="mx-auto max-w-2xl px-6 py-28 text-center sm:py-36">
          <h1 className="text-4xl font-semibold tracking-tight sm:text-5xl">
            From Inspiration to Your Wardrobe.
          </h1>
          <p className="mt-5 text-lg text-muted">
            Your personal AI-powered fashion companion.
          </p>

          <div className="mt-8 flex flex-col items-center justify-center gap-3 sm:flex-row">
            <button
              type="button"
              onClick={() => setView("shop")}
              className="cursor-pointer bg-espresso px-7 py-3.5 text-sm font-medium text-white transition-colors hover:bg-espresso-hover"
            >
              Shop the Look
            </button>
            <button
              type="button"
              onClick={() => setView("discover")}
              className="cursor-pointer border border-espresso px-7 py-3.5 text-sm font-medium text-espresso transition-colors hover:bg-espresso hover:text-white"
            >
              Browse Catalogue
            </button>
            <button
              type="button"
              onClick={handleCheckBackend}
              disabled={connection.kind === "loading"}
              className="cursor-pointer border border-espresso/40 px-7 py-3.5 text-sm font-medium text-espresso transition-colors hover:bg-espresso/10 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {connection.kind === "loading" ? "Connecting..." : "Check Backend"}
            </button>
          </div>

          <p role="status" aria-live="polite" className={`mt-4 text-sm ${statusColor}`}>
            {connection.message}
          </p>
        </main>
      ) : (
        <main className="mx-auto max-w-7xl px-6 py-10">
          <div className="mb-6 flex flex-col justify-between gap-2 sm:flex-row sm:items-end">
            <div>
              <h1 className="text-2xl font-semibold tracking-tight">
                Discover Catalogue
              </h1>
              <p className="mt-1 text-sm text-muted">
                Curated non-commercial demo subset for visual search evaluation.
              </p>
            </div>
            <p className="text-xs text-muted">
              {catalogLoading ? "Loading..." : `${total} item${total === 1 ? "" : "s"}`}
            </p>
          </div>

          <FilterBar
            options={filterOptions}
            filters={filters}
            searchInput={searchInput}
            onSearchChange={setSearchInput}
            onChange={setFilters}
            onReset={() => {
              setSearchInput("");
              setFilters({ limit: PAGE_SIZE, offset: 0 });
            }}
          />

          {catalogError && (
            <div
              role="alert"
              className="mt-6 border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800"
            >
              {catalogError}
            </div>
          )}

          {!catalogLoading && !catalogError && products.length === 0 && (
            <p className="mt-12 text-center text-sm text-muted">
              No products match the current filters yet.
            </p>
          )}

          {products.length > 0 && (
            <>
              <div className="mt-6 grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-4">
                {products.map((product) => (
                  <ProductCard
                    key={product.id}
                    product={product}
                    onStyleThis={openOutfitBuilder}
                  />
                ))}
              </div>

              <div className="mt-8 flex items-center justify-center gap-4">
                <button
                  type="button"
                  disabled={!hasPrev || catalogLoading}
                  onClick={() =>
                    setFilters({ ...filters, offset: Math.max(0, offset - PAGE_SIZE) })
                  }
                  className="cursor-pointer border border-espresso/30 px-4 py-2 text-sm disabled:cursor-not-allowed disabled:opacity-40"
                >
                  Previous
                </button>
                <span className="text-xs text-muted">
                  Showing {offset + 1}–{Math.min(offset + PAGE_SIZE, total)} of {total}
                </span>
                <button
                  type="button"
                  disabled={!hasNext || catalogLoading}
                  onClick={() => setFilters({ ...filters, offset: offset + PAGE_SIZE })}
                  className="cursor-pointer border border-espresso/30 px-4 py-2 text-sm disabled:cursor-not-allowed disabled:opacity-40"
                >
                  Next
                </button>
              </div>
            </>
          )}
        </main>
      )}
    </div>
  );
}
