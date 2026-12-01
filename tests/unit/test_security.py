from datetime import timedelta

import jwt
import pytest

from app.core.config import get_settings
from app.core.database import utc_now
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_password_is_hashed_with_a_unique_salt():
    first, second = hash_password("secret123"), hash_password("secret123")
    assert "secret123" not in first
    assert first != second
    assert verify_password("secret123", first)
    assert not verify_password("autre", first)


def test_verification_fails_for_unknown_account():
    assert not verify_password("mot-de-passe-factice", None)


def test_token_round_trip():
    assert decode_access_token(create_access_token(42)) == 42


def test_expired_token_is_rejected():
    assert decode_access_token(create_access_token(42, timedelta(seconds=-1))) is None


def _claims(**overrides):
    return {"sub": "1", "iat": utc_now(), "exp": utc_now() + timedelta(hours=1), **overrides}


def test_token_signed_with_another_key_is_rejected():
    token = jwt.encode(_claims(), "une-autre-cle-0123456789-abcdefghij", algorithm="HS256")
    assert decode_access_token(token) is None


def test_unsigned_token_is_rejected():
    assert decode_access_token(jwt.encode(_claims(), None, algorithm="none")) is None


@pytest.mark.parametrize("token", ["", "abc", "a.b.c"])
def test_malformed_token_is_rejected(token):
    assert decode_access_token(token) is None


def test_invalid_claims_are_rejected():
    key = get_settings().secret_key.get_secret_value()
    non_numeric = jwt.encode(_claims(sub="abc"), key, algorithm="HS256")
    claims = _claims()
    del claims["exp"]
    without_expiry = jwt.encode(claims, key, algorithm="HS256")
    assert decode_access_token(non_numeric) is None
    assert decode_access_token(without_expiry) is None
