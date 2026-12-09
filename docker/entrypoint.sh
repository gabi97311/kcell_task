#!/usr/bin/env sh
set -eu

# Generate ES256 (EC P-256) keypair automatically on first container start
python - <<'PY'
from pathlib import Path
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec

certs_dir = Path("/app/certs")
certs_dir.mkdir(parents=True, exist_ok=True)
priv_path = certs_dir / "private_key.pem"
pub_path = certs_dir / "public_key.pem"

if not priv_path.exists() or not pub_path.exists():
    private_key = ec.generate_private_key(ec.SECP256R1())
    priv_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    pub_pem = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    priv_path.write_bytes(priv_pem)
    pub_path.write_bytes(pub_pem)
    print("Generated ES256 JWT keypair in /app/certs")
PY

alembic upgrade head

exec uvicorn src.main:app --host 0.0.0.0 --port 8000
