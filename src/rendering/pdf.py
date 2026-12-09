import io
import math
import string
from pathlib import Path

from pydantic import BaseModel
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

from src.rendering.qr import generate_qr_image_reader
from src.templates.scheme import (
    A4_HEIGHT_MM,
    A4_WIDTH_MM,
    QrElement,
    RectElement,
    TemplateCreate,
    TemplateResponse,
    TextElement,
)

FONT_REGULAR = "DejaVuSans"
_FONTS_REGISTERED = False


class TagRenderItem(BaseModel):
    name: str
    currency: str = "KZT"
    price_without_tariff: int
    price_with_tariff: int | None = None
    installment_monthly: int | None = None
    installment_months: int | None = None
    tariff_name: str | None = None
    tariff_minutes: int | None = None
    tariff_internet_gb: int | None = None
    qr_data: str | None = None


def _ensure_font_registered(fonts_dir: Path) -> str:
    global _FONTS_REGISTERED
    if _FONTS_REGISTERED:
        return FONT_REGULAR

    font_path = fonts_dir / "DejaVuSans.ttf"
    if font_path.exists():
        pdfmetrics.registerFont(TTFont(FONT_REGULAR, str(font_path)))
        _FONTS_REGISTERED = True
        return FONT_REGULAR
    return "Helvetica"


def calculate_a4_grid(
    width_mm: float,
    height_mm: float,
    margin_mm: float,
    gap_mm: float,
) -> tuple[int, int, int]:
    """Return (cols, rows, per_page) that fit on an A4 sheet (210x297 mm)."""
    usable_w = A4_WIDTH_MM - 2 * margin_mm
    usable_h = A4_HEIGHT_MM - 2 * margin_mm
    cols = math.floor((usable_w + gap_mm) / (width_mm + gap_mm))
    rows = math.floor((usable_h + gap_mm) / (height_mm + gap_mm))
    cols = max(0, cols)
    rows = max(0, rows)
    return cols, rows, cols * rows


def _format_int(value: int | None) -> str | None:
    if value is None:
        return None
    return f"{value:,}".replace(",", " ")


def _build_context(item: TagRenderItem) -> dict[str, str | None]:
    currency_symbol = "₸" if item.currency.upper() == "KZT" else item.currency
    effective_price = (
        item.price_with_tariff
        if item.price_with_tariff is not None
        else item.price_without_tariff
    )
    return {
        "name": item.name,
        "currency": item.currency,
        "currency_symbol": currency_symbol,
        "price_without_tariff": _format_int(item.price_without_tariff),
        "price_with_tariff": _format_int(effective_price),
        "installment_monthly": _format_int(item.installment_monthly),
        "installment_months": (
            str(item.installment_months)
            if item.installment_months is not None
            else None
        ),
        "tariff_name": item.tariff_name,
        "tariff_minutes": (
            str(item.tariff_minutes) if item.tariff_minutes is not None else None
        ),
        "tariff_internet_gb": (
            str(item.tariff_internet_gb)
            if item.tariff_internet_gb is not None
            else None
        ),
        "qr_data": item.qr_data,
    }


def _render_text_template(
    template_str: str,
    context: dict[str, str | None],
    hide_if_empty: bool,
) -> str | None:
    formatter = string.Formatter()
    parts: list[str] = []
    for literal, field_name, _format_spec, _conversion in formatter.parse(
        template_str
    ):
        parts.append(literal)
        if field_name is not None:
            val = context.get(field_name)
            if val is None or val == "":
                if hide_if_empty:
                    return None
                parts.append("")
            else:
                parts.append(val)
    result = "".join(parts).strip()
    return result if result else None


def _wrap_lines(
    text: str,
    font_name: str,
    font_size: float,
    max_width_pt: float,
) -> list[str]:
    words = text.split()
    if not words:
        return []

    lines: list[str] = []
    current = words[0]
    for word in words[1:]:
        candidate = f"{current} {word}"
        if pdfmetrics.stringWidth(candidate, font_name, font_size) <= max_width_pt:
            current = candidate
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines


