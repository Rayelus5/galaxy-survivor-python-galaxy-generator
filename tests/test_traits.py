import pytest

from galaxy_generator.config import Config
from galaxy_generator.rng import sub_rng, galaxy_seed
from galaxy_generator.traits import TraitSampler


@pytest.fixture(scope="module")
def sampled():
    cfg = Config()
    sampler = TraitSampler(cfg.traits)
    draws = [sampler.draw(sub_rng(galaxy_seed(cfg.master_seed, i), "traits")) for i in range(1, 2001)]
    return sampler, draws


def test_draw_is_deterministic():
    cfg = Config()
    sampler = TraitSampler(cfg.traits)
    seed = galaxy_seed(cfg.master_seed, 7)
    assert sampler.draw(sub_rng(seed, "traits")) == sampler.draw(sub_rng(seed, "traits"))


def test_no_rule_is_broken(sampled):
    sampler, draws = sampled
    for traits in draws:
        assert sampler.violations(traits) == [], traits


def test_arms_only_on_spirals(sampled):
    _, draws = sampled
    for traits in draws:
        assert ("arms" in traits) == (traits["galaxy_type"] in ("spiral", "barred_spiral"))


def test_inclination_only_on_disk_galaxies(sampled):
    _, draws = sampled
    disk = ("spiral", "barred_spiral", "lenticular", "ring")
    for traits in draws:
        assert ("inclination" in traits) == (traits["galaxy_type"] in disk)


def test_specific_rules(sampled):
    _, draws = sampled
    for t in draws:
        if t["phenomenon"] == "relativistic_jets":
            assert t["core"] == "quasar"
        if t["palette"] == "antimatter":
            assert t["background"] == "deep_void"
        if t["galaxy_type"] == "dwarf":
            assert t["size"] in ("compact", "medium")


def test_fixed_values_are_respected():
    cfg = Config()
    sampler = TraitSampler(cfg.traits)
    fixed = {"galaxy_type": "ring", "palette": "antimatter"}
    traits = sampler.draw(sub_rng(1, "traits"), fixed)
    assert traits["galaxy_type"] == "ring"
    assert traits["background"] == "deep_void"
    assert traits["inclination"] != "edge_on"
