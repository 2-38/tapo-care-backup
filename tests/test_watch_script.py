import importlib.util
from pathlib import Path

import requests


_SCRIPT_PATH = Path(__file__).resolve().parents[1] / "scripts" / "tapo_care_watch.py"


def _load_watch_script():
    spec = importlib.util.spec_from_file_location("tapo_care_watch_script", _SCRIPT_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_watch_script_stays_silent_for_transient_network_errors(monkeypatch, capsys):
    script = _load_watch_script()

    def raise_timeout():
        raise requests.exceptions.ConnectTimeout("temporary connect timeout")

    monkeypatch.setattr(script, "run_watch_once", raise_timeout)

    assert script.main() == 0
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == ""


def test_watch_script_reports_bad_page_size_without_printing_its_value(monkeypatch, capsys):
    script = _load_watch_script()
    monkeypatch.setenv("TAPO_WATCH_PAGE_SIZE", "invalid-input")
    monkeypatch.setattr(script, "run_watch_once", script.settings_from_env)

    assert script.main() == 0
    output = capsys.readouterr().out
    assert "TAPO_WATCH_PAGE_SIZE" in output
    assert "invalid-input" not in output


def test_watch_script_reports_bad_days_and_timezone_without_printing_values(monkeypatch, capsys):
    script = _load_watch_script()
    monkeypatch.setattr(script, "run_watch_once", script.settings_from_env)

    for env_name, bad_value in [
        ("TAPO_WATCH_DAYS", "bad-days-secret"),
        ("TAPO_WATCH_MAX_ATTACHMENTS", "-5"),
        ("TAPO_WATCH_TIMEZONE", "Secret/Zone"),
    ]:
        monkeypatch.setenv(env_name, bad_value)
        assert script.main() == 0
        output = capsys.readouterr().out
        assert env_name in output
        assert bad_value not in output
        monkeypatch.delenv(env_name)


def test_watch_script_reports_invalid_session_cache_with_actionable_guidance(monkeypatch, capsys):
    script = _load_watch_script()

    def raise_cache_error():
        raise script.SessionCacheError("Invalid session cache: invalid region")

    monkeypatch.setattr(script, "run_watch_once", raise_cache_error)

    assert script.main() == 0
    output = capsys.readouterr().out
    assert "Invalid session cache: invalid region" in output
    assert "tapo-care-backup login" in output
