import pandas as pd
import pytest

from autosense.cost_calculator import CostCalculator
from autosense.fuel_price import FixedFuelPrice

calc = CostCalculator()


def test_cost_matches_hand_calculation():
    # 10,000 km / 100 * 7.8405 L/100 km * 1.76 euro = 1,379.928 euro
    car = {"l_per_100km": 7.8405}
    assert calc.yearly_cost(car, 10_000, 1.76) == pytest.approx(1379.928)


def test_cost_rounds_to_nearest_ten_for_display():
    car = {"l_per_100km": 7.8405}
    assert calc.rounded_yearly_cost(car, 10_000, 1.76) == 1380


def test_zero_distance_costs_nothing():
    assert calc.yearly_cost({"l_per_100km": 8.0}, 0, 1.76) == 0


def test_more_distance_costs_more():
    car = {"l_per_100km": 8.0}
    assert calc.yearly_cost(car, 20_000, 1.76) > calc.yearly_cost(car, 10_000, 1.76)


def test_thirstier_car_costs_more():
    thirsty = {"l_per_100km": 12.0}
    frugal = {"l_per_100km": 6.0}
    assert calc.yearly_cost(thirsty, 10_000, 1.76) > calc.yearly_cost(frugal, 10_000, 1.76)


def test_works_with_a_table_row_as_well_as_a_dict():
    row = pd.Series({"make": "Mazda", "l_per_100km": 7.8405})
    assert calc.yearly_cost(row, 10_000, 1.76) == pytest.approx(1379.928)


def test_negative_distance_is_rejected():
    with pytest.raises(ValueError):
        calc.yearly_cost({"l_per_100km": 8.0}, -1, 1.76)


@pytest.mark.parametrize("bad_price", [0, -1.76])
def test_zero_or_negative_price_is_rejected(bad_price):
    with pytest.raises(ValueError):
        calc.yearly_cost({"l_per_100km": 8.0}, 10_000, bad_price)


@pytest.mark.parametrize("bad", [0, -3, float("nan")])
def test_impossible_fuel_use_is_rejected(bad):
    with pytest.raises(ValueError):
        calc.yearly_cost({"l_per_100km": bad}, 10_000, 1.76)


def test_missing_fuel_use_is_rejected():
    with pytest.raises(KeyError):
        calc.yearly_cost({"make": "Mazda"}, 10_000, 1.76)


# --- fixed fuel price source ------------------------------------------------

def test_fixed_prices_for_both_fuels():
    prices = FixedFuelPrice()
    assert prices.price_per_litre("petrol") == 1.76
    assert prices.price_per_litre("diesel") == 1.68


def test_unknown_fuel_has_no_price():
    with pytest.raises(ValueError):
        FixedFuelPrice().price_per_litre("electric")


def test_price_description_names_the_date():
    text = FixedFuelPrice().describe("petrol")
    assert "1.76" in text and "July 2025" in text
