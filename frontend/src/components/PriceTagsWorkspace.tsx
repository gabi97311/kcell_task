import { useMemo, useState } from "react";
import {
  Calculator,
  Download,
  ExternalLink,
  Link2,
  Plus,
  Printer,
  Sparkles,
  Trash2,
} from "lucide-react";
import { api, ApiError } from "../api";
import type {
  PriceTagTemplate,
  Product,
  ProductTariffOffer,
  Tariff,
} from "../types";
import {
  getDefaultProductPageUrl,
  TemplateTagPreview,
} from "./TemplateTagPreview";

interface PriceTagsWorkspaceProps {
  templates: PriceTagTemplate[];
  offers: ProductTariffOffer[];
  products: Product[];
  tariffs: Tariff[];
  isAdmin: boolean;
  activeOnly: boolean;
  onToggleActiveOnly: (value: boolean) => void;
  onChanged: () => Promise<void>;
}

export function PriceTagsWorkspace({
  templates,
  offers,
  products,
  tariffs,
  isAdmin,
  activeOnly,
  onToggleActiveOnly,
  onChanged,
}: PriceTagsWorkspaceProps) {
  const [templateId, setTemplateId] = useState<string>(() =>
    templates[0] ? String(templates[0].id) : ""
  );
  const [filterProductId, setFilterProductId] = useState<string>("");
  const [selectedOfferId, setSelectedOfferId] = useState<number | null>(null);
  const [copiesByOffer, setCopiesByOffer] = useState<Record<number, number>>(
    {}
  );
  const [selectedForPrint, setSelectedForPrint] = useState<
    Record<number, boolean>
  >({});

  // Create new offer form state
  const [showForm, setShowForm] = useState(false);
  const [productId, setProductId] = useState<string>("");
  const [tariffId, setTariffId] = useState<string>("");
  const [priceOverride, setPriceOverride] = useState<string>("");
  const [months, setMonths] = useState<string>("6");
  const [saving, setSaving] = useState(false);

  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const activeProducts = useMemo(
    () => products.filter((p) => p.is_active),
    [products]
  );
  const activeTariffs = useMemo(
    () => tariffs.filter((t) => t.is_active),
    [tariffs]
  );

  const selectedTemplate = useMemo(
    () => templates.find((t) => t.id === Number(templateId)) ?? templates[0] ?? null,
    [templates, templateId]
  );

  const visibleOffers = useMemo(() => {
    if (!filterProductId) return offers;
    const pid = Number(filterProductId);
    return offers.filter((o) => o.product_id === pid);
  }, [offers, filterProductId]);

  const selectedOffer = useMemo(() => {
    if (visibleOffers.length === 0) return null;
    return (
      visibleOffers.find((o) => o.id === selectedOfferId) ?? visibleOffers[0]
    );
  }, [visibleOffers, selectedOfferId]);

  const previewCalc = useMemo(() => {
    const p = activeProducts.find((item) => item.id === Number(productId));
    const t = activeTariffs.find((item) => item.id === Number(tariffId));
    if (!p || !t) return null;
    const overrideNum = priceOverride.trim() ? Number(priceOverride) : null;
    const priceWithTariff =
      overrideNum && overrideNum > 0
        ? overrideNum
        : p.price_without_tariff + t.price_surcharge;
    const monthsNum = months.trim() ? Number(months) : null;
    const monthly =
      monthsNum && monthsNum > 0
        ? Math.ceil(priceWithTariff / monthsNum)
        : null;
    return { priceWithTariff, monthly, months: monthsNum, currency: p.currency };
  }, [activeProducts, activeTariffs, productId, tariffId, priceOverride, months]);

  function getCopies(offerId: number): number {
    return copiesByOffer[offerId] ?? 1;
  }

  const checkedOffers = useMemo(
    () => visibleOffers.filter((o) => selectedForPrint[o.id]),
    [visibleOffers, selectedForPrint]
  );

  const totalTagsToPrint = useMemo(() => {
    const target =
      checkedOffers.length > 0
        ? checkedOffers
        : selectedOffer
          ? [selectedOffer]
          : [];
    return target.reduce((sum, o) => sum + getCopies(o.id), 0);
  }, [checkedOffers, selectedOffer, copiesByOffer]);

  async function handleCreateOffer(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setSaving(true);
    try {
      const created = await api.createOffer({
        product_id: Number(productId),
        tariff_id: Number(tariffId),
        price_with_tariff: priceOverride.trim() ? Number(priceOverride) : null,
        installment_months: months.trim() ? Number(months) : null,
      });
      setSelectedOfferId(created.id);
      setShowForm(false);
      setPriceOverride("");
      await onChanged();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Ошибка сохранения");
    } finally {
      setSaving(false);
    }
  }

  async function handleDeleteOffer(id: number) {
    setError(null);
    try {
      await api.deleteOffer(id);
      setSelectedForPrint((prev) => {
        const next = { ...prev };
        delete next[id];
        return next;
      });
      await onChanged();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Ошибка удаления");
    }
  }

  async function handleGeneratePdf(openInTab: boolean) {
    if (!selectedTemplate) {
      setError("Нет доступного шаблона ценника");
      return;
    }

    const targets =
      checkedOffers.length > 0
        ? checkedOffers
        : selectedOffer
          ? [selectedOffer]
          : [];

    if (targets.length === 0) {
      setError("Сначала создайте предложение (товар + тариф).");
      return;
    }

    setError(null);
    setGenerating(true);
    try {
      const blob = await api.generatePdf({
        template_id: selectedTemplate.id,
        items: targets.map((offer) => ({
          offer_id: offer.id,
          qr_data:
            offer.product.qr_data ||
            getDefaultProductPageUrl(offer.product.slug),
          copies: getCopies(offer.id),
        })),
      });
      const url = URL.createObjectURL(blob);
      if (openInTab) {
        window.open(url, "_blank", "noopener,noreferrer");
      } else {
        const a = document.createElement("a");
        a.href = url;
        a.download = "price_tags.pdf";
        document.body.appendChild(a);
        a.click();
        a.remove();
      }
      setTimeout(() => URL.revokeObjectURL(url), 60_000);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Ошибка генерации PDF");
    } finally {
      setGenerating(false);
    }
  }

  return (
    <div className="offers-grid">
      <div className="stack">
        {/* Template & PDF Actions Bar */}
        <div className="card form-card">
          <div className="card-header">
            <h3>
              <Printer size={17} /> Шаблон и печать A4 PDF
            </h3>
            <span className="muted num">
              {checkedOffers.length > 0
                ? `Выбрано предложений: ${checkedOffers.length} · всего ${totalTagsToPrint} шт.`
                : selectedOffer
                  ? `Печать выбранного: ${totalTagsToPrint} шт.`
                  : "Выберите предложение"}
            </span>
          </div>

          <div className="toolbar">
            <select
              value={selectedTemplate?.id ?? ""}
              onChange={(e) => setTemplateId(e.target.value)}
              className="select"
              style={{ flex: 1, minWidth: 240 }}
            >
              {templates.map((t) => (
                <option key={t.id} value={t.id}>
                  {t.name} ({t.width_mm}×{t.height_mm} мм)
                </option>
              ))}
            </select>

            <div className="toolbar-left">
              <button
                type="button"
                className="btn ghost"
                disabled={generating || totalTagsToPrint === 0}
                onClick={() => handleGeneratePdf(true)}
              >
                <ExternalLink size={15} /> Открыть PDF
              </button>
              <button
                type="button"
                className="btn primary"
                disabled={generating || totalTagsToPrint === 0}
                onClick={() => handleGeneratePdf(false)}
              >
                <Download size={15} />{" "}
                {generating ? "Генерация..." : "Скачать A4 PDF"}
              </button>
            </div>
          </div>
        </div>

        {/* Filters + Add Offer */}
        <div className="toolbar">
          <div className="toolbar-left">
            <select
              value={filterProductId}
              onChange={(e) => setFilterProductId(e.target.value)}
              className="select"
            >
              <option value="">Все товары</option>
              {products.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name}
                </option>
              ))}
            </select>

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
                if (!productId && activeProducts[0]) {
                  setProductId(String(activeProducts[0].id));
                }
                if (!tariffId && activeTariffs[0]) {
                  setTariffId(String(activeTariffs[0].id));
                }
              }}
            >
              <Plus size={16} /> Связать товар и тариф
            </button>
          )}
        </div>

        {error && <div className="alert error">{error}</div>}

        {showForm && isAdmin && (
          <form onSubmit={handleCreateOffer} className="card form-card">
            <div className="card-header">
              <h3>
                <Link2 size={17} /> Новое предложение (товар + тариф)
              </h3>
            </div>

            {activeProducts.length === 0 || activeTariffs.length === 0 ? (
              <p className="muted">
                Сначала создайте хотя бы один активный товар и один активный тариф.
              </p>
            ) : (
              <>
                <div className="form-grid">
                  <label className="field">
                    <span>Товар</span>
                    <select
                      required
                      value={productId}
                      onChange={(e) => setProductId(e.target.value)}
                    >
                      <option value="">Выберите товар...</option>
                      {activeProducts.map((p) => (
                        <option key={p.id} value={p.id}>
                          {p.name} ({p.price_without_tariff.toLocaleString("ru-RU")}{" "}
                          {p.currency})
                        </option>
                      ))}
                    </select>
                  </label>

                  <label className="field">
                    <span>Тариф</span>
                    <select
                      required
                      value={tariffId}
                      onChange={(e) => setTariffId(e.target.value)}
                    >
                      <option value="">Выберите тариф...</option>
                      {activeTariffs.map((t) => (
                        <option key={t.id} value={t.id}>
                          {t.name} ({t.minutes_to_other_networks} мин / {t.internet_gb} ГБ)
                        </option>
                      ))}
                    </select>
                  </label>

                  <label className="field">
                    <span>Рассрочка (мес., опционально)</span>
                    <input
                      type="number"
                      min={1}
                      value={months}
                      onChange={(e) => setMonths(e.target.value)}
                      placeholder="6, 12, 24..."
                    />
                  </label>

                  <label className="field">
                    <span>Цена с тарифом (опционально)</span>
                    <input
                      type="number"
                      min={1}
                      value={priceOverride}
                      onChange={(e) => setPriceOverride(e.target.value)}
                      placeholder="По умолчанию = цена товара"
                    />
                  </label>
                </div>

                {previewCalc && (
                  <div className="calc-banner">
                    <Calculator size={16} />
                    <span>
                      Итого с тарифом:{" "}
                      <strong>
                        {previewCalc.priceWithTariff.toLocaleString("ru-RU")}{" "}
                        {previewCalc.currency}
                      </strong>
                      {previewCalc.monthly && previewCalc.months && (
                        <>
                          {" · "}Рассрочка:{" "}
                          <strong>
                            {previewCalc.monthly.toLocaleString("ru-RU")}{" "}
                            {previewCalc.currency}/мес × {previewCalc.months} мес.
                          </strong>
                        </>
                      )}
                    </span>
                  </div>
                )}

                <div className="form-actions">
                  <button
                    type="button"
                    className="btn ghost"
                    onClick={() => setShowForm(false)}
                  >
                    Отмена
                  </button>
                  <button type="submit" className="btn primary" disabled={saving}>
                    {saving ? "Сохранение..." : "Создать предложение"}
                  </button>
                </div>
              </>
            )}
          </form>
        )}

        {visibleOffers.length === 0 ? (
          <div className="card empty-state">
            <Sparkles size={26} />
            <h3>Предложений пока нет</h3>
            <p>
              Свяжите товар с одним или несколькими тарифами, чтобы сразу увидеть
              превью PDF-ценника и распечатать лист A4.
            </p>
          </div>
        ) : (
          <div className="offer-list">
            {visibleOffers.map((offer) => {
              const isSelected = selectedOffer?.id === offer.id;
              const isChecked = Boolean(selectedForPrint[offer.id]);
              return (
                <div
                  key={offer.id}
                  className={`offer-card ${isSelected ? "selected" : ""}`}
                  onClick={() => setSelectedOfferId(offer.id)}
                >
                  <div className="offer-card-top">
                    <div style={{ display: "flex", gap: 10, alignItems: "flex-start" }}>
                      <input
                        type="checkbox"
                        checked={isChecked}
                        onClick={(e) => e.stopPropagation()}
                        onChange={(e) =>
                          setSelectedForPrint((prev) => ({
                            ...prev,
                            [offer.id]: e.target.checked,
                          }))
                        }
                        title="Выбрать для пакетной печати PDF"
                        style={{ marginTop: 4 }}
                      />
                      <div>
                        <h4>{offer.product.name}</h4>
                        <div className="chips">
                          <span className="chip purple">{offer.tariff.name}</span>
                          <span className="chip">
                            {offer.tariff.minutes_to_other_networks} мин ·{" "}
                            {offer.tariff.internet_gb} ГБ
                          </span>
                          {!offer.tariff.is_active && (
                            <span className="chip danger">Тариф архивный</span>
                          )}
                        </div>
                      </div>
                    </div>

                    <div className="offer-price-col">
                      <strong className="num">
                        {offer.price_with_tariff.toLocaleString("ru-RU")} ₸
                      </strong>
                      <span className="muted num">
                        без тарифа: {offer.price_without_tariff.toLocaleString("ru-RU")} ₸
                      </span>
                    </div>
                  </div>

                  <div className="offer-card-bottom">
                    <span className="num">
                      {offer.installment
                        ? `Рассрочка: ${offer.installment.monthly_payment.toLocaleString("ru-RU")} ₸/мес × ${offer.installment.months} мес.`
                        : "Без рассрочки"}
                    </span>

                    <div
                      className="toolbar-left"
                      onClick={(e) => e.stopPropagation()}
                    >
                      <label className="copies-inline">
                        <span className="muted">Копий:</span>
                        <input
                          type="number"
                          min={1}
                          max={500}
                          value={getCopies(offer.id)}
                          onChange={(e) =>
                            setCopiesByOffer((prev) => ({
                              ...prev,
                              [offer.id]: Math.max(1, Number(e.target.value) || 1),
                            }))
                          }
                        />
                      </label>

                      {isAdmin && (
                        <button
                          type="button"
                          className="btn small danger-ghost"
                          onClick={() => handleDeleteOffer(offer.id)}
                          title="Удалить предложение"
                        >
                          <Trash2 size={14} /> Удалить
                        </button>
                      )}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      <TemplateTagPreview template={selectedTemplate} offer={selectedOffer} />
    </div>
  );
}
