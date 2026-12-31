import { useEffect, useState } from "react";
import {
  fetchProducts,
  searchByImage,
  searchOutfitByImage,
} from "../services/api";
import type {
  FilterOptions,
  OutfitSearchResponse,
  Product,
  VisualSearchResponse,
} from "../types/product";
import ProductCard from "./ProductCard";

interface ShopTheLookProps {
  options: FilterOptions | null;
  onStyleThis: (product: Product) => void;
}

type SearchMode = "single" | "outfit";
const SAMPLE_CATEGORIES = ["Topwear", "Dress", "Shoes", "Bags"] as const;

export default function ShopTheLook({ options, onStyleThis }: ShopTheLookProps) {
  const [mode, setMode] = useState<SearchMode>("single");
  const [samples, setSamples] = useState<Product[]>([]);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);

  const [gender, setGender] = useState("");
  const [subCategory, setSubCategory] = useState("");
  const [baseColour, setBaseColour] = useState("");

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [singleResult, setSingleResult] = useState<VisualSearchResponse | null>(null);
  const [outfitResult, setOutfitResult] = useState<OutfitSearchResponse | null>(null);

  useEffect(() => {
    let cancelled = false;
    Promise.all(
      SAMPLE_CATEGORIES.map((cat) =>
        fetchProducts({ sub_category: cat, limit: 1, offset: 0 }).then(
          (res) => res.items[0] ?? null
        )
      )
    )
      .then((items) => {
        if (!cancelled) {
          setSamples(items.filter((x): x is Product => x !== null));
        }
      })
      .catch(() => {});

    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    return () => {
      if (previewUrl && previewUrl.startsWith("blob:")) {
        URL.revokeObjectURL(previewUrl);
      }
    };
  }, [previewUrl]);

  async function runSearch(file: File, activeMode: SearchMode = mode) {
    setLoading(true);
    setError(null);

    try {
      if (activeMode === "outfit") {
        const res = await searchOutfitByImage({
          file,
          gender: gender || undefined,
          limitPerSlot: 4,
        });
        setOutfitResult(res);
        setSingleResult(null);
      } else {
        const res = await searchByImage({
          file,
          gender: gender || undefined,
          sub_category: subCategory || undefined,
          base_colour: baseColour || undefined,
          limit: 12,
        });
        setSingleResult(res);
        setOutfitResult(null);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Visual search failed.");
      setSingleResult(null);
      setOutfitResult(null);
    } finally {
      setLoading(false);
    }
  }

  function handleFileSelected(file: File | undefined) {
    if (!file) return;
    setSelectedFile(file);
    setPreviewUrl(URL.createObjectURL(file));
    void runSearch(file);
  }

  async function handleSampleClick(sample: Product) {
    setLoading(true);
    setError(null);
    setPreviewUrl(sample.image_url);

    try {
      const imgResp = await fetch(sample.image_url);
      if (!imgResp.ok) throw new Error("Could not load sample image.");
      const blob = await imgResp.blob();
      const file = new File([blob], `${sample.external_id}.jpg`, {
        type: blob.type || "image/jpeg",
      });
      setSelectedFile(file);
      await runSearch(file);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not run sample search.");
      setLoading(false);
    }
  }

  return (
    <main className="mx-auto max-w-7xl px-6 py-10">
      <div className="mb-6 flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Shop the Look</h1>
          <p className="mt-1 text-sm text-muted">
            Match a single garment or switch to Entire Outfit mode to shop Topwear,
            Bottomwear, and Footwear separately.
          </p>
        </div>

        <div className="inline-flex border border-espresso/20 bg-white p-1 text-xs font-medium">
          <button
            type="button"
            onClick={() => {
              setMode("single");
              if (selectedFile) void runSearch(selectedFile, "single");
            }}
            className={`cursor-pointer px-3 py-1.5 transition-colors ${
              mode === "single" ? "bg-espresso text-white" : "text-muted"
            }`}
          >
            Single Item
          </button>
          <button
            type="button"
            onClick={() => {
              setMode("outfit");
              if (selectedFile) void runSearch(selectedFile, "outfit");
            }}
            className={`cursor-pointer px-3 py-1.5 transition-colors ${
              mode === "outfit" ? "bg-espresso text-white" : "text-muted"
            }`}
          >
            Entire Outfit (3 Pieces)
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <section className="border border-espresso/10 bg-white p-5 lg:col-span-1">
          <label className="flex cursor-pointer flex-col items-center justify-center border border-dashed border-espresso/30 bg-cream/40 px-4 py-8 text-center transition-colors hover:border-espresso">
            <span className="text-sm font-medium text-espresso">
              Click to upload an image
            </span>
            <span className="mt-1 text-xs text-muted">JPG, PNG, or WebP (max 5 MB)</span>
            <input
              type="file"
              accept="image/*"
              className="hidden"
              onChange={(e) => handleFileSelected(e.target.files?.[0])}
            />
          </label>

          {previewUrl && (
            <div className="mt-4">
              <p className="mb-1.5 text-xs font-medium text-muted">Query Image</p>
              <img
                src={previewUrl}
                alt="Query preview"
                className="h-52 w-full border border-espresso/10 bg-cream object-contain"
              />
            </div>
          )}

          <div className="mt-4 space-y-2.5">
            <p className="text-xs font-medium text-muted">Optional Filters</p>
            <select
              value={gender}
              onChange={(e) => setGender(e.target.value)}
              aria-label="Filter visual search by gender"
              className="w-full border border-espresso/20 bg-white px-3 py-2 text-sm text-espresso"
            >
              <option value="">All Genders</option>
              {options?.genders.map((g) => (
                <option key={g} value={g}>
                  {g}
                </option>
              ))}
            </select>

            {mode === "single" && (
              <>
                <select
                  value={subCategory}
                  onChange={(e) => setSubCategory(e.target.value)}
                  aria-label="Filter visual search by category"
                  className="w-full border border-espresso/20 bg-white px-3 py-2 text-sm text-espresso"
                >
                  <option value="">All Categories</option>
                  {options?.sub_categories.map((c) => (
                    <option key={c} value={c}>
                      {c}
                    </option>
                  ))}
                </select>

                <select
                  value={baseColour}
                  onChange={(e) => setBaseColour(e.target.value)}
                  aria-label="Filter visual search by colour"
                  className="w-full border border-espresso/20 bg-white px-3 py-2 text-sm text-espresso"
                >
                  <option value="">All Colours</option>
                  {options?.base_colours.map((col) => (
                    <option key={col} value={col}>
                      {col}
                    </option>
                  ))}
                </select>
              </>
            )}

            {selectedFile && (
              <button
                type="button"
                disabled={loading}
                onClick={() => void runSearch(selectedFile)}
                className="w-full cursor-pointer bg-espresso px-4 py-2.5 text-sm font-medium text-white transition-colors hover:bg-espresso-hover disabled:opacity-60"
              >
                {loading ? "Searching..." : "Re-run with Filters"}
              </button>
            )}
          </div>

          {samples.length > 0 && (
            <div className="mt-6 border-t border-espresso/10 pt-4">
              <p className="mb-2 text-xs font-medium text-muted">
                Or try a 1-click sample:
              </p>
              <div className="grid grid-cols-4 gap-2">
                {samples.map((sample) => (
                  <button
                    key={sample.id}
                    type="button"
                    disabled={loading}
                    onClick={() => void handleSampleClick(sample)}
                    title={sample.title}
                    className="cursor-pointer overflow-hidden border border-espresso/15 bg-cream transition-transform hover:scale-105 disabled:opacity-50"
                  >
                    <img
                      src={sample.image_url}
                      alt={sample.title}
                      className="aspect-[3/4] w-full object-cover"
                    />
                  </button>
                ))}
              </div>
            </div>
          )}
        </section>

        <section className="lg:col-span-2">
          {error && (
            <div
              role="alert"
              className="mb-4 border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800"
            >
              {error}
            </div>
          )}

          {loading && (
            <div className="border border-espresso/10 bg-white p-10 text-center text-sm text-muted">
              Encoding image &amp; searching pgvector...
            </div>
          )}

          {!loading && !singleResult && !outfitResult && !error && (
            <div className="border border-espresso/10 bg-white p-12 text-center text-sm text-muted">
              Upload an image or click a sample on the left to see visually similar matches.
            </div>
          )}

          {!loading && singleResult && (
            <>
              <div className="mb-4 flex flex-wrap items-center justify-between gap-2 text-xs text-muted">
                <span>
                  Found {singleResult.items.length} visual match
                  {singleResult.items.length === 1 ? "" : "es"}
                </span>
                <span>
                  {singleResult.model} · encode {singleResult.encode_ms} ms · pgvector{" "}
                  {singleResult.db_ms} ms
                </span>
              </div>

              {singleResult.items.length === 0 ? (
                <p className="border border-espresso/10 bg-white p-8 text-center text-sm text-muted">
                  No products matched your selected filters. Try clearing a filter.
                </p>
              ) : (
                <div className="grid grid-cols-2 gap-4 sm:grid-cols-3">
                  {singleResult.items.map((item) => (
                    <ProductCard
                      key={item.id}
                      product={item}
                      similarity={item.similarity}
                      onStyleThis={onStyleThis}
                    />
                  ))}
                </div>
              )}
            </>
          )}

          {!loading && outfitResult && (
            <div className="space-y-8">
              <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-muted">
                <span>Shopped 3 outfit components independently</span>
                <span>
                  {outfitResult.model} · encode {outfitResult.encode_ms} ms · pgvector{" "}
                  {outfitResult.db_ms} ms
                </span>
              </div>

              {outfitResult.slots.map((slot) => (
                <div key={slot.sub_category}>
                  <h2 className="mb-3 text-sm font-semibold text-espresso">
                    {slot.label}
                  </h2>
                  {slot.items.length === 0 ? (
                    <p className="border border-espresso/10 bg-white p-4 text-xs text-muted">
                      No matches in {slot.sub_category}.
                    </p>
                  ) : (
                    <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
                      {slot.items.map((item) => (
                        <ProductCard
                          key={item.id}
                          product={item}
                          similarity={item.similarity}
                          onStyleThis={onStyleThis}
                        />
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </section>
      </div>
    </main>
  );
}
