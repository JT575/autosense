import pandas as pd
import pytest

from autosense.explainer import Explainer


def car(model, l, size="Compact", fuel="petrol"):
    return {
        "make": "M", "model": model, "year": 2020, "size": size, "fuel": fuel,
        "l_per_100km": l, "displ": 2.0, "cylinders": 4,
    }


@pytest.fixture
def cars():
    # Ten Compact petrol cars from 5 to 14 L/100 km, plus one diesel.
    rows = [car(f"c{i}", 5.0 + i) for i in range(10)]
    rows.append(car("d", 6.0, fuel="diesel"))
    return pd.DataFrame(rows)


def test_frugal_car_is_described_by_how_many_it_beats(cars):
    text = Explainer(cars).explain(car("c0", 5.0))
    assert "less fuel than 90%" in text
    assert "petrol Compact cars" in text


def test_middling_car_is_called_typical(cars):
    text = Explainer(cars).explain(car("c5", 10.0))
    assert "typical" in text


def test_thirsty_car_is_honest_about_it(cars):
    text = Explainer(cars).explain(car("c9", 14.0))
    assert "more fuel than most" in text
    assert "fits your yearly limit" in text


def test_simple_wording_makes_no_comparison(cars):
    text = Explainer(cars).explain(car("c0", 5.0), simple=True)
    assert "Compact" in text and "petrol" in text
    assert "less fuel" not in text


def test_comparison_uses_only_cars_of_the_same_fuel(cars):
    # The diesel car at 6.0 must not count when explaining a petrol car.
    text = Explainer(cars).explain(car("c1", 6.0))
    assert "80%" in text


def test_car_with_no_comparable_cars_gets_the_simple_wording(cars):
    text = Explainer(cars).explain(car("x", 8.0, size="Van"))
    assert text == "Same size class (Van) and fuel type (petrol)."
