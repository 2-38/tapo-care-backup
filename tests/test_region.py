import pytest

from tapo_care_backup.region import (
    app_server_url_for_region,
    care_base_url,
    region_from_app_server_url,
    validate_region,
)


def test_region_from_app_server_url_extracts_known_prefixes():
    assert region_from_app_server_url("https://aps1-app-server.iot.i.tplinknbu.com") == "aps1"
    assert region_from_app_server_url("https://euw1-app-server.iot.i.tplinknbu.com") == "euw1"
    assert region_from_app_server_url("https://use1-app-cloudgateway.iot.i.tplinknbu.com") == "use1"


def test_region_from_app_server_url_defaults_to_aps1_for_missing_url():
    assert region_from_app_server_url(None) == "aps1"
    assert region_from_app_server_url("") == "aps1"


def test_region_from_app_server_url_ignores_embedded_query_or_path_urls():
    assert (
        region_from_app_server_url(
            "https://attacker.example/?next=https://euw1-app-server.iot.i.tplinknbu.com"
        )
        == "aps1"
    )


def test_care_base_url_builds_regional_tapo_care_host():
    assert care_base_url("aps1") == "https://aps1-app-tapo-care.i.tplinknbu.com"
    assert care_base_url(" EUW1 ") == "https://euw1-app-tapo-care.i.tplinknbu.com"
    assert care_base_url(None) == "https://aps1-app-tapo-care.i.tplinknbu.com"
    assert app_server_url_for_region("use1") == "https://use1-app-server.iot.i.tplinknbu.com"


@pytest.mark.parametrize(
    "bad_region",
    [
        "",
        "   ",
        "evil.example/#",
        "aps1@evil.example",
        "aps1/path",
        "aps1?x=1",
        "aps-1",
        "aps",
        "123",
        123,
    ],
)
def test_region_validation_rejects_injected_or_malformed_values(bad_region):
    with pytest.raises(ValueError, match="Invalid Tapo region"):
        validate_region(bad_region)
    with pytest.raises(ValueError, match="Invalid Tapo region"):
        care_base_url(bad_region)
    with pytest.raises(ValueError, match="Invalid Tapo region"):
        app_server_url_for_region(bad_region)
