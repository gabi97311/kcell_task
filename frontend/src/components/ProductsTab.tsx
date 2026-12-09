import { useMemo, useState } from "react";
import { Ban, ExternalLink, Package, Plus, Search, Wand2 } from "lucide-react";
import { api, ApiError } from "../api";
import type { Product, ProductTariffOffer } from "../types";

interface ProductsTabProps {
  products: Product[];
  offers: ProductTariffOffer[];
  isAdmin: boolean;
  activeOnly: boolean;
  onToggleActiveOnly: (value: boolean) => void;
  onChanged: () => Promise<void>;
}

const SAMPLE_PRODUCTS = [
  {
    slug: "samsung-galaxy-s25-fe-128-white",
    name: "Samsung Galaxy S25 FE 5G White, 128 GB",
    currency: "KZT",
    price_without_tariff: 414990,
  },
  {
    slug: "iphone-16-128-black",
    name: "Apple iPhone 16 128 GB Black",
    currency: "KZT",
    price_without_tariff: 469990,
  },
  {
    slug: "xiaomi-15-256-green",
    name: "Xiaomi 15 256 GB Green",
    currency: "KZT",
    price_without_tariff: 389990,
  },
];

const CYR_MAP: Record<string, string> = {
  а: "a", б: "b", в: "v", г: "g", д: "d", е: "e", ё: "e", ж: "zh",
  з: "z", и: "i", й: "y", к: "k", л: "l", м: "m", н: "n", о: "o",
  п: "p", р: "r", с: "s", т: "t", у: "u", ф: "f", х: "h", ц: "ts",
  ч: "ch", ш: "sh", щ: "sch", ъ: "", ы: "y", ь: "", э: "e", ю: "yu", я: "ya",
};

function slugify(input: string): string {
  return input
    .toLowerCase()
    .split("")
    .map((ch) => CYR_MAP[ch] ?? ch)
    .join("")
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "");
}

