import pytest
from pydantic import ValidationError

from lightlingo.languages import LanguageRegistry, load_registry


def test_default_config_loads():
    reg = load_registry()
    assert reg.get("dag") is not None
    assert reg.has_pair("en", "dag") and reg.has_pair("dag", "en")


def test_codes_not_marked_verified_yet():
    assert all(not l.codes_verified for l in load_registry().languages)


def test_duplicate_ids_rejected():
    lang = {"id": "en", "display_name": "English"}
    with pytest.raises(ValidationError):
        LanguageRegistry(languages=[lang, lang])


def test_unknown_language_in_pair_rejected():
    with pytest.raises(ValidationError):
        LanguageRegistry(
            languages=[{"id": "en", "display_name": "English"}],
            pairs=[{"source": "en", "target": "xx"}],
        )


def test_identical_source_target_rejected():
    with pytest.raises(ValidationError):
        LanguageRegistry(
            languages=[{"id": "en", "display_name": "English"}],
            pairs=[{"source": "en", "target": "en"}],
        )


def test_twi_registered_with_all_pairs():
    reg = load_registry()
    assert reg.get("tw") is not None
    for a, b in [("tw", "dag"), ("dag", "tw"), ("en", "tw"), ("tw", "en")]:
        assert reg.has_pair(a, b)
