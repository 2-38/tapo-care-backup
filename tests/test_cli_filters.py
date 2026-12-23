import pytest

from tapo_care_backup.cli import _parser, main


@pytest.mark.parametrize("command", ["list", "download"])
@pytest.mark.parametrize(
    ("option", "value"),
    [("--days", "-1"), ("--page-size", "0"), ("--timezone", "Invalid/Zone")],
)
def test_invalid_video_filters_fail_during_argument_parsing(command, option, value, capsys):
    with pytest.raises(SystemExit) as error:
        _parser().parse_args([command, option, value])

    assert error.value.code == 2
    assert option in capsys.readouterr().err


def test_today_only_filter_and_explicit_timezone_are_preserved():
    args = _parser().parse_args(["list", "--days", "0", "--timezone", "UTC", "--page-size", "1"])

    assert (args.days, args.timezone, args.page_size) == (0, "UTC", 1)


@pytest.mark.parametrize("bad_region", ["evil.example/#", "aps1@attacker.test", "bad/region", ""])
def test_doctor_rejects_invalid_region_during_argument_parsing(bad_region, capsys):
    with pytest.raises(SystemExit) as error:
        _parser().parse_args(["doctor", "--region", bad_region])

    assert error.value.code == 2
    assert "--region" in capsys.readouterr().err


def test_doctor_normalizes_valid_region():
    args = _parser().parse_args(["doctor", "--region", " EUW1 "])

    assert args.region == "euw1"


@pytest.mark.parametrize(
    "argv",
    [
        ["devices"],
        ["list", "--device-id", "cam-1"],
        ["download", "--device-id", "cam-1"],
    ],
)
@pytest.mark.parametrize(
    "payload",
    [
        '{"token": "tok_123", "region": ""}',
        '{"token": "tok_123", "region": "evil.example/#"}',
        "{not-json",
    ],
)
def test_main_handles_invalid_session_cache_with_login_guidance(tmp_path, argv, payload, capsys):
    session_path = tmp_path / "session.json"
    session_path.write_text(payload, encoding="utf-8")

    code = main(["--config", str(session_path), *argv])

    assert code == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "tapo-care-backup login" in captured.err
    assert "Invalid session cache" in captured.err


def test_download_does_not_leave_truncated_clip_when_save_fails(tmp_path, monkeypatch):
    import os

    import tapo_care_backup.cli as cli
    from tapo_care_backup.video_index import DownloadCandidate

    clip = DownloadCandidate(
        "cam", "2026-06-20 12:00:00", "https://example.test/a.ts", None, "cam/2026-06-20/a.ts", ("MOTION",)
    )

    class FakeCare:
        def __init__(self, session):
            pass

        def iter_video_pages(self, device_id, start, end, page_size):
            yield {"total": 1}

        def download_bytes(self, url):
            return b"full-clip"

    real_replace = os.replace

    def flaky_replace(src, dst, *args, **kwargs):
        if str(dst).endswith(".ts"):
            raise OSError("simulated crash before the clip was committed")
        return real_replace(src, dst, *args, **kwargs)

    monkeypatch.setattr(cli, "load_session", lambda path: object())
    monkeypatch.setattr(cli, "TapoCareClient", FakeCare)
    monkeypatch.setattr(cli, "iter_download_candidates", lambda payload, alias: [clip])
    monkeypatch.setattr(os, "replace", flaky_replace)
    out_dir = tmp_path / "out"

    with pytest.raises(OSError, match="simulated crash"):
        main(["download", "--device-id", "cam-1", "--path", str(out_dir)])

    assert not (out_dir / clip.relative_path).exists()
    assert list(out_dir.rglob("*.tmp")) == []
