import pandas as pd
import pytest

from autosense.api import RecommendationService, build_service
from autosense.app import create_app
from autosense.cost_calculator import CostCalculator
from autosense.explainer import Explainer
from autosense.fuel_price import FixedFuelPrice
from autosense.recommender import FilterRecommender, KnnRecommender
from autosense.vehicle_data import DEFAULT_CSV


def car(make, model, size="Compact", fuel="petrol", l=7.0):
    return {
        "make": make, "model": model, "year": 2020, "size": size, "fuel": fuel,
        "l_per_100km": l, "displ": 1.6, "cylinders": 4,
    }


class Raises:
    def recommend(self, profile, k=5):
        raise RuntimeError("boom")


def make_client(recommender_cls=KnnRecommender, broken=False):
    cars = pd.DataFrame(
        [car(f"M{i}", f"m{i}", l=6.0 + i * 0.5) for i in range(8)]
        + [car("S", "suv", size="SUV", l=9.0)]
    )
    service = RecommendationService(
        cars=cars,
        recommender=Raises() if broken else recommender_cls(cars),
        fallback=FilterRecommender(cars),
        calculator=CostCalculator(),
        fuel_prices=FixedFuelPrice(),
        explainer=Explainer(cars),
    )
    return create_app(service).test_client()


FORM = {"km_per_year": "10000", "size": "Compact", "fuel": "petrol", "yearly_limit": "1500"}


def post(client, **overrides):
    return client.post("/", data={**FORM, **overrides})


# --- screen 1 -------------------------------------------------------------------

def test_screen_one_has_the_four_inputs_and_the_button():
    html = make_client().get("/").get_data(as_text=True)
    for name in ("km_per_year", "size", "fuel", "yearly_limit"):
        assert f'name="{name}"' in html
    assert "Find my cars" in html
    assert "Running cost only, not the price of the car" in html
    assert "Estimates use US test data and a fixed fuel price" in html


def test_size_dropdown_comes_from_the_data():
    html = make_client().get("/").get_data(as_text=True)
    assert ">Compact<" in html and ">SUV<" in html


def test_answers_are_kept_when_the_user_goes_back():
    html = make_client().get(
        "/?km_per_year=8000&size=SUV&fuel=diesel&yearly_limit=2000"
    ).get_data(as_text=True)
    assert 'value="8000"' in html and 'value="2000"' in html
    assert 'value="SUV" selected' in html and 'value="diesel" selected' in html


# --- screen 2 -------------------------------------------------------------------

def test_valid_answers_show_the_shortlist():
    html = post(make_client()).get_data(as_text=True)
    assert "Your shortlist" in html
    assert "Estimated fuel cost: about" in html
    assert "Why:" in html
    assert "Fuel cost only, rounded estimate" in html  # the assumptions notice
    assert "Change my answers" in html


def test_change_my_answers_link_carries_the_answers():
    html = post(make_client()).get_data(as_text=True)
    assert "km_per_year=10000" in html and "yearly_limit=1500" in html


def test_the_notice_asks_the_user_to_check_the_car_is_sold_in_ireland():
    html = post(make_client()).get_data(as_text=True)
    assert "check a model is sold in Ireland" in html


def test_the_request_log_is_off_so_answers_in_the_address_are_not_logged():
    import logging

    make_client()
    assert logging.getLogger("werkzeug").getEffectiveLevel() >= logging.ERROR


def test_limit_too_low_shows_a_message_and_the_notice():
    html = post(make_client(), yearly_limit="100").get_data(as_text=True)
    assert "No cars matched under your yearly limit" in html
    assert "Fuel cost only, rounded estimate" in html
    assert 'class="card"' not in html


def test_recommender_failure_shows_the_simpler_list_banner():
    html = post(make_client(broken=True)).get_data(as_text=True)
    assert "We could not run the full match" in html
    assert 'class="card"' in html
    assert "Fuel cost only, rounded estimate" in html


# --- invalid input --------------------------------------------------------------

def test_invalid_input_stays_on_screen_one_with_messages_and_kept_answers():
    html = post(make_client(), km_per_year="abc", yearly_limit="0").get_data(as_text=True)
    assert "Please enter a distance above 0." in html
    assert "Please enter a yearly limit above 0." in html
    assert 'value="abc"' in html            # what the user typed is kept
    assert "Your shortlist" not in html


def test_missing_choices_are_reported():
    html = post(make_client(), size="", fuel="").get_data(as_text=True)
    assert "Please choose a car size." in html
    assert "Please choose petrol or diesel." in html


def test_typed_text_is_escaped_not_run():
    html = post(make_client(), km_per_year='"><script>alert(1)</script>').get_data(as_text=True)
    assert "<script>alert(1)</script>" not in html


def test_unknown_page_is_a_404_not_a_crash():
    assert make_client().get("/nope").status_code == 404


# --- real data ------------------------------------------------------------------

@pytest.mark.skipif(not DEFAULT_CSV.exists(), reason="data/vehicles.csv not found")
def test_real_app_end_to_end():
    client = create_app(build_service()).test_client()
    html = client.post("/", data={**FORM, "yearly_limit": "1600"}).get_data(as_text=True)
    assert html.count('class="card"') == 5
