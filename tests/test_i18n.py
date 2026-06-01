from __future__ import annotations

from app import i18n


def test_normalize_lang_defaults_to_czech() -> None:
    assert i18n.normalize_lang(None) == "cs"
    assert i18n.normalize_lang("de") == "cs"
    assert i18n.normalize_lang("en") == "en"


def test_both_languages_share_the_same_keys() -> None:
    assert set(i18n.TRANSLATIONS["cs"]) == set(i18n.TRANSLATIONS["en"])


def test_translator_returns_localized_strings() -> None:
    cs = i18n.translator("cs")
    en = i18n.translator("en")
    assert cs("nav_dashboard") == "Dashboard"
    assert en("nav_article") == "Article"
    assert cs("nav_article") == "Článek"


def test_translator_falls_back_to_key() -> None:
    cs = i18n.translator("cs")
    assert cs("missing_key") == "missing_key"
