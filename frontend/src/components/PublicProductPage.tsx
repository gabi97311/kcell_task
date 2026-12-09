import { useEffect, useState } from "react";
import { ArrowLeft, CheckCircle2, PhoneCall, Tag, Wifi } from "lucide-react";
import { api, ApiError } from "../api";
import type { PublicProductPageData } from "../types";

interface PublicProductPageProps {
  slug: string;
}

export function PublicProductPage({ slug }: PublicProductPageProps) {
  const [data, setData] = useState<PublicProductPageData | null>(null);
  const [selectedOfferId, setSelectedOfferId] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);
    api
      .getPublicProduct(slug)
      .then((res) => {
        if (!active) return;
        setData(res);
        setSelectedOfferId(res.offers[0]?.id ?? null);
      })
      .catch((err) => {
        if (!active) return;
        setError(
          err instanceof ApiError
            ? `Товар не найден (${err.status}): ${err.message}`
            : "Не удалось загрузить страницу товара"
        );
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [slug]);

  if (loading) {
    return (
      <div className="public-shell">
        <div className="card empty-state">Загрузка товара...</div>
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="public-shell">
        <div className="card empty-state">
          <h3>{error ?? "Товар не найден"}</h3>
          <a href="/" className="btn ghost">
            <ArrowLeft size={15} /> На главную
          </a>
        </div>
      </div>
    );
  }

  const { product, offers } = data;
  const symbol = product.currency === "KZT" ? "₸" : product.currency;
  const activeOffer =
    offers.find((o) => o.id === selectedOfferId) ?? offers[0] ?? null;

  return (
    <div className="public-shell">
      <div className="public-card">
        <div className="public-topbar">
          <div className="topbar-brand">
            <div className="brand-mark small">
              <Tag size={17} />
            </div>
            <strong>activ / kcell</strong>
          </div>
          <a href="/" className="btn small ghost">
            <ArrowLeft size={14} /> В панель
          </a>
        </div>

        <div className="public-hero">
          <code>{product.slug}</code>
          <h1>{product.name}</h1>
        </div>

        <div className="public-price-grid">
          <div className="price-box">
            <span className="muted">Цена без тарифа</span>
            <strong className="num">
              {product.price_without_tariff.toLocaleString("ru-RU")} {symbol}
            </strong>
          </div>

          {activeOffer && (
            <div className="price-box highlight">
              <span className="muted">
                Цена с тарифом «{activeOffer.tariff.name}»
              </span>
              <strong className="num">
                {activeOffer.price_with_tariff.toLocaleString("ru-RU")} {symbol}
              </strong>
              {activeOffer.installment && (
                <div className="installment-pill num">
                  Рассрочка:{" "}
                  {activeOffer.installment.monthly_payment.toLocaleString("ru-RU")}{" "}
                  {symbol}/мес × {activeOffer.installment.months} мес.
                </div>
              )}
            </div>
          )}
        </div>

        <div className="stack">
          <h3>Доступные тарифы для этого товара ({offers.length})</h3>

          {offers.length === 0 ? (
            <p className="muted">
              Для этого товара пока не подключены тарифы — действует базовая цена
              без тарифа.
            </p>
          ) : (
            <div className="public-tariff-list">
              {offers.map((offer) => {
                const isSelected = activeOffer?.id === offer.id;
                return (
                  <button
                    key={offer.id}
                    type="button"
                    className={`public-tariff-item ${isSelected ? "selected" : ""}`}
                    onClick={() => setSelectedOfferId(offer.id)}
                  >
                    <div className="public-tariff-head">
                      <strong>{offer.tariff.name}</strong>
                      {isSelected && <CheckCircle2 size={17} className="purple-icon" />}
                    </div>
                    <div className="public-tariff-meta">
                      <span>
                        <PhoneCall size={14} /> {offer.tariff.minutes_to_other_networks} мин
                      </span>
                      <span>
                        <Wifi size={14} /> {offer.tariff.internet_gb} ГБ
                      </span>
                    </div>
                    <div className="public-tariff-price num">
                      <span>
                        С тарифом:{" "}
                        <strong>
                          {offer.price_with_tariff.toLocaleString("ru-RU")} {symbol}
                        </strong>
                      </span>
                      {offer.installment && (
                        <span className="muted">
                          {offer.installment.monthly_payment.toLocaleString("ru-RU")}{" "}
                          {symbol}/мес × {offer.installment.months} мес.
                        </span>
                      )}
                    </div>
                  </button>
                );
              })}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
