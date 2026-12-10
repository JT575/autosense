"""Recommender component (the AI component).

Everything the rest of AutoSense knows about recommending is one method:

    recommender.recommend(profile, k=5) -> list of cars (dicts)

Two implementations sit behind it:

    KnnRecommender     the real one: nearest neighbours (scikit-learn)
    FilterRecommender  the simple one: filter, then sort by fuel use. It is the
                       baseline for the D3 comparison and the fallback if the
                       k-NN recommender fails.

Swapping one for the other changes one line where the recommender is created.
Nothing else in the code imports scikit-learn or knows which one is running.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

import numpy as np
import pandas as pd
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler

VALID_FUELS = ("petrol", "diesel")

# The three numbers k-NN compares cars on
FEATURES = ["l_per_100km", "displ", "cylinders"]

@dataclass(frozen=True)
class Profile:
    """What the recommender is told about the user.

    size: one of the clean size names from VehicleData (for example "Compact")
    fuel: "petrol" or "diesel"
    max_l_per_100km: the thirstiest car the user's yearly limit allows, or None
        for no limit. The API works this out with the Cost Calculator.
    """

    size: str
    fuel: str
    max_l_per_100km: Optional[float] = None

    def __post_init__(self):
        if self.fuel not in VALID_FUELS:
            raise ValueError(f"fuel must be one of {VALID_FUELS}, not {self.fuel!r}")
        if self.max_l_per_100km is not None and self.max_l_per_100km <= 0:
            raise ValueError("max_l_per_100km must be above zero")


class Recommender(ABC):
    """The interface. Every recommender takes the cars once, then answers
    recommend(profile) with up to k cars, best first."""

    def __init__(self, cars):
        self.cars = cars

    @abstractmethod
    def recommend(self, profile, k=5):
        ...

    # shared helpers (plain filtering, no machine learning)

    def _candidates(self, profile):
        """Cars of the right fuel and size that fit under the fuel-use ceiling."""
        df = self.cars
        df = df[(df["fuel"] == profile.fuel) & (df["size"] == profile.size)]
        if profile.max_l_per_100km is not None:
            df = df[df["l_per_100km"] <= profile.max_l_per_100km]
        return df

    @staticmethod
    def _one_per_model(df, k):
        """Keep the first car of each make and model, so the shortlist is not
        five model years of the same car. df must already be in best-first order."""
        chosen = df.drop_duplicates(subset=["make", "model"]).head(k)
        return chosen.to_dict("records")


class FilterRecommender(Recommender):
    """Filter by fuel and size, keep cars under the limit, most economical first."""

    def recommend(self, profile, k=5):
        pool = self._candidates(profile)
        if pool.empty:
            return []
        ordered = pool.sort_values(["l_per_100km", "make", "model", "year"])
        return self._one_per_model(ordered, k)


class KnnRecommender(Recommender):
    """Nearest neighbours.

    1. Filter by fuel and size, and drop cars over the fuel-use ceiling.
    2. Scale fuel use, engine size and cylinders so no one number dominates.
    3. Build a "target car" for the query: the typical car among the most
       economical quarter of what is left (the median of each feature).
    4. Return the cars nearest to that target, one per model. Cars that are
       equally near are put in order of fuel use, then by name, so the order
       never depends on the order of the file.

    Why the target is an economical car: the tool exists to show what a car
    costs to run, so it looks for cars similar to a typical economical car of
    that size and fuel, and not for the cheapest outlier (an unusual engine
    that happens to use the least fuel).

    There is no training step. The scaler is fitted on the data and the
    neighbour search is exact, so the same data and the same profile always give
    the same shortlist.
    """

    ECONOMICAL_SHARE = 0.25

    # D3 change: prefer cars with different fuel-use figures, so a shortlist is
    # not five cars that all show the same number (see _varied). Set to False to
    # get the D2 behaviour back, which the evaluation script uses for "before".
    VARIETY = True

    def recommend(self, profile, k=5):
        group = self.cars[
            (self.cars["fuel"] == profile.fuel) & (self.cars["size"] == profile.size)
        ]
        pool = self._candidates(profile)
        if pool.empty:
            return []

        scaler = StandardScaler().fit(group[FEATURES])
        pool_scaled = scaler.transform(pool[FEATURES])

        # The target: median features of the most economical quarter of the pool.
        quarter = max(1, int(np.ceil(len(pool) * self.ECONOMICAL_SHARE)))
        economical = pool.sort_values("l_per_100km").head(quarter)
        target = economical[FEATURES].median()
        target_scaled = scaler.transform(target.to_frame().T)

        # Search every candidate, so that after keeping one car per model there
        # are still enough left to fill the shortlist.
        search = NearestNeighbors(n_neighbors=len(pool), metric="euclidean")
        search.fit(pool_scaled)
        distances, positions = search.kneighbors(target_scaled)

        nearest = pool.iloc[np.asarray(positions[0])].copy()
        nearest["_distance"] = np.round(distances[0], 6)
        nearest = nearest.sort_values(
            ["_distance", "l_per_100km", "make", "model", "year"]
        ).drop(columns="_distance")
        if self.VARIETY:
            return self._varied(nearest, k)
        return self._one_per_model(nearest, k)

    def _varied(self, nearest, k):
        """Like _one_per_model, but a car is skipped if an already chosen car has
        the same fuel-use figure (to one decimal, as the user sees it).
        Skipped cars are only used to fill the list when there are not enough
        different figures to reach k, so the shortlist is never shorter than
        before. nearest must already be in best-first order."""
        one_each = nearest.drop_duplicates(subset=["make", "model"])
        shown = one_each["l_per_100km"].round(1)
        first_of_figure = ~shown.duplicated()
        chosen = pd.concat([one_each[first_of_figure], one_each[~first_of_figure]])
        # keep the nearest-first order inside each group (concat already does),
        # then take k
        return chosen.head(k).to_dict("records")
