import re

import httpx

from src.core.config import get_settings


async def _login_admin(client: httpx.AsyncClient) -> None:
    settings = get_settings()
    resp = await client.post(
        "/auth/login",
        json={
            "email": settings.admin.email,
            "password": settings.admin.password.get_secret_value(),
        },
    )
    assert resp.status_code == 200


def _count_pdf_pages(pdf_bytes: bytes) -> int:
    # ReportLab writes "/Type /Page\n" for each page and "/Type /Pages" once.
    return len(re.findall(rb"/Type\s*/Page(?!s)", pdf_bytes))


async def test_create_product_without_qr_and_tariff_without_surcharge(
    client: httpx.AsyncClient,
):
    await _login_admin(client)

    prod_resp = await client.post(
        "/products",
        json={
            "slug": "iphone-14-pro",
            "name": "iPhone 14 Pro 256 GB",
            "price_without_tariff": 680000,
        },
    )
    assert prod_resp.status_code == 201
    prod = prod_resp.json()
    assert prod["qr_data"] is None
    assert prod["currency"] == "KZT"

    tariff_resp = await client.post(
        "/tariffs",
        json={
            "name": "Свободный 30 ГБ",
            "minutes_to_other_networks": 120,
            "internet_gb": 30,
        },
    )
    assert tariff_resp.status_code == 201
    tariff = tariff_resp.json()
    assert tariff["price_surcharge"] == 0


async def test_seed_templates_loaded_and_custom_template_validation(
    client: httpx.AsyncClient,
):
    await _login_admin(client)

    templates_resp = await client.get("/templates")
    assert templates_resp.status_code == 200
    templates = templates_resp.json()
    assert len(templates) >= 2
    names = {t["name"] for t in templates}
    assert "Activ Стандарт 64×92" in names
    assert "Компакт Горизонтальный 95×65" in names

    # Rejects template that does not fit on A4 (width + 2*margin > 210)
    bad_resp = await client.post(
        "/templates",
        json={
            "name": "Too Wide",
            "width_mm": 205,
            "height_mm": 80,
            "margin_mm": 10,
            "elements": [
                {
                    "type": "text",
                    "x_mm": 2,
                    "y_mm": 2,
                    "width_mm": 50,
                    "height_mm": 10,
                    "template": "{name}",
                }
            ],
        },
    )
    assert bad_resp.status_code == 422


async def test_generate_pdf_by_product_and_tariff_with_multipage_overflow(
    client: httpx.AsyncClient,
):
    await _login_admin(client)

    templates = (await client.get("/templates")).json()
    # 64x92 fits 3x3 = 9 tags per A4 sheet
    std_template = next(
        t for t in templates if t["name"] == "Activ Стандарт 64×92"
    )

    product = (
        await client.post(
            "/products",
            json={
                "slug": "iphone-14-pro",
                "name": "Apple iPhone 14 Pro 256 GB Deep Purple",
                "price_without_tariff": 680000,
            },
        )
    ).json()
    tariff = (
        await client.post(
            "/tariffs",
            json={
                "name": "Activ 30 ГБ",
                "minutes_to_other_networks": 120,
                "internet_gb": 30,
            },
        )
    ).json()

    # 10 copies on 9-per-page template -> must generate exactly 2 A4 pages
    pdf_resp = await client.post(
        "/price-tags/pdf",
        json={
            "template_id": std_template["id"],
            "items": [
                {
                    "product_id": product["id"],
                    "tariff_id": tariff["id"],
                    "installment_months": 12,
                    "copies": 10,
                }
            ],
        },
    )
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"] == "application/pdf"
    assert pdf_resp.content.startswith(b"%PDF-")
    assert _count_pdf_pages(pdf_resp.content) == 2


async def test_generate_pdf_from_inline_sample_and_qr_png_and_limits(
    client: httpx.AsyncClient,
):
    await _login_admin(client)

    templates = (await client.get("/templates")).json()
    template_id = templates[0]["id"]

    # Inline payload in exact samples/products.json shape
    inline_pdf = await client.post(
        "/price-tags/pdf",
        json={
            "template_id": template_id,
            "items": [
                {
                    "product": {
                        "id": "samsung-galaxy-s25-fe-128-white",
                        "name": "Samsung Galaxy S25 FE 5G White, 128 GB",
                        "currency": "KZT",
                        "price_without_tariff": 414990,
                        "price_with_tariff": 414996,
                        "installment": {"monthly_payment": 69166, "months": 6},
                        "tariff": {
                            "minutes_to_other_networks": 120,
                            "internet_gb": 30,
                        },
                        "qr_data": "https://activ.kz/shop/shorturl/yvFZiX/",
                    },
                    "copies": 3,
                }
            ],
        },
    )
    assert inline_pdf.status_code == 200
    assert inline_pdf.content.startswith(b"%PDF-")
    assert _count_pdf_pages(inline_pdf.content) == 1

    # QR endpoint returns valid PNG
    qr_resp = await client.get(
        "/price-tags/qr",
        params={"data": "https://activ.kz/shop/shorturl/yvFZiX/"},
    )
    assert qr_resp.status_code == 200
    assert qr_resp.headers["content-type"] == "image/png"
    assert qr_resp.content.startswith(b"\x89PNG\r\n\x1a\n")

    # Exceeding max_copies_per_item (500) -> 400
    too_many = await client.post(
        "/price-tags/pdf",
        json={
            "template_id": template_id,
            "items": [
                {
                    "product": {
                        "name": "Test Phone",
                        "price_without_tariff": 100000,
                    },
                    "copies": 501,
                }
            ],
        },
    )
    assert too_many.status_code == 400
