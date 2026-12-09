import httpx
import pytest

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


async def _register_and_login_user(
    client: httpx.AsyncClient,
    email: str = "catalog.user@example.com",
) -> None:
    reg = await client.post(
        "/auth/register",
        json={"email": email, "password": "StrongPassword1"},
    )
    assert reg.status_code == 201
    login = await client.post(
        "/auth/login",
        json={"email": email, "password": "StrongPassword1"},
    )
    assert login.status_code == 200


async def test_catalog_requires_auth_and_enforces_admin_for_writes(
    client: httpx.AsyncClient,
):
    # Unauthenticated -> 401
    assert (await client.get("/tariffs")).status_code == 401
    assert (await client.get("/products")).status_code == 401
    assert (await client.get("/product-tariffs")).status_code == 401

    # Regular user can read (200), but cannot write (403)
    await _register_and_login_user(client)
    assert (await client.get("/tariffs")).status_code == 200
    assert (await client.get("/products")).status_code == 200
    assert (await client.get("/product-tariffs")).status_code == 200

    assert (
        await client.post(
            "/tariffs",
            json={
                "name": "Базовый",
                "minutes_to_other_networks": 120,
                "internet_gb": 30,
            },
        )
    ).status_code == 403
    assert (
        await client.post(
            "/products",
            json={
                "slug": "samsung-s25",
                "name": "Samsung S25",
                "price_without_tariff": 414990,
                "qr_data": "https://activ.kz/shop/shorturl/yvFZiX/",
            },
        )
    ).status_code == 403
    assert (
        await client.post(
            "/product-tariffs",
            json={"product_id": 1, "tariff_id": 1},
        )
    ).status_code == 403


async def test_tariffs_crud_duplicate_and_deactivation(
    client: httpx.AsyncClient,
):
    await _login_admin(client)

    create_resp = await client.post(
        "/tariffs",
        json={
            "name": "  Activ 30GB  ",
            "minutes_to_other_networks": 120,
            "internet_gb": 30,
            "price_surcharge": 6,
        },
    )
    assert create_resp.status_code == 201
    tariff = create_resp.json()
    assert tariff["name"] == "Activ 30GB"
    assert tariff["price_surcharge"] == 6
    assert tariff["is_active"] is True

    # Duplicate tariff name -> 409
    dup = await client.post(
        "/tariffs",
        json={
            "name": "Activ 30GB",
            "minutes_to_other_networks": 100,
            "internet_gb": 20,
        },
    )
    assert dup.status_code == 409

    # Update
    upd = await client.patch(
        f"/tariffs/{tariff['id']}",
        json={"internet_gb": 40},
    )
    assert upd.status_code == 200
    assert upd.json()["internet_gb"] == 40

    # Deactivate hides from active_only=true, visible in active_only=false
    deact = await client.delete(f"/tariffs/{tariff['id']}")
    assert deact.status_code == 200
    assert deact.json()["is_active"] is False

    active_list = (await client.get("/tariffs")).json()
    assert active_list == []

    all_list = (await client.get("/tariffs?active_only=false")).json()
    assert len(all_list) == 1


async def test_products_crud_slug_lookup_and_validation(
    client: httpx.AsyncClient,
):
    await _login_admin(client)

    create_resp = await client.post(
        "/products",
        json={
            "slug": "  Samsung-Galaxy-S25-FE-128-White ",
            "name": "Samsung Galaxy S25 FE 5G White, 128 GB",
            "currency": "kzt",
            "price_without_tariff": 414990,
            "qr_data": "https://activ.kz/shop/shorturl/yvFZiX/",
        },
    )
    assert create_resp.status_code == 201
    product = create_resp.json()
    assert product["slug"] == "samsung-galaxy-s25-fe-128-white"
    assert product["currency"] == "KZT"
    assert product["price_without_tariff"] == 414990

    # Duplicate slug -> 409
    dup = await client.post(
        "/products",
        json={
            "slug": "samsung-galaxy-s25-fe-128-white",
            "name": "Duplicate",
            "price_without_tariff": 100000,
            "qr_data": "https://activ.kz/x",
        },
    )
    assert dup.status_code == 409

    # Lookup by slug
    by_slug = await client.get(
        "/products/by-slug/SAMSUNG-GALAXY-S25-FE-128-WHITE"
    )
    assert by_slug.status_code == 200
    assert by_slug.json()["id"] == product["id"]

    # Invalid slug & non-positive price -> 422
    assert (
        await client.post(
            "/products",
            json={
                "slug": "bad slug!",
                "name": "Bad",
                "price_without_tariff": 1000,
                "qr_data": "https://activ.kz/x",
            },
        )
    ).status_code == 422
    assert (
        await client.post(
            "/products",
            json={
                "slug": "zero-price",
                "name": "Bad",
                "price_without_tariff": 0,
                "qr_data": "https://activ.kz/x",
            },
        )
    ).status_code == 422


