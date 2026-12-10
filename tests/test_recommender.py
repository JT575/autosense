import pandas as pd
import pytest

from autosense.cost_calculator import CostCalculator
from autosense.recommender import (
    FilterRecommender,
    KnnRecommender,
    Profile,
    Recommender,
)

BOTH = [FilterRecommender, KnnRecommender]


def car(make, model, year=2020, size="Compact", fuel="petrol", l=8.0, displ=2.0, cyl=4):
    return {
        "make": make, "model": model, "year": year, "size": size, "fuel": fuel,
        "l_per_100km": l, "displ": displ, "cylinders": cyl,
    }


@pytest.fixture
def cars():
    rows = [
        # Compact petrol: a spread of fuel use and engine size
        car("A", "frugal", l=5.0, displ=1.0, cyl=3),
        car("B", "small", l=6.0, displ=1.4, cyl=4),
        car("C", "typical", l=8.0, displ=2.0, cyl=4),
        car("D", "typical2", l=8.4, displ=2.0, cyl=4),
        car("E", "bigger", l=10.0, displ=2.5, cyl=4),
        car("F", "thirsty", l=13.0, displ=3.5, cyl=6),
        car("G", "very thirsty", l=16.0, displ=5.0, cyl=8),
        # Other sizes and fuels that must never be returned for Compact petrol
        car("H", "suv", size="SUV", l=9.0, displ=2.5, cyl=4),
        car("I", "diesel", fuel="diesel", l=6.5, displ=2.0, cyl=4),
    ]
    return pd.DataFrame(rows)


def models(result):
    return [r["model"] for r in result]


# the profile

def test_profile_rejects_unknown_fuel():
    with pytest.raises(ValueError):
        Profile(size="Compact", fuel="electric")


def test_profile_rejects_nonpositive_ceiling():
    with pytest.raises(ValueError):
        Profile(size="Compact", fuel="petrol", max_l_per_100km=0)


# rules both recommenders must follow

@pytest.mark.parametrize("cls", BOTH)
def test_only_the_requested_fuel_and_size(cls, cars):
    result = cls(cars).recommend(Profile("Compact", "petrol"))
    assert result
    assert all(r["fuel"] == "petrol" and r["size"] == "Compact" for r in result)


@pytest.mark.parametrize("cls", BOTH)
def test_diesel_request_returns_diesel_only(cls, cars):
    result = cls(cars).recommend(Profile("Compact", "diesel"))
    assert models(result) == ["diesel"]


@pytest.mark.parametrize("cls", BOTH)
def test_never_more_than_k(cls, cars):
    assert len(cls(cars).recommend(Profile("Compact", "petrol"), k=3)) == 3
    assert len(cls(cars).recommend(Profile("Compact", "petrol"), k=5)) == 5


@pytest.mark.parametrize("cls", BOTH)
def test_nothing_over_the_fuel_use_ceiling(cls, cars):
    result = cls(cars).recommend(Profile("Compact", "petrol", max_l_per_100km=8.5))
    assert result
    assert all(r["l_per_100km"] <= 8.5 for r in result)


@pytest.mark.parametrize("cls", BOTH)
def test_empty_when_the_ceiling_is_too_low(cls, cars):
    assert cls(cars).recommend(Profile("Compact", "petrol", max_l_per_100km=3.0)) == []


@pytest.mark.parametrize("cls", BOTH)
def test_empty_when_no_cars_have_that_size_and_fuel(cls, cars):
    assert cls(cars).recommend(Profile("Van", "petrol")) == []
    assert cls(cars).recommend(Profile("SUV", "diesel")) == []


@pytest.mark.parametrize("cls", BOTH)
def test_small_pool_returns_what_there_is(cls, cars):
    result = cls(cars).recommend(Profile("Compact", "petrol", max_l_per_100km=6.5))
    assert sorted(models(result)) == ["frugal", "small"]


@pytest.mark.parametrize("cls", BOTH)
def test_one_car_per_model(cls):
    rows = [car("A", "same", year=y, l=8.0) for y in (2018, 2019, 2020)]
    rows.append(car("B", "other", l=8.1))
    result = cls(pd.DataFrame(rows)).recommend(Profile("Compact", "petrol"))
    assert sorted(models(result)) == ["other", "same"]


@pytest.mark.parametrize("cls", BOTH)
def test_same_input_gives_same_shortlist(cls, cars):
    profile = Profile("Compact", "petrol", max_l_per_100km=12.0)
    assert cls(cars).recommend(profile) == cls(cars).recommend(profile)


@pytest.mark.parametrize("cls", BOTH)
def test_results_are_plain_dicts_with_the_car_fields(cls, cars):
    result = cls(cars).recommend(Profile("Compact", "petrol"))
    assert all(isinstance(r, dict) and "l_per_100km" in r for r in result)


# the two implementations are interchangeable

def shortlist_through_the_interface(recommender: Recommender):
    """Stands in for the API: it only knows the interface."""
    return recommender.recommend(Profile("Compact", "petrol"), k=3)


def test_either_implementation_can_be_swapped_in(cars):
    for cls in BOTH:
        assert len(shortlist_through_the_interface(cls(cars))) == 3


# what is different about each

def test_filter_recommender_returns_the_most_economical_first(cars):
    result = FilterRecommender(cars).recommend(Profile("Compact", "petrol"))
    assert models(result) == ["frugal", "small", "typical", "typical2", "bigger"]


