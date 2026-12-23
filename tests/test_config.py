import json
import stat

import pytest

from tapo_care_backup.config import SessionCacheError, StoredSession, load_session, save_session


def test_save_session_writes_user_only_permissions(tmp_path):
    path = tmp_path / "config.json"
    session = StoredSession(token="token", email="kan@example.com", region="aps1", app_server_url="https://aps1-app-server.iot.i.tplinknbu.com")

    save_session(session, path)

    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert json.loads(path.read_text())["token"] == "token"
    assert load_session(path) == session


def test_save_session_ignores_predictable_tmp_symlink_and_writes_0600_from_creation(tmp_path):
    path = tmp_path / "config.json"
    decoy = tmp_path / "decoy.txt"
    decoy.write_text("untouched", encoding="utf-8")
    predictable_tmp = path.with_suffix(path.suffix + ".tmp")
    predictable_tmp.symlink_to(decoy)

    session = StoredSession(token="secret-token-value", email="kan@example.com", region="aps1")
    save_session(session, path)

    assert decoy.read_text(encoding="utf-8") == "untouched"
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert load_session(path) == session


@pytest.mark.parametrize(
    "payload",
    [
        "{",
        "[]",
        "{}",
        '{"token": ""}',
        '{"token": "   "}',
        '{"token": 123}',
        '{"token": "tok_123", "region": "evil.example/#"}',
        '{"token": "tok_123", "region": ""}',
        '{"token": "tok_123", "region": 42}',
    ],
)
def test_load_session_rejects_malformed_cache(tmp_path, payload):
    path = tmp_path / "config.json"
    path.write_text(payload, encoding="utf-8")
    with pytest.raises(SessionCacheError, match="session"):
        load_session(path)
