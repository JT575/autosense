"""Fuel Price Source component.

The prototype uses a fixed price per litre for each fuel. The Cost Calculator
never reads these numbers itself: it is handed a price. That keeps the price
source replaceable, so a live-price version only has to offer the same method,
price_per_litre(fuel).
"""


class FixedFuelPrice:
    """A fixed, dated price per litre in euro."""

    # OUTsurance, 2025 Car Running Cost Guide (published 17 July 2025).
    PRICES = {"petrol": 1.76, "diesel": 1.68}
    AS_OF = "July 2025"
    SOURCE = "OUTsurance 2025 Car Running Cost Guide"

    def price_per_litre(self, fuel):
        """Return the price in euro per litre for "petrol" or "diesel"."""
        try:
            return self.PRICES[fuel]
        except KeyError:
            raise ValueError(f"No fuel price for {fuel!r}") from None

    def describe(self, fuel):
        """A short sentence for the assumptions notice on the results screen."""
        return f"{self.price_per_litre(fuel):.2f} euro per litre ({self.AS_OF})"
