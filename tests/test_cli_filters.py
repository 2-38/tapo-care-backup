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
