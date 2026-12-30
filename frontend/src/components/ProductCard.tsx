import type { Product } from "../types/product";

interface ProductCardProps {
  product: Product;
}

export default function ProductCard({ product }: ProductCardProps) {
  const tags = [product.gender, product.article_type, product.base_colour].filter(
    (tag): tag is string => Boolean(tag)
  );

  return (
    <article className="flex flex-col overflow-hidden border border-espresso/10 bg-white transition-shadow hover:shadow-sm">
      <div className="aspect-[3/4] w-full overflow-hidden bg-cream">
        <img
          src={product.image_url}
          alt={product.title}
          loading="lazy"
          className="h-full w-full object-cover object-top"
        />
      </div>

      <div className="flex flex-1 flex-col p-4">
        <h3 className="line-clamp-2 text-sm font-medium text-espresso">
          {product.title}
        </h3>

        <div className="mt-2 flex flex-wrap gap-1.5">
          {tags.map((tag) => (
            <span
              key={tag}
              className="bg-cream px-2 py-0.5 text-xs text-muted"
            >
              {tag}
            </span>
          ))}
        </div>

        <div className="mt-auto pt-4">
          {product.search_url ? (
            <a
              href={product.search_url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-block w-full border border-espresso px-3 py-2 text-center text-xs font-medium text-espresso transition-colors hover:bg-espresso hover:text-white"
            >
              Search on Myntra
            </a>
          ) : (
            <span className="text-xs text-muted">Demo catalogue item</span>
          )}
        </div>
      </div>
    </article>
  );
}
