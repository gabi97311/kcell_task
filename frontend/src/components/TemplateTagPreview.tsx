import { useEffect, useMemo, useState } from "react";
import QRCode from "qrcode";
import { ExternalLink } from "lucide-react";
import type { PriceTagTemplate, ProductTariffOffer } from "../types";

interface TemplateTagPreviewProps {
  template: PriceTagTemplate | null;
  offer: ProductTariffOffer | null;
  qrOverride?: string;
}

function formatNum(value: number | null | undefined): string | null {
  if (value === null || value === undefined) return null;
  return value.toLocaleString("ru-RU");
}

function buildContext(
  offer: ProductTariffOffer,
  qrUrl: string
): Record<string, string | null> {
  const symbol =
    offer.product.currency.toUpperCase() === "KZT"
      ? "₸"
      : offer.product.currency;
  return {
    name: offer.product.name,
    currency: offer.product.currency,
    currency_symbol: symbol,
    price_without_tariff: formatNum(offer.price_without_tariff),
    price_with_tariff: formatNum(offer.price_with_tariff),
    installment_monthly: formatNum(offer.installment?.monthly_payment ?? null),
    installment_months:
      offer.installment?.months !== undefined
        ? String(offer.installment.months)
        : null,
    tariff_name: offer.tariff.name,
    tariff_minutes: String(offer.tariff.minutes_to_other_networks),
    tariff_internet_gb: String(offer.tariff.internet_gb),
    qr_data: qrUrl,
  };
}

function renderTemplateText(
  tpl: string,
  ctx: Record<string, string | null>,
  hideIfEmpty: boolean
): string | null {
  let missing = false;
  const rendered = tpl.replace(/\{([a-zA-Z0-9_]+)\}/g, (_match, key: string) => {
    const val = ctx[key];
    if (val === null || val === undefined || val === "") {
      missing = true;
      return "";
    }
    return val;
  });
  if (missing && hideIfEmpty) return null;
  return rendered.trim() || null;
}

export function getDefaultProductPageUrl(slug: string): string {
  return `${window.location.origin}/p/${slug}`;
}

export function TemplateTagPreview({
  template,
  offer,
  qrOverride,
}: TemplateTagPreviewProps) {
  const [qrSvg, setQrSvg] = useState<string>("");

  const qrUrl = useMemo(() => {
    if (!offer) return "";
    if (qrOverride?.trim()) return qrOverride.trim();
    if (offer.product.qr_data) return offer.product.qr_data;
    return getDefaultProductPageUrl(offer.product.slug);
  }, [offer, qrOverride]);

  useEffect(() => {
    let active = true;
    if (!qrUrl) {
      setQrSvg("");
      return;
    }
    QRCode.toString(qrUrl, {
      type: "svg",
      margin: 1,
      color: { dark: "#111827", light: "#FFFFFF" },
    })
      .then((svg) => {
        if (active) setQrSvg(svg);
      })
      .catch(() => {
        if (active) setQrSvg("");
      });
    return () => {
      active = false;
    };
  }, [qrUrl]);

  if (!template || !offer) {
    return (
      <div className="preview-panel empty">
        <h3>Превью ценника (как в PDF)</h3>
        <p>
          Создайте или выберите предложение слева, чтобы увидеть точный макет
          ценника по выбранному PDF-шаблону.
        </p>
      </div>
    );
  }

  // Scale mm -> px so preview fits neatly (~310-360px wide)
  const scale = Math.min(340 / template.width_mm, 400 / template.height_mm);
  const ptToPx = (pt: number) => (pt * 0.352778) * scale;
  const ctx = buildContext(offer, qrUrl);

  const cols = Math.floor(
    (210 - 2 * template.margin_mm + template.gap_mm) /
      (template.width_mm + template.gap_mm)
  );
  const rows = Math.floor(
    (297 - 2 * template.margin_mm + template.gap_mm) /
      (template.height_mm + template.gap_mm)
  );
  const perPage = Math.max(0, cols * rows);

  return (
    <div className="preview-panel">
      <div className="preview-header">
        <div>
          <h3>Превью PDF-ценника (1 в 1)</h3>
          <span className="muted">
            {template.name} · {template.width_mm}×{template.height_mm} мм ({cols}×{rows} = {perPage} шт./A4)
          </span>
        </div>
      </div>

      <div className="pdf-canvas-wrap">
        <div
          className="pdf-tag-canvas"
          style={{
            width: `${template.width_mm * scale}px`,
            height: `${template.height_mm * scale}px`,
            backgroundColor: template.background_color,
            borderColor: template.border_color,
          }}
        >
          {template.elements.map((el, idx) => {
            if (el.type === "rect") {
              return (
                <div
                  key={idx}
                  style={{
                    position: "absolute",
                    left: `${el.x_mm * scale}px`,
                    top: `${el.y_mm * scale}px`,
                    width: `${el.width_mm * scale}px`,
                    height: `${el.height_mm * scale}px`,
                    backgroundColor: el.fill_color,
                    border: el.stroke_color
                      ? `1px solid ${el.stroke_color}`
                      : "none",
                    borderRadius: `${el.radius_mm * scale}px`,
                  }}
                />
              );
            }

            if (el.type === "text") {
              const text = renderTemplateText(
                el.template,
                ctx,
                el.hide_if_empty
              );
              if (!text) return null;
              return (
                <div
                  key={idx}
                  style={{
                    position: "absolute",
                    left: `${el.x_mm * scale}px`,
                    top: `${el.y_mm * scale}px`,
                    width: `${el.width_mm * scale}px`,
                    height: `${el.height_mm * scale}px`,
                    fontSize: `${ptToPx(el.font_size)}px`,
                    lineHeight: 1.2,
                    color: el.color,
                    textAlign: el.align,
                    fontWeight: el.bold ? 700 : 400,
                    overflow: "hidden",
                    wordBreak: "break-word",
                  }}
                >
                  {text}
                </div>
              );
            }

            if (el.type === "qr" && qrSvg) {
              return (
                <div
                  key={idx}
                  className="pdf-tag-qr"
                  style={{
                    position: "absolute",
                    left: `${el.x_mm * scale}px`,
                    top: `${el.y_mm * scale}px`,
                    width: `${el.size_mm * scale}px`,
                    height: `${el.size_mm * scale}px`,
                  }}
                  dangerouslySetInnerHTML={{ __html: qrSvg }}
                />
              );
            }

            return null;
          })}
        </div>
      </div>

      <div className="preview-formula">
        <div>
          <span>QR ведёт на товар:</span>
          <a
            href={`/p/${offer.product.slug}`}
            target="_blank"
            rel="noreferrer"
            className="link-inline"
          >
            /p/{offer.product.slug} <ExternalLink size={12} />
          </a>
        </div>
        <div>
          <span>С тарифом / Без тарифа:</span>
          <strong>
            {offer.price_with_tariff.toLocaleString("ru-RU")} ₸ /{" "}
            {offer.price_without_tariff.toLocaleString("ru-RU")} ₸
          </strong>
        </div>
        {offer.installment && (
          <div>
            <span>Рассрочка (ceil):</span>
            <strong>
              {offer.installment.monthly_payment.toLocaleString("ru-RU")} ₸/мес ×{" "}
              {offer.installment.months} мес.
            </strong>
          </div>
        )}
      </div>
    </div>
  );
}
