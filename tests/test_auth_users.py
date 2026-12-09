from datetime import timedelta

import httpx
import jwt
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.auth.seed import seed_admin
from src.core.config import get_settings
from src.users.model import User, UserRole
from src.utils import jwt as jwt_utils


async def test_register_success_and_email_normalization(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
):
    response = await client.post(
        "/auth/register",
        json={
            "email": "  New.User@Example.COM  ",
            "password": "StrongPassword1",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "new.user@example.com"
    assert data["role"] == UserRole.USER.value
    assert data["is_active"] is True
    assert isinstance(data["id"], int)
    assert "password_hash" not in data
    assert "password" not in data

    # Verify stored hash is Argon2id and not plaintext
    stmt = select(User).where(User.email == "new.user@example.com")
    user = (await db_session.execute(stmt)).scalar_one()
    assert user.password_hash != "StrongPassword1"
    assert user.password_hash.startswith("$argon2id$")


async def test_register_duplicate_email_returns_409(client: httpx.AsyncClient):
    payload = {"email": "dup@example.com", "password": "StrongPassword1"}
    first = await client.post("/auth/register", json=payload)
    assert first.status_code == 201

    # Duplicate with different case should also conflict
    second = await client.post(
        "/auth/register",
        json={"email": "DUP@EXAMPLE.COM", "password": "StrongPassword1"},
    )
    assert second.status_code == 409


async def test_register_rejects_role_field(client: httpx.AsyncClient):
    response = await client.post(
        "/auth/register",
        json={
            "email": "hacker@example.com",
            "password": "StrongPassword1",
            "role": "admin",
        },
    )
    assert response.status_code == 422


@pytest.mark.parametrize(
    "bad_password",
    [
        "Short1A",  # < 8 chars
        "alllowercase1",  # no uppercase
        "ALLUPPERCASE1",  # no lowercase
        "NoDigitsHere",  # no digit
        "A1a" + "x" * 126,  # > 128 chars
    ],
)
async def test_register_password_validation(
    client: httpx.AsyncClient,
    bad_password: str,
):
    response = await client.post(
        "/auth/register",
        json={"email": "passcheck@example.com", "password": bad_password},
    )
    assert response.status_code == 422


async def test_login_success_sets_httponly_cookie_and_valid_jwt(
    client: httpx.AsyncClient,
):
    reg = await client.post(
        "/auth/register",
        json={"email": "user@example.com", "password": "StrongPassword1"},
    )
    assert reg.status_code == 201
    user_id = reg.json()["id"]

    # Login with mixed-case email
    login_resp = await client.post(
        "/auth/login",
        json={"email": "USER@Example.com", "password": "StrongPassword1"},
    )
    assert login_resp.status_code == 200
    body = login_resp.json()
    assert "message" in body
    assert "password_hash" not in body

    # Verify cookies: only access_token, no refresh_token
    assert "access_token" in login_resp.cookies
    assert "refresh_token" not in login_resp.cookies

    set_cookie_header = login_resp.headers.get("set-cookie", "").lower()
    assert "httponly" in set_cookie_header
    assert "samesite=lax" in set_cookie_header
    assert "max-age=900" in set_cookie_header

    # Inspect JWT claims: sub (str), type="access", exp, iat; NO role
    token = login_resp.cookies["access_token"]
    payload = jwt_utils.decode_jwt(token)
    assert payload["sub"] == str(user_id)
    assert payload["type"] == "access"
    assert "exp" in payload
    assert "iat" in payload
    assert "role" not in payload
    assert "password" not in payload


async def test_login_wrong_email_and_wrong_password_same_401(
    client: httpx.AsyncClient,
):
    await client.post(
        "/auth/register",
        json={"email": "real@example.com", "password": "StrongPassword1"},
    )

    wrong_email = await client.post(
        "/auth/login",
        json={"email": "ghost@example.com", "password": "StrongPassword1"},
    )
    wrong_password = await client.post(
        "/auth/login",
        json={"email": "real@example.com", "password": "WrongPassword1"},
    )

    assert wrong_email.status_code == 401
    assert wrong_password.status_code == 401
    assert wrong_email.json() == wrong_password.json()


async def test_inactive_user_cannot_login_or_access_me(
    client: httpx.AsyncClient,
    test_session_factory: async_sessionmaker[AsyncSession],
):
    reg = await client.post(
        "/auth/register",
        json={"email": "inactive@example.com", "password": "StrongPassword1"},
    )
    user_id = reg.json()["id"]

    # First login while active to capture a valid cookie
    login_ok = await client.post(
        "/auth/login",
        json={"email": "inactive@example.com", "password": "StrongPassword1"},
    )
    assert login_ok.status_code == 200

    # Deactivate user in DB
    async with test_session_factory() as session:
        user = await session.get(User, user_id)
        assert user is not None
        user.is_active = False
        await session.commit()

    # Existing valid cookie must now be rejected with 401
    me_resp = await client.get("/users/me")
    assert me_resp.status_code == 401

    # Fresh login attempt must also fail with 401
    login_fail = await client.post(
        "/auth/login",
        json={"email": "inactive@example.com", "password": "StrongPassword1"},
    )
    assert login_fail.status_code == 401


async def test_users_me_with_and_without_cookie_and_logout(
    client: httpx.AsyncClient,
):
    # Without cookie -> 401
    unauth = await client.get("/users/me")
    assert unauth.status_code == 401

    await client.post(
        "/auth/register",
        json={"email": "me@example.com", "password": "StrongPassword1"},
    )
    login_resp = await client.post(
        "/auth/login",
        json={"email": "me@example.com", "password": "StrongPassword1"},
    )
    assert login_resp.status_code == 200

    # With cookie -> 200
    me_resp = await client.get("/users/me")
    assert me_resp.status_code == 200
    data = me_resp.json()
    assert data["email"] == "me@example.com"
    assert data["role"] == "user"
    assert "password_hash" not in data

    # Logout removes cookie -> subsequent /users/me returns 401
    logout_resp = await client.post("/auth/logout")
    assert logout_resp.status_code == 200

    after_logout = await client.get("/users/me")
    assert after_logout.status_code == 401


async def test_expired_and_malformed_tokens_return_401(
    client: httpx.AsyncClient,
):
    reg = await client.post(
        "/auth/register",
        json={"email": "tokentest@example.com", "password": "StrongPassword1"},
    )
    user_id = reg.json()["id"]

    # Expired token
    expired_token = jwt_utils.encode_jwt(
        {"sub": str(user_id), "type": "access"},
        expire_timedelta=timedelta(seconds=-10),
    )
    client.cookies.set("access_token", expired_token)
    resp_expired = await client.get("/users/me")
    assert resp_expired.status_code == 401

    # Tampered / malformed token
    client.cookies.set("access_token", "not.a.valid.jwt.token")
    resp_malformed = await client.get("/users/me")
    assert resp_malformed.status_code == 401

    # Signed with wrong algorithm / secret (algorithm confusion check)
    wrong_secret_token = jwt.encode(
        {"sub": str(user_id), "type": "access", "exp": 9999999999, "iat": 1},
        "completely-wrong-secret-key-32-bytes",
        algorithm="HS256",
    )
    client.cookies.set("access_token", wrong_secret_token)
    resp_wrong_sig = await client.get("/users/me")
    assert resp_wrong_sig.status_code == 401

    # Non-integer sub
    bad_sub_token = jwt_utils.encode_jwt(
        {"sub": "not-an-int", "type": "access"},
    )
    client.cookies.set("access_token", bad_sub_token)
    resp_bad_sub = await client.get("/users/me")
    assert resp_bad_sub.status_code == 401


async def test_get_users_forbidden_for_regular_user_and_allowed_for_admin(
    client: httpx.AsyncClient,
):
    # Unauthenticated -> 401
    no_auth = await client.get("/users")
    assert no_auth.status_code == 401

    # Register & login regular user -> 403
    await client.post(
        "/auth/register",
        json={"email": "regular@example.com", "password": "StrongPassword1"},
    )
    login_user = await client.post(
        "/auth/login",
        json={"email": "regular@example.com", "password": "StrongPassword1"},
    )
    assert login_user.status_code == 200

    forbidden = await client.get("/users")
    assert forbidden.status_code == 403

    # Login seeded admin -> 200
    settings = get_settings()
    login_admin = await client.post(
        "/auth/login",
        json={
            "email": settings.admin.email,
            "password": settings.admin.password.get_secret_value(),
        },
    )
    assert login_admin.status_code == 200

    allowed = await client.get("/users")
    assert allowed.status_code == 200
    users = allowed.json()
    emails = {u["email"] for u in users}
    assert "admin@example.com" in emails
    assert "regular@example.com" in emails
    assert all("password_hash" not in u for u in users)


async def test_seed_admin_is_idempotent(
    test_app,
    test_session_factory: async_sessionmaker[AsyncSession],
):
    # Lifespan already seeded admin once; running seed_admin again should not duplicate
    async with test_session_factory() as session:
        admin_first = await seed_admin(session)
        admin_second = await seed_admin(session)
        assert admin_first.id == admin_second.id
        assert admin_first.role == UserRole.ADMIN
        assert admin_first.email == "admin@example.com"

        rows = (
            await session.execute(
                select(User).where(User.email == "admin@example.com")
            )
        ).scalars().all()
        assert len(rows) == 1


async def test_role_is_read_from_db_on_each_request(
    client: httpx.AsyncClient,
    test_session_factory: async_sessionmaker[AsyncSession],
):
    settings = get_settings()
    login_admin = await client.post(
        "/auth/login",
        json={
            "email": settings.admin.email,
            "password": settings.admin.password.get_secret_value(),
        },
    )
    assert login_admin.status_code == 200
    assert (await client.get("/users")).status_code == 200

    # Demote admin to regular user in DB while cookie is still valid
    async with test_session_factory() as session:
        admin = (
            await session.execute(
                select(User).where(User.email == "admin@example.com")
            )
        ).scalar_one()
        admin.role = UserRole.USER
        await session.commit()

    # Existing token must immediately get 403 because role is checked in DB
    demoted_resp = await client.get("/users")
    assert demoted_resp.status_code == 403
