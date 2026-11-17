import pandas as pd
import pytest

from autosense.vehicle_data import (
    DEFAULT_CSV,
    OUTPUT_COLUMNS,
    VehicleData,
    group_fuel,
    group_size,
    mpg_to_l_per_100km,
)


def make_row(**overrides):
    """One valid raw row, with any field changed by the test."""
    row = {
        "make": "Mazda",
        "model": "3",
        "year": 2020,
        "VClass": "Compact Cars",
        "fuelType1": "Regular Gasoline",
        "fuelType2": None,
        "atvType": None,
        "comb08": 30,
        "displ": 2.0,
        "cylinders": 4,
    }
    row.update(overrides)
    return row


def clean(*rows, **kwargs):
    return VehicleData().clean(pd.DataFrame(list(rows)), **kwargs)


# --- conversion ------------------------------------------------------------

def test_conversion_matches_hand_calculation():
    # 235.215 / 30 = 7.8405 litres per 100 km
    assert mpg_to_l_per_100km(30) == pytest.approx(7.8405)


def test_conversion_is_added_to_each_row():
    cars = clean(make_row(comb08=30))
    assert cars.loc[0, "l_per_100km"] == pytest.approx(7.8405)


# --- fuel ------------------------------------------------------------------

def test_fuel_groups():
    assert group_fuel("Regular Gasoline") == "petrol"
    assert group_fuel("Premium Gasoline") == "petrol"
    assert group_fuel("Diesel") == "diesel"
    assert group_fuel("Electricity") is None
    assert group_fuel("Hydrogen") is None


def test_electric_and_second_fuel_cars_are_rejected():
    cars = clean(
        make_row(model="petrol"),
        make_row(model="ev", fuelType1="Electricity"),
        make_row(model="flex", fuelType2="E85"),
        make_row(model="hybrid", atvType="Hybrid"),
    )
    assert list(cars["model"]) == ["petrol"]


def test_diesel_is_kept_and_labelled():
    cars = clean(make_row(fuelType1="Diesel", atvType="Diesel"))
    assert list(cars["fuel"]) == ["diesel"]


# --- size ------------------------------------------------------------------

@pytest.mark.parametrize(
    "raw, expected",
    [
        ("Compact Cars", "Compact"),
        ("Subcompact Cars", "Subcompact"),
        ("Minicompact Cars", "Minicompact"),
        ("Midsize Cars", "Midsize"),
        ("Large Cars", "Large"),
        ("Two Seaters", "Two seater"),
        ("Small Station Wagons", "Station wagon"),
        ("Midsize-Large Station Wagons", "Station wagon"),
        ("Standard Pickup Trucks 4WD", "Pickup"),
        ("Small Pickup Trucks", "Pickup"),
        ("Small Sport Utility Vehicle 4WD", "SUV"),
        ("Sport Utility Vehicle - 2WD", "SUV"),
        ("Minivan - 2WD", "Minivan"),
        ("Vans, Cargo Type", "Van"),
        ("Special Purpose Vehicle 2WD", "Special purpose"),
    ],
)
def test_size_grouping(raw, expected):
    assert group_size(raw) == expected


def test_unknown_size_is_rejected():
    assert group_size("Flying Saucers") is None
    assert group_size(None) is None
    assert clean(make_row(VClass="Flying Saucers")).empty


# --- bad rows ---------------------------------------------------------------

def test_old_cars_are_rejected():
    assert clean(make_row(year=2010)).empty
    assert len(clean(make_row(year=2015))) == 1


@pytest.mark.parametrize("bad", [0, -5, None])
def test_missing_or_impossible_fuel_economy_is_rejected(bad):
    assert clean(make_row(comb08=bad)).empty


@pytest.mark.parametrize("field", ["displ", "cylinders", "make", "model"])
def test_missing_fields_are_rejected(field):
    assert clean(make_row(**{field: None})).empty


def test_duplicate_cars_are_kept_once():
    cars = clean(make_row(), make_row())
    assert len(cars) == 1


def test_different_cars_are_both_kept():
    cars = clean(make_row(), make_row(model="6", comb08=28))
    assert len(cars) == 2


# --- output shape -----------------------------------------------------------

def test_output_has_the_agreed_columns():
    cars = clean(make_row())
    assert list(cars.columns) == OUTPUT_COLUMNS


# --- real file (skipped if the CSV is not in data/) -------------------------

@pytest.mark.skipif(not DEFAULT_CSV.exists(), reason="data/vehicles.csv not found")
def test_real_file_loads_and_is_clean():
    cars = VehicleData().load()
    assert len(cars) > 1000
    assert set(cars["fuel"]) <= {"petrol", "diesel"}
    assert cars["year"].min() >= 2015
    assert (cars["l_per_100km"] > 0).all()
    assert not cars.isna().any().any()