@pytest.fixture
def cars_with_an_oddball():
    """The cheapest car to run has a very unusual engine; the next four are
    ordinary economical cars."""
    rows = [
        car("X", "oddball", l=5.0, displ=5.0, cyl=8),
        car("A", "a", l=5.5, displ=1.2, cyl=3),
        car("B", "b", l=5.6, displ=1.2, cyl=3),
        car("C", "c", l=5.7, displ=1.3, cyl=3),
        car("D", "d", l=5.8, displ=1.2, cyl=3),
        car("E", "e", l=5.9, displ=1.2, cyl=3),
    ]
    # Ten ordinary, thirstier cars, so the economical quarter is the odd one out
    # plus the first three ordinary ones
    rows += [car(f"M{i}", f"m{i}", l=9.0 + i * 0.4, displ=2.5, cyl=4) for i in range(10)]
    return pd.DataFrame(rows)


def test_filter_recommender_puts_the_oddball_first(cars_with_an_oddball):
    result = FilterRecommender(cars_with_an_oddball).recommend(Profile("Compact", "petrol"))
    assert models(result)[0] == "oddball"


def test_knn_prefers_typical_economical_cars_to_the_oddball(cars_with_an_oddball):
    result = KnnRecommender(cars_with_an_oddball).recommend(Profile("Compact", "petrol"), k=4)
    assert "oddball" not in models(result)
    assert set(models(result)) == {"a", "b", "c", "d"}


def test_knn_and_filter_give_different_shortlists_here(cars_with_an_oddball):
    profile = Profile("Compact", "petrol")
    knn = models(KnnRecommender(cars_with_an_oddball).recommend(profile, k=4))
    plain = models(FilterRecommender(cars_with_an_oddball).recommend(profile, k=4))
    assert knn != plain


def test_equally_near_cars_come_out_in_a_fixed_order():
    rows = [car("B", "b", l=7.0), car("A", "a", l=7.0), car("C", "c", l=7.0)]
    shuffled = pd.DataFrame(rows)
    reversed_ = pd.DataFrame(rows[::-1])
    profile = Profile("Compact", "petrol")
    assert KnnRecommender(shuffled).recommend(profile) == KnnRecommender(reversed_).recommend(profile)


# the ceiling comes from the Cost Calculator

def test_ceiling_is_the_cost_formula_rearranged():
    calc = CostCalculator()
    ceiling = calc.max_l_per_100km(km=10_000, fuel_price=1.76, yearly_limit=1500)
    # A car at exactly the ceiling costs exactly the limit.
    assert calc.yearly_cost({"l_per_100km": ceiling}, 10_000, 1.76) == pytest.approx(1500)


@pytest.mark.parametrize(
    "km, price, limit", [(0, 1.76, 1500), (10_000, 0, 1500), (10_000, 1.76, 0)]
)
def test_ceiling_rejects_impossible_input(km, price, limit):
    with pytest.raises(ValueError):
        CostCalculator().max_l_per_100km(km, price, limit)


# real file (skipped if the CSV is not in data/)

from autosense.vehicle_data import DEFAULT_CSV, VehicleData


@pytest.mark.skipif(not DEFAULT_CSV.exists(), reason="data/vehicles.csv not found")
@pytest.mark.parametrize("cls", BOTH)
def test_real_data_shortlist_follows_the_rules(cls):
    cars = VehicleData().load()
    profile = Profile("Compact", "petrol", max_l_per_100km=9.0)
    result = cls(cars).recommend(profile)
    assert len(result) == 5
    assert all(r["fuel"] == "petrol" and r["size"] == "Compact" for r in result)
    assert all(r["l_per_100km"] <= 9.0 for r in result)
    assert len({(r["make"], r["model"]) for r in result}) == 5


# D3: the variety rule (cars with the same fuel-use figure are not all shown)

def cars_with_repeated_figures():
    rows = [car(f"M{i}", f"same{i}", l=7.6, displ=2.0, cyl=4) for i in range(6)]
    rows += [
        car("N", "different1", l=8.2, displ=2.0, cyl=4),
        car("O", "different2", l=9.0, displ=2.2, cyl=4),
    ]
    return pd.DataFrame(rows)


def shown_figures(result):
    return [round(r["l_per_100km"], 1) for r in result]


def test_variety_rule_avoids_five_cars_with_one_figure():
    result = KnnRecommender(cars_with_repeated_figures()).recommend(
        Profile("Compact", "petrol"), k=5
    )
    assert len(result) == 5
    assert len(set(shown_figures(result))) == 3  # 7.6, 8.2 and 9.0 all appear


def test_without_the_variety_rule_the_figures_repeat():
    class NoVariety(KnnRecommender):
        VARIETY = False

    result = NoVariety(cars_with_repeated_figures()).recommend(
        Profile("Compact", "petrol"), k=5
    )
    assert len(set(shown_figures(result))) < 3


def test_variety_rule_still_fills_the_list_when_figures_run_out():
    only_repeats = pd.DataFrame(
        [car(f"M{i}", f"same{i}", l=7.6) for i in range(6)]
    )
    result = KnnRecommender(only_repeats).recommend(Profile("Compact", "petrol"), k=5)
    assert len(result) == 5


def test_variety_rule_keeps_the_rules_and_one_car_per_model():
    result = KnnRecommender(cars_with_repeated_figures()).recommend(
        Profile("Compact", "petrol", max_l_per_100km=9.0), k=5
    )
    assert all(r["l_per_100km"] <= 9.0 and r["fuel"] == "petrol" for r in result)
    names = [(r["make"], r["model"]) for r in result]
    assert len(names) == len(set(names))
