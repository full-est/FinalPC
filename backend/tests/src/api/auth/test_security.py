from datetime import timedelta

import pytest

from src.api.auth.exceptions import InvalidTokenError
from src.api.auth.security import PasswordHasher, TokenManager, TokenType


def test_password_hash_roundtrip(hasher: PasswordHasher) -> None:
    hashed = hasher.hash("s3cret-password")
    assert hashed != "s3cret-password"
    assert hasher.verify("s3cret-password", hashed)
    assert not hasher.verify("wrong-password", hashed)


def test_verify_with_garbage_hash_returns_false(hasher: PasswordHasher) -> None:
    assert not hasher.verify("password", "not-a-bcrypt-hash")


def test_token_roundtrip(token_manager: TokenManager) -> None:
    token = token_manager.create_token(42, TokenType.ACCESS)
    payload = token_manager.decode(token, TokenType.ACCESS)
    assert payload.user_id == 42
    assert payload.token_type is TokenType.ACCESS


def test_refresh_token_is_not_accepted_as_access(token_manager: TokenManager) -> None:
    token = token_manager.create_token(1, TokenType.REFRESH)
    with pytest.raises(InvalidTokenError):
        token_manager.decode(token, TokenType.ACCESS)


def test_expired_token_is_rejected() -> None:
    manager = TokenManager("test-secret-key-with-enough-length-32b", "HS256", timedelta(seconds=-1), timedelta(days=1))
    token = manager.create_token(1, TokenType.ACCESS)
    with pytest.raises(InvalidTokenError):
        manager.decode(token, TokenType.ACCESS)


def test_token_signed_with_other_key_is_rejected(token_manager: TokenManager) -> None:
    other = TokenManager("another-secret-key-with-enough-len-32b", "HS256", timedelta(minutes=5), timedelta(days=1))
    with pytest.raises(InvalidTokenError):
        token_manager.decode(other.create_token(1, TokenType.ACCESS), TokenType.ACCESS)