export function ProductsTab({
  products,
  offers,
  isAdmin,
  activeOnly,
  onToggleActiveOnly,
  onChanged,
}: ProductsTabProps) {
  const [query, setQuery] = useState("");
  const [showForm, setShowForm] = useState(false);
  const [name, setName] = useState("");
  const [slug, setSlug] = useState("");
  const [slugEdited, setSlugEdited] = useState(false);
  const [currency, setCurrency] = useState("KZT");
  const [price, setPrice] = useState("");
  const [sampleIdx, setSampleIdx] = useState(0);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const offersByProduct = useMemo(() => {
    const map = new Map<number, ProductTariffOffer[]>();
    for (const offer of offers) {
      if (!offer.is_active || !offer.tariff.is_active) continue;
      const list = map.get(offer.product_id) ?? [];
      list.push(offer);
      map.set(offer.product_id, list);
    }
    return map;
  }, [offers]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return products;
    return products.filter(
      (p) =>
        p.name.toLowerCase().includes(q) || p.slug.toLowerCase().includes(q)
    );
  }, [products, query]);

  function handleNameChange(value: string) {
    setName(value);
    if (!slugEdited) {
      setSlug(slugify(value));
    }
  }

  function fillSample() {
    const sample = SAMPLE_PRODUCTS[sampleIdx % SAMPLE_PRODUCTS.length];
    setSampleIdx((i) => i + 1);
    setName(sample.name);
    setSlug(sample.slug);
    setSlugEdited(false);
    setCurrency(sample.currency);
    setPrice(String(sample.price_without_tariff));
  }

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setSaving(true);
    try {
      await api.createProduct({
        slug: slugify(slug || name),
        name,
        currency,
        price_without_tariff: Number(price),
      });
      setSlug("");
      setSlugEdited(false);
      setName("");
      setPrice("");
      setShowForm(false);
      await onChanged();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Ошибка создания товара");
    } finally {
      setSaving(false);
    }
  }

  async function handleDeactivate(id: number) {
    setError(null);
    try {
      await api.deactivateProduct(id);
      await onChanged();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Ошибка деактивации");
    }
  }

  return (
    <div className="stack">
      <div className="toolbar">
        <div className="toolbar-left">
          <div className="input-icon compact">
            <Search size={15} />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Поиск по названию или slug..."
            />
          </div>

          <label className="checkbox">
            <input
              type="checkbox"
              checked={activeOnly}
              onChange={(e) => onToggleActiveOnly(e.target.checked)}
            />
            <span>Только активные</span>
          </label>
        </div>

        {isAdmin && (
          <button
            type="button"
            className="btn primary"
            onClick={() => {
              setShowForm((v) => !v);
              setError(null);
            }}
          >
            <Plus size={16} /> Добавить товар
          </button>
        )}
      </div>

      {error && <div className="alert error">{error}</div>}

      {showForm && isAdmin && (
        <form onSubmit={handleCreate} className="card form-card">
          <div className="card-header">
            <h3>
              <Package size={17} /> Новый товар
            </h3>
            <button type="button" className="btn small ghost" onClick={fillSample}>
              <Wand2 size={14} /> Заполнить пример
            </button>
          </div>

          <div className="form-grid">
            <label className="field">
              <span>Название</span>
              <input
                required
                value={name}
                onChange={(e) => handleNameChange(e.target.value)}
                placeholder="iPhone 14 Pro 256 GB"
              />
            </label>

            <label className="field">
              <span>Slug (генерируется автоматически)</span>
              <input
                required
                value={slug}
                onChange={(e) => {
                  setSlug(e.target.value);
                  setSlugEdited(true);
                }}
                placeholder="iphone-14-pro-256-gb"
              />
            </label>

            <label className="field">
              <span>Цена без тарифа</span>
              <input
                type="number"
                required
                min={1}
                value={price}
                onChange={(e) => setPrice(e.target.value)}
                placeholder="680000"
              />
            </label>

            <label className="field">
              <span>Валюта</span>
              <input
                required
                value={currency}
                onChange={(e) => setCurrency(e.target.value)}
                placeholder="KZT"
              />
            </label>
          </div>

          <div className="form-actions">
            <button
              type="button"
              className="btn ghost"
              onClick={() => setShowForm(false)}
            >
              Отмена
            </button>
            <button type="submit" className="btn primary" disabled={saving}>
              {saving ? "Сохранение..." : "Создать товар"}
            </button>
          </div>
        </form>
      )}

      {filtered.length === 0 ? (
        <div className="card empty-state">
          <Package size={26} />
          <h3>Товаров пока нет</h3>
          <p>Добавьте первый товар (можно через кнопку «Заполнить пример»).</p>
        </div>
      ) : (
        <div className="card table-wrap">
          <table className="table">
            <thead>
              <tr>
                <th>Товар</th>
                <th>Без тарифа</th>
                <th>С тарифами</th>
                <th>Страница (QR)</th>
                <th>Статус</th>
                {isAdmin && <th></th>}
              </tr>
            </thead>
            <tbody>
              {filtered.map((product) => {
                const productOffers = offersByProduct.get(product.id) ?? [];
                const symbol = product.currency === "KZT" ? "₸" : product.currency;
                return (
                  <tr key={product.id} className={!product.is_active ? "row-muted" : ""}>
                    <td>
                      <div className="cell-title">{product.name}</div>
                      <code className="cell-sub">{product.slug}</code>
                    </td>
                    <td className="num strong">
                      {product.price_without_tariff.toLocaleString("ru-RU")} {symbol}
                    </td>
                    <td>
                      {productOffers.length === 0 ? (
                        <span className="muted">Тарифы не привязаны</span>
                      ) : (
                        <div className="chips" style={{ marginTop: 0 }}>
                          {productOffers.map((o) => (
                            <span key={o.id} className="chip purple num">
                              {o.tariff.name}:{" "}
                              {o.price_with_tariff.toLocaleString("ru-RU")} {symbol}
                              {o.installment
                                ? ` (${o.installment.monthly_payment.toLocaleString("ru-RU")}/мес × ${o.installment.months})`
                                : ""}
                            </span>
                          ))}
                        </div>
                      )}
                    </td>
                    <td>
                      <a
                        href={`/p/${product.slug}`}
                        target="_blank"
                        rel="noreferrer"
                        className="link-inline"
                      >
                        Открыть <ExternalLink size={13} />
                      </a>
                    </td>
                    <td>
                      <span className={`chip ${product.is_active ? "ok" : "danger"}`}>
                        {product.is_active ? "Активен" : "Архив"}
                      </span>
                    </td>
                    {isAdmin && (
                      <td className="align-right">
                        {product.is_active && (
                          <button
                            type="button"
                            className="btn small danger-ghost"
                            onClick={() => handleDeactivate(product.id)}
                          >
                            <Ban size={14} /> В архив
                          </button>
                        )}
                      </td>
                    )}
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