async def test_product_tariffs_pricing_multiple_tariffs_and_deactivation(
    client: httpx.AsyncClient,
):
    await _login_admin(client)

    product = (
        await client.post(
            "/products",
            json={
                "slug": "samsung-galaxy-s25-fe-128-white",
                "name": "Samsung Galaxy S25 FE 5G White, 128 GB",
                "currency": "KZT",
                "price_without_tariff": 414990,
                "qr_data": "https://activ.kz/shop/shorturl/yvFZiX/",
            },
        )
    ).json()

    # Tariff 1: surcharge = 6 -> 414990 + 6 = 414996; / 6 = 69166 (exact match with sample!)
    tariff_1 = (
        await client.post(
            "/tariffs",
            json={
                "name": "Activ 30GB",
                "minutes_to_other_networks": 120,
                "internet_gb": 30,
                "price_surcharge": 6,
            },
        )
    ).json()

    # Tariff 2: surcharge = 0, installment 12 months -> ceil(414990 / 12) = 34583
    tariff_2 = (
        await client.post(
            "/tariffs",
            json={
                "name": "Activ 50GB",
                "minutes_to_other_networks": 250,
                "internet_gb": 50,
                "price_surcharge": 0,
            },
        )
    ).json()

    offer_1_resp = await client.post(
        "/product-tariffs",
        json={
            "product_id": product["id"],
            "tariff_id": tariff_1["id"],
            "installment_months": 6,
        },
    )
    assert offer_1_resp.status_code == 201
    offer_1 = offer_1_resp.json()
    assert offer_1["price_without_tariff"] == 414990
    assert offer_1["price_with_tariff"] == 414996
    assert offer_1["installment"] == {"monthly_payment": 69166, "months": 6}

    # Duplicate (product, tariff) link -> 409
    dup_offer = await client.post(
        "/product-tariffs",
        json={
            "product_id": product["id"],
            "tariff_id": tariff_1["id"],
            "installment_months": 6,
        },
    )
    assert dup_offer.status_code == 409

    # Attach second tariff to the same product with ceil rounding
    offer_2_resp = await client.post(
        "/product-tariffs",
        json={
            "product_id": product["id"],
            "tariff_id": tariff_2["id"],
            "installment_months": 12,
        },
    )
    assert offer_2_resp.status_code == 201
    offer_2 = offer_2_resp.json()
    assert offer_2["price_with_tariff"] == 414990
    assert offer_2["installment"] == {"monthly_payment": 34583, "months": 12}

    # Explicit price_with_tariff override via PATCH
    patched = await client.patch(
        f"/product-tariffs/{offer_2['id']}",
        json={"price_with_tariff": 420000},
    )
    assert patched.status_code == 200
    assert patched.json()["price_with_tariff"] == 420000
    assert patched.json()["installment"] == {
        "monthly_payment": 35000,
        "months": 12,
    }

    # Clearing override + clearing installment_months via PATCH
    cleared = await client.patch(
        f"/product-tariffs/{offer_2['id']}",
        json={"price_with_tariff": None, "installment_months": None},
    )
    assert cleared.status_code == 200
    assert cleared.json()["price_with_tariff"] == 414990
    assert cleared.json()["installment"] is None

    # Both offers are visible for the product
    offers_before = (
        await client.get(f"/product-tariffs?product_id={product['id']}")
    ).json()
    assert len(offers_before) == 2

    # Deactivate tariff_1 -> its offer automatically disappears from active offers
    assert (await client.delete(f"/tariffs/{tariff_1['id']}")).status_code == 200
    offers_after = (
        await client.get(f"/product-tariffs?product_id={product['id']}")
    ).json()
    assert [o["tariff_id"] for o in offers_after] == [tariff_2["id"]]

    # Cannot link an inactive tariff to a new product -> 400
    product_2 = (
        await client.post(
            "/products",
            json={
                "slug": "iphone-16-128-black",
                "name": "iPhone 16 128 GB Black",
                "price_without_tariff": 450000,
                "qr_data": "https://activ.kz/shop/iphone16",
            },
        )
    ).json()
    inactive_link = await client.post(
        "/product-tariffs",
        json={
            "product_id": product_2["id"],
            "tariff_id": tariff_1["id"],
        },
    )
    assert inactive_link.status_code == 400

    # Delete offer_2 and recreate the exact same (product, tariff) link -> 201
    del_resp = await client.delete(f"/product-tariffs/{offer_2['id']}")
    assert del_resp.status_code == 200
    recreate_resp = await client.post(
        "/product-tariffs",
        json={
            "product_id": product["id"],
            "tariff_id": tariff_2["id"],
            "installment_months": 6,
        },
    )
    assert recreate_resp.status_code == 201

    # Public product page works without auth and returns only active tariffs
    await client.post("/auth/logout")
    pub_resp = await client.get(f"/public/products/{product['slug']}")
    assert pub_resp.status_code == 200
    pub_data = pub_resp.json()
    assert pub_data["product"]["slug"] == product["slug"]
    assert pub_data["product"]["price_without_tariff"] == 414990
    assert len(pub_data["offers"]) == 1
    assert pub_data["offers"][0]["tariff"]["id"] == tariff_2["id"]


@pytest.mark.parametrize("endpoint", ["/tariffs/999", "/products/999", "/product-tariffs/999"])
async def test_missing_entities_return_404(
    client: httpx.AsyncClient,
    endpoint: str,
):
    await _login_admin(client)
    resp = await client.get(endpoint)
    assert resp.status_code == 404
