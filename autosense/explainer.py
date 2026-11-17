"""Explainer component.

Writes the one-line "Why" for a suggested car, in plain words. It only states
things it can check in the data: the size class, the fuel type, and how the
car's fuel use compares with other cars of the same size and fuel.
"""


class Explainer:
    def __init__(self, cars):
        self.cars = cars

    def explain(self, car, simple=False):
        """A single sentence. simple=True gives the plainer wording used when the
        full match could not be run."""
        size, fuel = car["size"], car["fuel"]
        if simple:
            return f"Same size class ({size}) and fuel type ({fuel})."

        group = self.cars[(self.cars["fuel"] == fuel) & (self.cars["size"] == size)]
        if group.empty:
            return f"Same size class ({size}) and fuel type ({fuel})."

        # Share of comparable cars that use MORE fuel than this one.
        pct = round(float((group["l_per_100km"] > car["l_per_100km"]).mean()) * 100)
        if pct >= 60:
            return f"Same size class and uses less fuel than {pct}% of {fuel} {size} cars in the data."
        if pct >= 40:
            return f"Same size class and uses about as much fuel as a typical {fuel} {size} car."
        return (
            f"Same size class and uses more fuel than most {fuel} {size} cars, "
            "but fits your yearly limit."
        )
