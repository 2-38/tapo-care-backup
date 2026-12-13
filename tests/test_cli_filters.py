import pytest

from tapo_care_backup.cli import _parser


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
