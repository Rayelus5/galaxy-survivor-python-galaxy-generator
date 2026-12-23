from collections import Counter

import pytest

from galaxy_generator.config import Config
from galaxy_generator.plan import find_galaxy, plan_collection
from galaxy_generator.rarity import score_collection
from galaxy_generator.traits import TraitSampler


@pytest.fixture(scope="module")
def cfg():
    return Config()


@pytest.fixture(scope="module")
def plan(cfg):
    return plan_collection(cfg)


def test_plan_is_deterministic(cfg, plan):
    again = plan_collection(cfg)
    assert [(e.galaxy_id, e.dna, e.name) for e in plan] == [(e.galaxy_id, e.dna, e.name) for e in again]


def test_ids_are_consecutive_and_shuffled(cfg, plan):
    total = cfg.collection["collection"]["total"]
    first = cfg.collection["collection"]["first_id"]
    assert [e.galaxy_id for e in plan] == list(range(first, first + total))
    assert sorted(e.index for e in plan) == list(range(1, total + 1))
    assert any(e.galaxy_id != e.index for e in plan)          # el barajado mueve las galaxias


def test_dna_and_names_are_unique(plan):
    assert len({e.dna for e in plan}) == len(plan)
    assert len({e.name for e in plan}) == len(plan)


def test_rules_and_quotas(cfg, plan):
    sampler = TraitSampler(cfg.traits)
    assert all(not sampler.violations(e.traits) for e in plan)
    counts = Counter(e.traits["phenomenon"] for e in plan)
    for value, target in cfg.collection["rarity"]["quotas"]["phenomenon"]["values"].items():
        assert counts[value] == target


def test_designation_matches_galaxy_id(plan):
    entry = find_galaxy(plan, 42)
    assert entry.designation == "GX-0042"


def test_rarity_tiers_follow_shares(cfg, plan):
    rarity = score_collection(cfg, plan)
    tiers = Counter(r.tier for r in rarity.values())
    n = len(plan)
    for tier in cfg.collection["rarity"]["tiers"][1:]:
        assert tiers[tier["key"]] == round(tier["share"] * n)
    ranked = sorted(rarity.values(), key=lambda r: r.rank)
    assert all(a.score >= b.score for a, b in zip(ranked, ranked[1:]))
    assert ranked[0].tier == "legendary" and ranked[-1].tier == "common"
