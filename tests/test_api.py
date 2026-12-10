import time

import pandas as pd
import pytest

from autosense.api import MESSAGES, RecommendationService, _call_with_timeout, build_service
from autosense.cost_calculator import CostCalculator
from autosense.explainer import Explainer
from autosense.fuel_price import FixedFuelPrice
from autosense.recommender import FilterRecommender, KnnRecommender
from autosense.vehicle_data import DEFAULT_CSV


def car(make, model, size="Compact", fuel="petrol", l=7.0, displ=1.6, cyl=4):
    return {
        "make": make, "model": model, "year": 2020, "size": size, "fuel": fuel,
        "l_per_100km": l, "displ": displ, "cylinders": cyl,
    }


@pytest.fixture
def cars():
    rows = [car(f"M{i}", f"m{i}", l=6.0 + i * 0.5, displ=1.2 + i * 0.1) for i in range(8)]
    rows += [car("D", "dsl", fuel="diesel", l=6.0)]
    rows += [car("S", "suv", size="SUV", l=9.0)]
    return pd.DataFrame(rows)


def make_service(cars, recommender=None, fallback=None, **extra):
    return RecommendationService(
        cars=cars,
        recommender=recommender or KnnRecommender(cars),
        fallback=fallback or FilterRecommender(cars),
        calculator=CostCalculator(),
        fuel_prices=FixedFuelPrice(),
        explainer=Explainer(cars),
        **extra,
    )


def request(**overrides):
    base = {"km_per_year": "10000", "size": "Compact", "fuel": "petrol", "yearly_limit": "1500"}
    base.update(overrides)
    return base


# Stand-ins for the AI component misbehaving. They only need a recommend method.

class Raises:
    def recommend(self, profile, k=5):
        raise RuntimeError("boom")


class WrongFuel:
    def recommend(self, profile, k=5):
        return [car("X", "wrong", fuel="diesel")]


class OverTheLimit:
    def recommend(self, profile, k=5):
        return [car("X", "greedy", l=40.0)]


class NotAList:
    def recommend(self, profile, k=5):
        return "garbage"


class MissingFields:
    def recommend(self, profile, k=5):
        return [{"make": "X"}]


class TooSlow:
    """Gives a perfectly good answer, but only after a long wait."""

    def __init__(self, cars, seconds=1.0):
        self.inner = FilterRecommender(cars)
        self.seconds = seconds

    def recommend(self, profile, k=5):
        time.sleep(self.seconds)
        return self.inner.recommend(profile, k=k)


# the happy path

def test_a_valid_request_gets_a_shortlist(cars):
    response = make_service(cars).recommend(request())
    assert response["status"] == "ok"
    assert 1 <= len(response["cars"]) <= 5
    assert response["message"] == ""


def test_every_car_has_the_fields_the_front_end_shows(cars):
    car_ = make_service(cars).recommend(request())["cars"][0]
    for key in ("make", "model", "year", "l_per_100km", "yearly_cost", "reason"):
        assert key in car_
    assert car_["reason"]


def test_cost_is_rounded_and_within_the_limit(cars):
    response = make_service(cars).recommend(request())
    for c in response["cars"]:
        assert c["yearly_cost"] % 10 == 0
        assert c["yearly_cost"] <= 1500 + 5  # rounding can add at most 5 euro


def test_assumptions_notice_names_the_price_and_the_date(cars):
    notice = make_service(cars).recommend(request())["notice"]
    assert "1.76" in notice and "July 2025" in notice
    assert "Fuel cost only" in notice


def test_diesel_uses_the_diesel_price(cars):
    notice = make_service(cars).recommend(request(fuel="diesel"))["notice"]
    assert "1.68" in notice


def test_numbers_may_arrive_as_text_or_as_numbers(cars):
    service = make_service(cars)
    as_text = service.recommend(request(km_per_year="10000", yearly_limit="1500"))
    as_numbers = service.recommend(request(km_per_year=10000, yearly_limit=1500))
    assert as_text == as_numbers


# invalid input

@pytest.mark.parametrize("bad", ["", None, "abc", "-5", "0", "nan", "inf"])
def test_bad_distance_is_reported_on_that_field(cars, bad):
    response = make_service(cars).recommend(request(km_per_year=bad))
    assert response["status"] == "invalid"
    assert response["errors"] == {"km_per_year": "Please enter a distance above 0."}
    assert response["cars"] == []


@pytest.mark.parametrize("bad", ["", None, "abc", "-100", "0"])
def test_bad_limit_is_reported_on_that_field(cars, bad):
    response = make_service(cars).recommend(request(yearly_limit=bad))
    assert response["errors"] == {"yearly_limit": "Please enter a yearly limit above 0."}


def test_unknown_size_and_fuel_are_reported(cars):
    response = make_service(cars).recommend(request(size="Spaceship", fuel="electric"))
    assert set(response["errors"]) == {"size", "fuel"}


def test_every_bad_field_is_reported_at_once(cars):
    response = make_service(cars).recommend({})
    assert set(response["errors"]) == {"km_per_year", "yearly_limit", "size", "fuel"}


# empty results

