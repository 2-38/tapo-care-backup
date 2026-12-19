from tapo_care_backup.time_window import build_time_window


def test_build_time_window_uses_local_midnight_in_requested_timezone():
    start, end = build_time_window(days=1, timezone_name="Asia/Tokyo", now_iso="2026-06-20T15:30:00+09:00")

    assert start == "2026-06-19 00:00:00"
    assert end == "2026-06-21 00:00:00"


def test_today_only_converts_the_instant_before_selecting_the_local_year():
    start, end = build_time_window(days=0, timezone_name="Asia/Tokyo", now_iso="2026-12-31T15:00:00Z")

    assert start == "2027-01-01 00:00:00"
    assert end == "2027-01-02 00:00:00"


def test_today_only_tracks_local_midnights_across_both_dst_transitions():
    for instant, date, tomorrow in [
        ("2026-03-09T03:30:00Z", "2026-03-08", "2026-03-09"),
        ("2026-11-02T04:30:00Z", "2026-11-01", "2026-11-02"),
    ]:
        assert build_time_window(days=0, timezone_name="America/New_York", now_iso=instant) == (
            f"{date} 00:00:00",
            f"{tomorrow} 00:00:00",
        )