def _draw_tag(
    c: canvas.Canvas,
    template: TemplateCreate | TemplateResponse,
    item: TagRenderItem,
    cell_x_mm: float,
    cell_y_mm: float,
    font_name: str,
    qr_cache: dict[str, ImageReader],
) -> None:
    context = _build_context(item)

    tag_left = cell_x_mm * mm
    tag_bottom = (A4_HEIGHT_MM - cell_y_mm - template.height_mm) * mm
    tag_w = template.width_mm * mm
    tag_h = template.height_mm * mm

    # Background and cut-line border
    c.saveState()
    c.setFillColor(colors.HexColor(template.background_color))
    c.setStrokeColor(colors.HexColor(template.border_color))
    c.setLineWidth(0.6)
    c.rect(tag_left, tag_bottom, tag_w, tag_h, stroke=1, fill=1)
    c.restoreState()

    for element in template.elements:
        if isinstance(element, RectElement):
            x = (cell_x_mm + element.x_mm) * mm
            y = (
                A4_HEIGHT_MM - cell_y_mm - element.y_mm - element.height_mm
            ) * mm
            w = element.width_mm * mm
            h = element.height_mm * mm

            c.saveState()
            c.setFillColor(colors.HexColor(element.fill_color))
            has_stroke = element.stroke_color is not None
            if has_stroke and element.stroke_color is not None:
                c.setStrokeColor(colors.HexColor(element.stroke_color))
                c.setLineWidth(0.5)
            if element.radius_mm > 0:
                c.roundRect(
                    x,
                    y,
                    w,
                    h,
                    element.radius_mm * mm,
                    stroke=int(has_stroke),
                    fill=1,
                )
            else:
                c.rect(x, y, w, h, stroke=int(has_stroke), fill=1)
            c.restoreState()

        elif isinstance(element, TextElement):
            rendered = _render_text_template(
                element.template, context, element.hide_if_empty
            )
            if not rendered:
                continue

            max_w_pt = element.width_mm * mm
            max_h_pt = element.height_mm * mm
            line_height = element.font_size * 1.2
            max_lines = max(1, int(max_h_pt // line_height))
            lines = _wrap_lines(
                rendered, font_name, element.font_size, max_w_pt
            )[:max_lines]

            c.saveState()
            c.setFillColor(colors.HexColor(element.color))
            c.setFont(font_name, element.font_size)

            top_y_pt = (A4_HEIGHT_MM - cell_y_mm - element.y_mm) * mm
            for line_idx, line in enumerate(lines):
                baseline_y = (
                    top_y_pt
                    - element.font_size * 0.9
                    - line_idx * line_height
                )
                if element.align == "center":
                    x_pt = (
                        cell_x_mm + element.x_mm + element.width_mm / 2
                    ) * mm
                    c.drawCentredString(x_pt, baseline_y, line)
                elif element.align == "right":
                    x_pt = (cell_x_mm + element.x_mm + element.width_mm) * mm
                    c.drawRightString(x_pt, baseline_y, line)
                else:
                    x_pt = (cell_x_mm + element.x_mm) * mm
                    c.drawString(x_pt, baseline_y, line)
            c.restoreState()

        elif isinstance(element, QrElement):
            qr_value = context.get(element.field)
            if not qr_value:
                continue

            qr_reader = qr_cache.get(qr_value)
            if qr_reader is None:
                qr_reader = generate_qr_image_reader(qr_value)
                qr_cache[qr_value] = qr_reader

            x = (cell_x_mm + element.x_mm) * mm
            y = (
                A4_HEIGHT_MM - cell_y_mm - element.y_mm - element.size_mm
            ) * mm
            size = element.size_mm * mm
            c.drawImage(
                qr_reader,
                x,
                y,
                width=size,
                height=size,
                preserveAspectRatio=True,
                mask="auto",
            )


def render_price_tags_pdf(
    template: TemplateCreate | TemplateResponse,
    items: list[tuple[TagRenderItem, int]],
    fonts_dir: Path,
) -> bytes:
    """Render all requested price tag copies onto A4 pages and return PDF bytes."""
    cols, rows, per_page = calculate_a4_grid(
        width_mm=template.width_mm,
        height_mm=template.height_mm,
        margin_mm=template.margin_mm,
        gap_mm=template.gap_mm,
    )
    if per_page <= 0:
        raise ValueError("Template does not fit on an A4 page")

    font_name = _ensure_font_registered(fonts_dir)

    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    c.setTitle(f"Price Tags — {template.name}")

    qr_cache: dict[str, ImageReader] = {}
    tag_index = 0

    for item, copies in items:
        for _ in range(copies):
            slot = tag_index % per_page
            if tag_index > 0 and slot == 0:
                c.showPage()

            col = slot % cols
            row = slot // cols
            cell_x = template.margin_mm + col * (
                template.width_mm + template.gap_mm
            )
            cell_y = template.margin_mm + row * (
                template.height_mm + template.gap_mm
            )

            _draw_tag(
                c=c,
                template=template,
                item=item,
                cell_x_mm=cell_x,
                cell_y_mm=cell_y,
                font_name=font_name,
                qr_cache=qr_cache,
            )
            tag_index += 1

    c.showPage()
    c.save()
    return buffer.getvalue()
