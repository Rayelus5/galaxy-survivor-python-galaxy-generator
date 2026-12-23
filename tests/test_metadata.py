import pytest

from galaxy_generator.config import Config
from galaxy_generator.fingerprint import fingerprint
from galaxy_generator.generate import parse_ids
from galaxy_generator.metadata import check_metadata, collection_metadata, galaxy_metadata
from galaxy_generator.plan import plan_collection
from galaxy_generator.rarity import score_collection


@pytest.fixture(scope="module")
def cfg():
    return Config()


@pytest.fixture(scope="module")
def metadata(cfg):
    plan = plan_collection(cfg)
    rarity = score_collection(cfg, plan)
    return {e.galaxy_id: (e, rarity[e.galaxy_id], galaxy_metadata(cfg, e, rarity[e.galaxy_id])) for e in plan}


def test_every_galaxy_metadata_is_valid(metadata):
    for number, (_, _, meta) in metadata.items():
        assert check_metadata(meta) == [], number


def test_invalid_metadata_is_detected(metadata):
    meta = metadata[1][2]
    assert check_metadata({**meta, "name": ""})
    assert check_metadata({**meta, "background_color": "#fff"})
    assert check_metadata({**meta, "traits": {"Palette": ""}})
    assert check_metadata({**meta, "science": {"age_gyr": "old"}})


def test_metadata_content(cfg, metadata):
    entry, rarity, meta = metadata[42]
    assert (meta["id"], meta["designation"], meta["name"]) == (42, "GX-0042", entry.name)
    assert meta["image"] == "images/42.png"
    traits = meta["traits"]
    assert traits["Galaxy Type"] == cfg.traits["traits"]["galaxy_type"]["values"][entry.traits["galaxy_type"]]["name"]
    assert ("Arms" in traits) == ("arms" in entry.traits)
    assert meta["rarity"]["rank"] == rarity.rank and meta["rarity"]["tier"].lower() == rarity.tier
    assert "  " not in meta["description"] and meta["description"].endswith(".")
    assert "billion years old" in meta["description"] or "million years old" in meta["description"]


def test_science_is_coherent(metadata):
    for entry, _, meta in metadata.values():
        values = meta["science"]
        assert 8 <= values["distance_mly"] <= 4200
        assert 0.8 <= values["age_gyr"] <= 13.4
        assert values["star_count_billions"] > 0
        if entry.traits["galaxy_type"] == "dwarf":
            assert values["star_count_billions"] <= 5


def test_antimatter_uses_paper_background(metadata):
    for entry, _, meta in metadata.values():
        if entry.traits["palette"] == "antimatter":
            assert meta["background_color"] == "ECE8DF"


def test_collection_metadata(cfg):
    meta = collection_metadata(cfg)
    assert meta["name"] == "ElClub Nebula" and meta["author"] == "Raimundo Palma Méndez"
    assert meta["total"] == len(plan_collection(cfg))


def test_fingerprint_ignores_texts(cfg):
    other = Config()
    other.descriptions["collection_description"] = "otro texto"
    assert fingerprint(other) == fingerprint(cfg)
    other.collection["render"]["width"] = 1024
    assert fingerprint(other) != fingerprint(cfg)


def test_parse_ids():
    assert parse_ids("1-3,10") == [1, 2, 3, 10]
