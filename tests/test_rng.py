from galaxy_generator.rng import derive_seed, sub_rng, galaxy_seed


def test_galaxy_seed_is_stable():
    assert galaxy_seed(20261104, 1) == galaxy_seed(20261104, 1)
    assert galaxy_seed(20261104, 1) != galaxy_seed(20261104, 2)
    assert galaxy_seed(20261104, 1) != galaxy_seed(20261105, 1)


def test_derive_seed_is_64_bit():
    assert 0 <= derive_seed("a", 1) < 2 ** 64


def test_subsystems_are_independent():
    seed = galaxy_seed(1, 1)
    a = sub_rng(seed, "geometry").random(4)
    b = sub_rng(seed, "stars").random(4)
    assert not (a == b).all()
    assert (sub_rng(seed, "geometry").random(4) == a).all()
