import { useEffect, useState } from "react";
import { fetchOutfitRecommendation, fetchProducts } from "../services/api";
import type {
  OutfitRecommendationResponse,
  Product,
  SavedLook,
} from "../types/product";

interface OutfitBuilderProps {
  initialAnchor: Product | null;
}

const STORAGE_KEY = "stylemate_saved_looks_v1";

function loadSavedLooks(): SavedLook[] {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    return raw ? (JSON.parse(raw) as SavedLook[]) : [];
  } catch {
    return [];
  }
}

export default function OutfitBuilder({ initialAnchor }: OutfitBuilderProps) {
  const [anchor, setAnchor] = useState<Product | null>(initialAnchor);
  const [starterItems, setStarterItems] = useState<Product[]>([]);
  const [recommendation, setRecommendation] =
    useState<OutfitRecommendationResponse | null>(null);
  const [slotIndex, setSlotIndex] = useState<Record<string, number>>({});
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [savedLooks, setSavedLooks] = useState<SavedLook[]>(loadSavedLooks);
  const [justSaved, setJustSaved] = useState(false);

  useEffect(() => {
    if (initialAnchor) {
      setAnchor(initialAnchor);
    }
  }, [initialAnchor]);

  // Load 4 starter items so recruiters can test Outfit Builder immediately
  useEffect(() => {
    fetchProducts({ limit: 4, offset: 0 })
      .then((res) => setStarterItems(res.items))
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (!anchor) return;
    let cancelled = false;
    setLoading(true);
    setError(null);
    setJustSaved(false);

    fetchOutfitRecommendation(anchor.id, 6)
      .then((res) => {
        if (!cancelled) {
          setRecommendation(res);
          const initial: Record<string, number> = {};
          for (const slot of res.slots) initial[slot.sub_category] = 0;
          setSlotIndex(initial);
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "Could not load outfit.");
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [anchor]);

  function cycleSlot(subCategory: string, delta: number, maxLen: number) {
    if (maxLen <= 1) return;
    setSlotIndex((prev) => {
      const current = prev[subCategory] ?? 0;
      const next = (current + delta + maxLen) % maxLen;
      return { ...prev, [subCategory]: next };
    });
    setJustSaved(false);
  }

  function handleSaveLook() {
    if (!recommendation) return;
    const pieces = recommendation.slots
      .map((slot) => {
        const idx = slotIndex[slot.sub_category] ?? 0;
        const chosen = slot.items[idx];
        return chosen
          ? {
              sub_category: slot.sub_category,
              product: chosen.product,
              reason: chosen.reason,
            }
          : null;
      })
      .filter(
        (x): x is { sub_category: string; product: Product; reason: string } =>
          x !== null
      );

    const newLook: SavedLook = {
      id: `${Date.now()}`,
      createdAt: new Date().toLocaleDateString(),
      anchor: recommendation.anchor,
      pieces,
    };
    const next = [newLook, ...savedLooks].slice(0, 12);
    setSavedLooks(next);
    localStorage.setItem(STORAGE_KEY, JSON.stringify(next));
    setJustSaved(true);
  }

  function handleRemoveLook(id: string) {
    const next = savedLooks.filter((look) => look.id !== id);
    setSavedLooks(next);
    localStorage.setItem(STORAGE_KEY, JSON.stringify(next));
  }

  return (
    <main className="mx-auto max-w-7xl px-6 py-10">
      <div className="mb-6">
        <h1 className="text-2xl font-semibold tracking-tight">
          Style What You Own · My Wardrobe
        </h1>
        <p className="mt-1 text-sm text-muted">
          Pick any item to generate compatible outfit pieces, swap alternatives, and
          save your favourite combinations locally.
        </p>
      </div>

      {!anchor && starterItems.length > 0 && (
        <section className="mb-8 border border-espresso/10 bg-white p-5">
          <p className="mb-3 text-xs font-medium text-muted">
            Pick an anchor item to style (or click &ldquo;Style This Item&rdquo; from
            Discover / Shop the Look):
          </p>
          <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
            {starterItems.map((item) => (
              <button
                key={item.id}
                type="button"
                onClick={() => setAnchor(item)}
                className="cursor-pointer border border-espresso/15 bg-cream/40 p-2 text-left transition-colors hover:border-espresso"
              >
                <img
                  src={item.image_url}
                  alt={item.title}
                  className="aspect-[3/4] w-full object-cover object-top"
                />
                <p className="mt-2 line-clamp-1 text-xs font-medium text-espresso">
                  {item.title}
                </p>
              </button>
            ))}
          </div>
        </section>
      )}

      {error && (
        <div
          role="alert"
          className="mb-6 border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800"
        >
          {error}
        </div>
      )}

      {loading && (
        <div className="border border-espresso/10 bg-white p-10 text-center text-sm text-muted">
          Building compatible outfit combinations...
        </div>
      )}

      {!loading && recommendation && (
        <section className="mb-12 border border-espresso/10 bg-white p-6">
          <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-lg font-semibold">Recommended Outfit</h2>
              <p className="text-xs text-muted">
                Styled around: {recommendation.anchor.title}
              </p>
            </div>
            <div className="flex items-center gap-3">
              <button
                type="button"
                onClick={() => setAnchor(null)}
                className="cursor-pointer border border-espresso/30 px-3 py-2 text-xs font-medium text-espresso hover:bg-cream"
              >
                Change Anchor
              </button>
              <button
                type="button"
                onClick={handleSaveLook}
                className="cursor-pointer bg-espresso px-4 py-2 text-xs font-medium text-white hover:bg-espresso-hover"
              >
                {justSaved ? "Saved to Wardrobe ✓" : "Save Look"}
              </button>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {/* Anchor */}
            <div className="flex flex-col border border-espresso bg-cream/30 p-3">
              <span className="mb-2 text-[11px] font-semibold uppercase tracking-wide text-espresso">
                Anchor · {recommendation.anchor.sub_category}
              </span>
              <img
                src={recommendation.anchor.image_url}
                alt={recommendation.anchor.title}
                className="aspect-[3/4] w-full object-cover object-top"
              />
              <p className="mt-2 line-clamp-2 text-xs font-medium text-espresso">
                {recommendation.anchor.title}
              </p>
            </div>

            {/* Complementary Swappable Slots */}
            {recommendation.slots.map((slot) => {
              const idx = slotIndex[slot.sub_category] ?? 0;
              const chosen = slot.items[idx];
              return (
                <div
                  key={slot.sub_category}
                  className="flex flex-col border border-espresso/15 bg-white p-3"
                >
                  <div className="mb-2 flex items-center justify-between">
                    <span className="text-[11px] font-semibold uppercase tracking-wide text-muted">
                      {slot.sub_category}
                    </span>
                    {slot.items.length > 1 && (
                      <div className="flex items-center gap-1 text-xs">
                        <button
                          type="button"
                          onClick={() => cycleSlot(slot.sub_category, -1, slot.items.length)}
                          className="cursor-pointer border border-espresso/20 px-1.5 py-0.5 hover:bg-cream"
                          aria-label={`Previous ${slot.sub_category}`}
                        >
                          ‹
                        </button>
                        <span className="text-[11px] text-muted">
                          {idx + 1}/{slot.items.length}
                        </span>
                        <button
                          type="button"
                          onClick={() => cycleSlot(slot.sub_category, 1, slot.items.length)}
                          className="cursor-pointer border border-espresso/20 px-1.5 py-0.5 hover:bg-cream"
                          aria-label={`Next ${slot.sub_category}`}
                        >
                          ›
                        </button>
                      </div>
                    )}
                  </div>

                  {chosen ? (
                    <>
                      <img
                        src={chosen.product.image_url}
                        alt={chosen.product.title}
                        className="aspect-[3/4] w-full object-cover object-top"
                      />
                      <p className="mt-2 line-clamp-2 text-xs font-medium text-espresso">
                        {chosen.product.title}
                      </p>
                      <p className="mt-1 text-[11px] text-muted">{chosen.reason}</p>
                      {chosen.product.search_url && (
                        <a
                          href={chosen.product.search_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="mt-auto pt-3 text-center text-xs font-medium text-espresso underline underline-offset-2"
                        >
                          Search on Myntra
                        </a>
                      )}
                    </>
                  ) : (
                    <p className="py-12 text-center text-xs text-muted">
                      No matching items found.
                    </p>
                  )}
                </div>
              );
            })}
          </div>
        </section>
      )}

      {/* Saved Looks */}
      <section>
        <h2 className="mb-3 text-lg font-semibold">
          Saved Looks ({savedLooks.length})
        </h2>
        {savedLooks.length === 0 ? (
          <p className="border border-espresso/10 bg-white p-6 text-sm text-muted">
            No saved looks yet. Build an outfit above and click &ldquo;Save Look&rdquo;.
          </p>
        ) : (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            {savedLooks.map((look) => (
              <div
                key={look.id}
                className="border border-espresso/10 bg-white p-4"
              >
                <div className="mb-3 flex items-center justify-between text-xs text-muted">
                  <span className="font-medium text-espresso">{look.anchor.title}</span>
                  <button
                    type="button"
                    onClick={() => handleRemoveLook(look.id)}
                    className="cursor-pointer text-red-700 hover:underline"
                  >
                    Remove
                  </button>
                </div>
                <div className="grid grid-cols-4 gap-2">
                  <img
                    src={look.anchor.image_url}
                    alt={look.anchor.title}
                    className="aspect-[3/4] w-full object-cover object-top"
                  />
                  {look.pieces.map((p) => (
                    <img
                      key={p.product.id}
                      src={p.product.image_url}
                      alt={p.product.title}
                      title={p.product.title}
                      className="aspect-[3/4] w-full object-cover object-top"
                    />
                  ))}
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </main>
  );
}
