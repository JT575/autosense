"""Recommendation API component.

The one entry point the front end uses:

    service.recommend({"km_per_year": ..., "size": ..., "fuel": ..., "yearly_limit": ...})

It checks the input, asks the other components for what it needs, and always
answers with a response the front end can show. It never raises to the caller
and never returns an empty page: every outcome has a status and a message.

It reaches the other components only through their interfaces:
    Recommender.recommend(profile)
    CostCalculator.yearly_cost / max_l_per_100km / rounded_yearly_cost
    FixedFuelPrice.price_per_litre / describe
    Explainer.explain(car)

Statuses in the response:
    ok             the full recommendation
    simplified     the recommender failed or gave a bad result; plain fallback used
    limit_too_low  cars exist for that size and fuel, none fit the yearly limit
    no_cars        no cars at all for that size and fuel
    invalid        the input was wrong; "errors" says which fields
    error          even the fallback failed
"""

import math

from autosense.cost_calculator import CostCalculator
from autosense.explainer import Explainer
from autosense.fuel_price import FixedFuelPrice
from autosense.recommender import (
    VALID_FUELS,
    FilterRecommender,
    KnnRecommender,
    Profile,
)
from autosense.vehicle_data import VehicleData

MESSAGES = {
    "ok": "",
    "simplified": (
        "We could not run the full match, so this is a simpler list of cars "
        "with your size and fuel type."
    ),
    "limit_too_low": (
        "No cars matched under your yearly limit. Try a higher limit or a "
        "different car size."
    ),
    "no_cars": (
        "We have no cars with that size and fuel type. Try a different size "
        "or fuel type."
    ),
    "error": "Something went wrong on our side. Please try again in a moment.",
}

NOTICE = (
    "Fuel cost only, rounded estimate. Based on a fuel price of {price}, your "
    "distance, and US test data. Insurance, tax, servicing and depreciation "
    "are not included."
)

LIMIT_TOLERANCE = 1e-6


def _positive_number(value):
    """Return the value as a float above zero, or None if it is blank, text,
    not finite, or not above zero."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(number) or number <= 0:
        return None
    return number


class RecommendationService:
    def __init__(self, cars, recommender, fallback, calculator, fuel_prices, explainer, k=5):
        self.cars = cars
        self.recommender = recommender
        self.fallback = fallback
        self.calculator = calculator
        self.fuel_prices = fuel_prices
        self.explainer = explainer
        self.k = k
        self.sizes = sorted(cars["size"].unique())

    # --- public ---------------------------------------------------------------

    def recommend(self, request):
        errors = self._validate(request)
        if errors:
            return {"status": "invalid", "message": "", "errors": errors, "cars": [], "notice": ""}

        km = _positive_number(request["km_per_year"])
        limit = _positive_number(request["yearly_limit"])
        size, fuel = request["size"], request["fuel"]

        price = self.fuel_prices.price_per_litre(fuel)
        notice = NOTICE.format(price=self.fuel_prices.describe(fuel))
        ceiling = self.calculator.max_l_per_100km(km, price, limit)
        profile = Profile(size=size, fuel=fuel, max_l_per_100km=ceiling)

        if not self._any_cars(size, fuel):
            return self._response("no_cars", [], notice)

        status = "ok"
        cars = self._try(self.recommender, profile)
        if cars is None:  # failed, or the output broke the rules
            status = "simplified"
            cars = self._try(self.fallback, profile)
            if cars is None:
                return self._response("error", [], notice)

        if not cars:
            return self._response("limit_too_low", [], notice)

        shaped = [self._shape(c, km, price, status == "simplified") for c in cars]
        shaped = [c for c in shaped if c["exact_cost"] <= limit + LIMIT_TOLERANCE]
        if not shaped:
            return self._response("limit_too_low", [], notice)
        for c in shaped:
            del c["exact_cost"]
        return self._response(status, shaped, notice)

    # --- steps ----------------------------------------------------------------

    def _validate(self, request):
        errors = {}
        if _positive_number(request.get("km_per_year")) is None:
            errors["km_per_year"] = "Please enter a distance above 0."
        if _positive_number(request.get("yearly_limit")) is None:
            errors["yearly_limit"] = "Please enter a yearly limit above 0."
        if request.get("size") not in self.sizes:
            errors["size"] = "Please choose a car size."
        if request.get("fuel") not in VALID_FUELS:
            errors["fuel"] = "Please choose petrol or diesel."
        return errors

    def _any_cars(self, size, fuel):
        return bool(((self.cars["size"] == size) & (self.cars["fuel"] == fuel)).any())

    def _try(self, recommender, profile):
        """Ask a recommender. Return the cars, or None if it raised or returned
        something that breaks the rules (wrong fuel or size, over the ceiling,
        not a list). A poor result is treated like a failure, so it is never
        shown to the user."""
        try:
            result = recommender.recommend(profile, k=self.k)
        except Exception:
            return None
        if not self._result_is_sound(result, profile):
            return None
        return result

    @staticmethod
    def _result_is_sound(result, profile):
        if not isinstance(result, list) or len(result) > 50:
            return False
        for car in result:
            try:
                if car["fuel"] != profile.fuel or car["size"] != profile.size:
                    return False
                l = float(car["l_per_100km"])
                if not math.isfinite(l) or l <= 0:
                    return False
                if profile.max_l_per_100km is not None and l > profile.max_l_per_100km + LIMIT_TOLERANCE:
                    return False
            except (KeyError, TypeError, ValueError):
                return False
        return True

    def _shape(self, car, km, price, simple):
        return {
            "make": str(car["make"]),
            "model": str(car["model"]),
            "year": int(car["year"]),
            "size": str(car["size"]),
            "fuel": str(car["fuel"]),
            "l_per_100km": round(float(car["l_per_100km"]), 1),
            "yearly_cost": self.calculator.rounded_yearly_cost(car, km, price),
            "reason": self.explainer.explain(car, simple=simple),
            "exact_cost": self.calculator.yearly_cost(car, km, price),
        }

    @staticmethod
    def _response(status, cars, notice):
        return {
            "status": status,
            "message": MESSAGES[status],
            "errors": {},
            "cars": cars,
            "notice": notice,
        }


def build_service(csv_path=None, force_recommender_failure=False):
    """Wire the real components together. This is the one place that knows which
    implementations are used, so swapping one is a change here and nowhere else.

    force_recommender_failure makes the k-NN recommender raise, to demonstrate
    the fallback."""
    cars = VehicleData(csv_path).load() if csv_path else VehicleData().load()

    recommender = KnnRecommender(cars)
    if force_recommender_failure:
        recommender = _AlwaysFails()

    return RecommendationService(
        cars=cars,
        recommender=recommender,
        fallback=FilterRecommender(cars),
        calculator=CostCalculator(),
        fuel_prices=FixedFuelPrice(),
        explainer=Explainer(cars),
    )


class _AlwaysFails:
    """A recommender that always raises, for the fallback demonstration."""

    def recommend(self, profile, k=5):
        raise RuntimeError("recommender failure forced for demonstration")
