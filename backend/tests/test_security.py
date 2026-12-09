"""Unit tests for security utilities."""
import pytest
from datetime import timedelta
from app.core.security import (
    hash_password, verify_password,
    create_access_token, create_refresh_token, decode_token,
)


class TestPasswordHashing:
    def test_hash_is_not_plain(self):
        plain = "MySecretPassword@123"
        hashed = hash_password(plain)
        assert hashed != plain
        assert hashed.startswith("$2b$")

    def test_verify_correct_password(self):
        plain = "CorrectPassword@1"
        hashed = hash_password(plain)
        assert verify_password(plain, hashed) is True

    def test_verify_wrong_password(self):
        hashed = hash_password("RightPassword@1")
        assert verify_password("WrongPassword@1", hashed) is False

    def test_hash_is_deterministically_different(self):
        """Same password should produce different hashes (bcrypt salting)."""
        pw = "SamePassword@1"
        h1 = hash_password(pw)
        h2 = hash_password(pw)
        assert h1 != h2
        assert verify_password(pw, h1) and verify_password(pw, h2)


class TestJWT:
    def test_access_token_round_trip(self):
        data = {"sub": "user@test.com", "role": "admin"}
        token = create_access_token(data)
        decoded = decode_token(token)
        assert decoded is not None
        assert decoded["sub"]  == "user@test.com"
        assert decoded["role"] == "admin"
        assert decoded["type"] == "access"

    def test_refresh_token_type(self):
        token = create_refresh_token({"sub": "user@test.com"})
        decoded = decode_token(token)
        assert decoded["type"] == "refresh"

    def test_expired_token_returns_none(self):
        token = create_access_token({"sub": "x"}, expires_delta=timedelta(seconds=-1))
        assert decode_token(token) is None

    def test_invalid_token_returns_none(self):
        assert decode_token("completely.invalid.token") is None
        assert decode_token("") is None

    def test_token_contains_expiry(self):
        token = create_access_token({"sub": "x"})
        decoded = decode_token(token)
        assert "exp" in decoded
