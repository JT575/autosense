"""Vehicle Data component.

Loads the fueleconomy.gov vehicles.csv file, cleans it, and returns one row per
car with the columns the rest of AutoSense needs. Nothing else in the project
reads the CSV directly: other components call VehicleData.load().
"""

from pathlib import Path

import pandas as pd

# US test results are in miles per US gallon. This constant converts them to
# litres per 100 km: L/100 km = 235.215 / mpg (US gallons, not imperial).
MPG_TO_L_PER_100KM = 235.215

DEFAULT_CSV = Path(__file__).resolve().parent.parent / "data" / "vehicles.csv"
DEFAULT_MIN_YEAR = 2015

# Columns the other components can rely on.
OUTPUT_COLUMNS = [
    "make",
    "model",
    "year",
    "size",
    "fuel",
    "l_per_100km",
    "displ",
    "cylinders",
]

# fuelType1 values that count as petrol. Diesel is handled on its own.
PETROL_TYPES = {"Regular Gasoline", "Premium Gasoline", "Midgrade Gasoline"}
DIESEL_TYPE = "Diesel"


def mpg_to_l_per_100km(mpg):
    """Convert US miles per gallon to litres per 100 km."""
    return MPG_TO_L_PER_100KM / mpg


def group_size(vclass):
    """Map one of the 34 raw VClass labels onto a small set of clean sizes.

    Returns None for a label that is not recognised, so the row is rejected.
    Order matters: "minicompact" and "subcompact" contain "compact", and
    "minivan" contains "van", so the more specific words are checked first.
    """
    if not isinstance(vclass, str):
        return None
    v = vclass.lower()
    if "two seater" in v:
        return "Two seater"
    if "station wagon" in v:
        return "Station wagon"
    if "pickup" in v:
        return "Pickup"
    if "sport utility" in v:
        return "SUV"
    if "minivan" in v:
        return "Minivan"
    if "van" in v:
        return "Van"
    if "special purpose" in v:
        return "Special purpose"
    if "minicompact" in v:
        return "Minicompact"
    if "subcompact" in v:
        return "Subcompact"
    if "midsize" in v:
        return "Midsize"
    if "large" in v:
        return "Large"
    if "compact" in v:
        return "Compact"
    return None


def group_fuel(fuel_type1):
    """Return "petrol" or "diesel", or None for any other fuel."""
    if fuel_type1 in PETROL_TYPES:
        return "petrol"
    if fuel_type1 == DIESEL_TYPE:
        return "diesel"
    return None


class VehicleData:
    """Loads and cleans the vehicle file.

    Usage:
        cars = VehicleData().load()      # a pandas DataFrame
    """

    def __init__(self, csv_path=DEFAULT_CSV, min_year=DEFAULT_MIN_YEAR):
        self.csv_path = Path(csv_path)
        self.min_year = min_year

    def load(self):
        """Return the cleaned cars, one row per car, with OUTPUT_COLUMNS."""
        raw = pd.read_csv(self.csv_path, low_memory=False)
        return self.clean(raw)

    def clean(self, raw):
        """Clean a raw DataFrame. Kept separate from load() so it can be tested
        on a small table without reading a file."""
        df = raw.copy()

        # 1. Petrol and diesel only. Drop cars with a second fuel (E85 flex
        #    fuel, plug-in hybrids, natural gas) and hybrids, EVs and hydrogen.
        df["fuel"] = df["fuelType1"].map(group_fuel)
        df = df[df["fuel"].notna()]
        df = df[df["fuelType2"].isna()]
        df = df[df["atvType"].isna() | (df["atvType"] == "Diesel")]

        # 2. Recent model years only.
        df = df[df["year"] >= self.min_year]

        # 3. Clean size classes. Unknown labels are rejected.
        df["size"] = df["VClass"].map(group_size)
        df = df[df["size"].notna()]

        # 4. Reject rows with missing or impossible values.
        needed = ["make", "model", "year", "comb08", "displ", "cylinders"]
        df = df.dropna(subset=needed)
        df = df[df["comb08"] > 0]

        # 5. Convert to litres per 100 km.
        df["l_per_100km"] = mpg_to_l_per_100km(df["comb08"])

        # 6. The file has many rows for the same car (different transmissions
        #    or engine codes with identical figures). Keep one of each so the
        #    shortlist does not show the same car twice.
        df = df.drop_duplicates(
            subset=["make", "model", "year", "size", "fuel", "l_per_100km",
                    "displ", "cylinders"]
        )

        return df[OUTPUT_COLUMNS].reset_index(drop=True)
