"""Cost Calculator component.

Works out the estimated yearly fuel cost of one car:

    yearly cost = km per year / 100 * litres per 100 km * price per litre

It knows nothing about the data file, the recommender or where the price comes
from. It is given a car (anything with an "l_per_100km" entry, such as a row from
VehicleData), a distance and a price.
"""

# Figures shown to the user are rounded to the nearest 10 euro, so a fuel-only
# estimate does not look more exact than it is.
ROUND_TO_EURO = 10


class CostCalculator:
    def yearly_cost(self, car, km, fuel_price):
        """Exact estimated yearly fuel cost in euro.

        car: a mapping or table row with an "l_per_100km" value
        km: distance driven per year (km), zero or more
        fuel_price: euro per litre, above zero
        """
        if km < 0:
            raise ValueError("km must not be negative")
        if fuel_price <= 0:
            raise ValueError("fuel_price must be above zero")

        l_per_100km = car["l_per_100km"]
        if not l_per_100km > 0:  # also catches missing values (NaN)
            raise ValueError("l_per_100km must be above zero")

        return km / 100 * l_per_100km * fuel_price

    def max_l_per_100km(self, km, fuel_price, yearly_limit):
        """The thirstiest car (litres per 100 km) that still fits the yearly limit.

        This is the same formula as yearly_cost, rearranged. The Recommendation
        API uses it to turn the user's yearly limit into a fuel-use ceiling.
        """
        if km <= 0:
            raise ValueError("km must be above zero")
        if fuel_price <= 0:
            raise ValueError("fuel_price must be above zero")
        if yearly_limit <= 0:
            raise ValueError("yearly_limit must be above zero")
        return yearly_limit / (km / 100 * fuel_price)

    def rounded_yearly_cost(self, car, km, fuel_price):
        """The same estimate, rounded for display."""
        cost = self.yearly_cost(car, km, fuel_price)
        return int(round(cost / ROUND_TO_EURO)) * ROUND_TO_EURO
