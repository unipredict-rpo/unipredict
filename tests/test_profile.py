"""Enotski testi profila brez poseganja v projektno bazo."""
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from app.services import profile
from app.services.auth import AuthError, SessionUser

OLD = "staro-testno-geslo"
NEW = "novo-testno-geslo"


@pytest.fixture
def account(monkeypatch):
    user = SimpleNamespace(id=1, email="ema@example.org", username="ema",
                           role="student", faculty_id=2, password_hash="unused")
    session = Mock()
    session.scalar.return_value = None
    monkeypatch.setattr(profile, "current_user", SessionUser(user))
    monkeypatch.setattr(profile, "db", SimpleNamespace(
        session=session, select=profile.db.select
    ))
    return user, session


@pytest.mark.parametrize("data", [None, {"username": "drugi"}])
def test_anonymous(monkeypatch, data):
    monkeypatch.setattr(profile, "current_user", SimpleNamespace(is_authenticated=False))
    with pytest.raises(AuthError) as err:
        if data is None:
            profile.get_profile()
        else:
            profile.update_profile(data)
    assert err.value.status_code == 401


def test_read(account):
    user, _ = account
    assert profile.get_profile() == {
        "id": 1, "username": "ema", "email": user.email,
        "role": user.role, "faculty_id": 2
    }


def test_username(account):
    user, session = account
    result = profile.update_profile({"username": "  Čebelica_2 "})
    assert result["username"] == user.username == "čebelica_2"
    assert profile.current_user.username == user.username
    session.commit.assert_called_once()


@pytest.mark.parametrize("data", [
    {}, None, {"role": "admin"}, {"id": 2}, {"username": None},
    {"username": "ab"}, {"username": "a" * 21}, {"username": "a b"},
    {"current_password": OLD}, {"new_password": NEW},
    {"current_password": OLD, "new_password": "kratko"},
    {"current_password": OLD, "new_password": " " * 15},
    {"current_password": OLD, "new_password": "a" * 129},
])
def test_invalid(account, data):
    user, session = account
    with pytest.raises(AuthError):
        profile.update_profile(data)
    session.commit.assert_not_called()
    assert user.username == "ema"


def test_duplicate(account):
    _, session = account
    session.scalar.return_value = 2
    with pytest.raises(AuthError) as err:
        profile.update_profile({"username": "zaseden"})
    assert err.value.status_code == 409
    session.commit.assert_not_called()


def test_concurrent_duplicate(account):
    _, session = account
    session.scalar.side_effect = [None, 2]
    session.commit.side_effect = IntegrityError("UPDATE", {}, Exception())
    with pytest.raises(AuthError) as err:
        profile.update_profile({"username": "zaseden"})
    assert err.value.status_code == 409
    session.rollback.assert_called_once()


def test_wrong_password_changes_nothing(account):
    user, session = account
    original = user.password_hash = generate_password_hash(OLD)
    with pytest.raises(AuthError):
        profile.update_profile({"username": "nova", "current_password": "napaka",
                                "new_password": NEW})
    assert user.username == "ema"
    assert user.password_hash == original
    session.commit.assert_not_called()


def test_password(account):
    user, session = account
    user.password_hash = generate_password_hash(OLD)
    result = profile.update_profile({"current_password": OLD, "new_password": NEW})
    assert check_password_hash(user.password_hash, NEW)
    assert not check_password_hash(user.password_hash, OLD)
    assert "password_hash" not in result
    session.commit.assert_called_once()
