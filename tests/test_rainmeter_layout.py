"""Rainmeter skin template / layout smoke tests."""

from __future__ import annotations

from aurathemes.rainmeter import LEGACY_SUITES, SKIN_TEMPLATE, list_configs, slug


def test_skin_template_has_right_edge_windowx():
    assert "WORKAREAWIDTH" in SKIN_TEMPLATE
    assert "{slot}" in SKIN_TEMPLATE
    assert "WindowY=" in SKIN_TEMPLATE


def test_slug_stable():
    assert slug("keeper-Documents-0") == "KeeperDocuments0"
    assert slug("!!!") == "Folder"


def test_list_configs_orders_by_trailing_index(tmp_path, monkeypatch):
    suite = tmp_path / "AuraThemes"
    for name in ("CarpenterProjects7", "KeeperDocuments0", "LanternDownloads1"):
        (suite / name).mkdir(parents=True)
    monkeypatch.setattr(
        "aurathemes.rainmeter.skins_root",
        lambda cfg: suite,
    )
    assert list_configs({}) == [
        "KeeperDocuments0",
        "LanternDownloads1",
        "CarpenterProjects7",
    ]


def test_legacy_suite_name():
    assert "ChibiFolders" in LEGACY_SUITES


def test_format_skin_slot():
    ini = SKIN_TEMPLATE.format(
        label="Documents",
        target=r"C:\Users\x\Documents",
        count=12,
        size=110,
        slug="KeeperDocuments0",
        margin=28,
        top=48,
        gap=18,
        slot=2,
    )
    assert "(2 * (#Size# + #Gap#))" in ini
    assert "KeeperDocuments0" in ini
