import type { FilterOptions, ProductQuery } from "../types/product";

interface FilterBarProps {
  options: FilterOptions | null;
  filters: ProductQuery;
  searchInput: string;
  onSearchChange: (value: string) => void;
  onChange: (next: ProductQuery) => void;
  onReset: () => void;
}

export default function FilterBar({
  options,
  filters,
  searchInput,
  onSearchChange,
  onChange,
  onReset,
}: FilterBarProps) {
  function update(key: keyof ProductQuery, value: string) {
    onChange({
      ...filters,
      [key]: value || undefined,
      offset: 0,
    });
  }

  return (
    <div className="grid grid-cols-1 gap-3 border border-espresso/10 bg-white p-4 sm:grid-cols-2 lg:grid-cols-6">
      <input
        type="search"
        placeholder="Search e.g. adidas tshirt, blue shoes..."
        value={searchInput}
        onChange={(e) => onSearchChange(e.target.value)}
        aria-label="Search products"
        className="border border-espresso/20 bg-cream/40 px-3 py-2 text-sm text-espresso placeholder:text-muted focus:border-espresso focus:outline-none lg:col-span-2"
      />

      <select
        value={filters.sub_category ?? ""}
        onChange={(e) => update("sub_category", e.target.value)}
        aria-label="Filter by category"
        className="border border-espresso/20 bg-white px-3 py-2 text-sm text-espresso focus:border-espresso focus:outline-none"
      >
        <option value="">All Categories</option>
        {options?.sub_categories.map((item) => (
          <option key={item} value={item}>
            {item}
          </option>
        ))}
      </select>

      <select
        value={filters.gender ?? ""}
        onChange={(e) => update("gender", e.target.value)}
        aria-label="Filter by gender"
        className="border border-espresso/20 bg-white px-3 py-2 text-sm text-espresso focus:border-espresso focus:outline-none"
      >
        <option value="">All Genders</option>
        {options?.genders.map((item) => (
          <option key={item} value={item}>
            {item}
          </option>
        ))}
      </select>

      <select
        value={filters.base_colour ?? ""}
        onChange={(e) => update("base_colour", e.target.value)}
        aria-label="Filter by colour"
        className="border border-espresso/20 bg-white px-3 py-2 text-sm text-espresso focus:border-espresso focus:outline-none"
      >
        <option value="">All Colours</option>
        {options?.base_colours.map((item) => (
          <option key={item} value={item}>
            {item}
          </option>
        ))}
      </select>

      <button
        type="button"
        onClick={onReset}
        className="cursor-pointer border border-espresso/30 px-3 py-2 text-sm font-medium text-espresso transition-colors hover:bg-cream"
      >
        Reset
      </button>
    </div>
  );
}
