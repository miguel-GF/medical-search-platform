from collections import defaultdict

from database.scripts.publish_exact_provider_offers import exact_item

BRAND = "brand-a"
OTHER = "brand-b"


def catalog(**overrides):
    base = {
        "names": defaultdict(set, {"leptina": {"item-1"}}),
        "aliases": defaultdict(set, {("glucosa en suero", None): {"item-2"}, ("bh", OTHER): {"item-3"}}),
        "positive": defaultdict(set),
        "negative": set(),
        "disambiguation": {"perfil"},
        "active": {"item-1", "item-2", "item-3", "item-4"},
    }
    base.update(overrides)
    return base


def test_exact_name_and_global_alias_match():
    assert exact_item(catalog(), BRAND, "LEPTINA") == ("item-1", "matched")
    assert exact_item(catalog(), BRAND, "Glucosa en suero") == ("item-2", "matched")


def test_alias_of_another_provider_does_not_apply():
    assert exact_item(catalog(), BRAND, "BH") == (None, "none")


def test_two_candidates_are_not_chosen():
    data = catalog(positive=defaultdict(set, {(BRAND, "leptina"): {"item-4"}}))
    assert exact_item(data, BRAND, "Leptina") == (None, "ambiguous")


def test_earlier_no_match_and_disambiguation_terms_are_respected():
    assert exact_item(catalog(negative={(BRAND, "leptina")}), BRAND, "Leptina") == (None, "earlier_no_match")
    assert exact_item(catalog(), BRAND, "Perfil") == (None, "disambiguation")


def test_inactive_item_is_not_matched():
    assert exact_item(catalog(active={"item-2"}), BRAND, "Leptina") == (None, "none")