def test_limit_too_low_says_what_the_cheapest_car_costs(cars):
    # cheapest Compact petrol here is 6.0 L/100 km. At 10,000 km and 1.76 euro a
    # litre that is 10000 / 100 * 6.0 * 1.76 = 1,056 euro, rounded up to 1,060.
    response = make_service(cars).recommend(request(km_per_year="10000", yearly_limit="100"))
    assert response["status"] == "limit_too_low"
    assert "about \u20ac1,060 a year" in response["message"]
    assert "10,000 km" in response["message"]


def test_the_suggested_limit_really_works(cars):
    service = make_service(cars)
    low = service.recommend(request(km_per_year="10000", yearly_limit="100"))
    assert low["status"] == "limit_too_low"
    retry = service.recommend(request(km_per_year="10000", yearly_limit="1060"))
    assert retry["status"] in ("ok", "simplified")
    assert retry["cars"]


def test_the_hint_uses_the_chosen_fuel(cars):
    # the only diesel car is 6.0 L/100 km at 1.68 euro a litre: 1,008 -> 1,010
    response = make_service(cars).recommend(
        request(km_per_year="10000", fuel="diesel", yearly_limit="100")
    )
    assert response["status"] == "limit_too_low"
    assert "Compact diesel" in response["message"]
    assert "\u20ac1,010" in response["message"]

def test_limit_too_low_gives_the_message_not_an_empty_page(cars):
    response = make_service(cars).recommend(request(yearly_limit="100"))
    assert response["status"] == "limit_too_low"
    assert response["message"].startswith(MESSAGES["limit_too_low"])
    assert response["cars"] == []
    assert response["notice"]  # the notice stays on screen


def test_no_cars_for_that_size_and_fuel(cars):
    response = make_service(cars).recommend(request(size="SUV", fuel="diesel"))
    assert response["status"] == "no_cars"
    assert response["message"] == MESSAGES["no_cars"]
    assert response["notice"]


# the AI component failing

@pytest.mark.parametrize(
    "broken", [Raises(), WrongFuel(), OverTheLimit(), NotAList(), MissingFields()]
)
def test_a_failing_or_poor_recommender_falls_back_to_the_simple_list(cars, broken):
    response = make_service(cars, recommender=broken).recommend(request())
    assert response["status"] == "simplified"
    assert response["message"] == MESSAGES["simplified"]
    assert response["cars"]
    assert response["notice"]


def test_a_recommender_that_is_too_slow_falls_back_to_the_simple_list(cars):
    service = make_service(cars, recommender=TooSlow(cars, seconds=1.0), timeout_seconds=0.05)
    started = time.monotonic()
    response = service.recommend(request())
    elapsed = time.monotonic() - started
    assert response["status"] == "simplified"
    assert response["message"] == MESSAGES["simplified"]
    assert response["cars"]
    assert elapsed < 0.8  # did not wait for the slow answer


def test_a_recommender_that_answers_in_time_is_not_affected_by_the_timeout(cars):
    response = make_service(cars, timeout_seconds=5).recommend(request())
    assert response["status"] == "ok"


def test_call_with_timeout_returns_the_value_passes_errors_on_and_times_out():
    assert _call_with_timeout(lambda: 42, 1) == 42
    with pytest.raises(ValueError):
        _call_with_timeout(lambda: (_ for _ in ()).throw(ValueError("x")), 1)
    with pytest.raises(TimeoutError):
        _call_with_timeout(lambda: time.sleep(1), 0.05)


def test_the_simpler_list_uses_the_plainer_reason(cars):
    response = make_service(cars, recommender=Raises()).recommend(request())
    assert all("less fuel" not in c["reason"] for c in response["cars"])


def test_the_fallback_list_still_respects_the_limit_and_fuel(cars):
    response = make_service(cars, recommender=Raises()).recommend(request(yearly_limit="1000"))
    assert all(c["fuel"] == "petrol" for c in response["cars"])
    assert all(c["yearly_cost"] <= 1005 for c in response["cars"])


def test_when_both_fail_the_user_still_gets_a_calm_message(cars):
    response = make_service(cars, recommender=Raises(), fallback=Raises()).recommend(request())
    assert response["status"] == "error"
    assert response["message"] == MESSAGES["error"]
    assert response["cars"] == []


def test_the_service_never_raises_to_the_caller(cars):
    service = make_service(cars, recommender=Raises(), fallback=Raises())
    for bad in [{}, {"km_per_year": object()}, request(), request(size=None)]:
        assert "status" in service.recommend(bad)


# the wiring

@pytest.mark.skipif(not DEFAULT_CSV.exists(), reason="data/vehicles.csv not found")
def test_real_service_end_to_end():
    response = build_service().recommend(request(yearly_limit="1600"))
    assert response["status"] == "ok"
    assert len(response["cars"]) == 5


@pytest.mark.skipif(not DEFAULT_CSV.exists(), reason="data/vehicles.csv not found")
def test_forced_failure_shows_the_fallback_on_real_data():
    response = build_service(force_recommender_failure=True).recommend(request(yearly_limit="1600"))
    assert response["status"] == "simplified"
    assert len(response["cars"]) == 5
