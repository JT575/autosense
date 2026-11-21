# AutoSense

AutoSense helps a driver find cars that fit a yearly running-cost limit. The user
enters how far they drive, a car size, a fuel type (petrol or diesel) and the most
they want to spend per year. The tool returns up to five similar cars, each with a
rounded estimated yearly fuel cost, a one-line reason, and a notice about the
assumptions behind the figure.

It uses the public US fuel economy file from fueleconomy.gov and a nearest-neighbour
(k-NN) recommender. This is a student prototype (IS3329, Deliverable 2). The costs
are fuel only, based on US test data and a fixed fuel price, and are not exact.

## Requirements

- Python 3.10 or newer
- The vehicle data file `data/vehicles.csv` (included in the zip; it can also be
  downloaded from https://www.fueleconomy.gov/feg/download.shtml)

## Install

From the project folder (the one that contains this README):

    py -m pip install -r requirements.txt      (Windows)
    python3 -m pip install -r requirements.txt (macOS / Linux)

## Run

    py run.py                                  (Windows)
    python3 run.py                             (macOS / Linux)

Then open http://127.0.0.1:5000 in a browser.

To demonstrate the fallback (the recommender is forced to fail):

    $env:AUTOSENSE_FORCE_FAILURE=1; py run.py          (Windows PowerShell)
    AUTOSENSE_FORCE_FAILURE=1 python3 run.py           (macOS / Linux)

The results page then shows a banner saying it is a simpler list.

The same fallback is used if the recommender raises an error, returns a result that
breaks the rules (wrong fuel or size, over the cost limit), or does not answer within
3 seconds (`RECOMMENDER_TIMEOUT_SECONDS` in `autosense/api.py`).

## Test

    py -m pytest                               (Windows)
    python3 -m pytest                          (macOS / Linux)

## How the code maps onto the architecture

One module per component in the architecture diagram:

| Component              | Module                          | Interface used by others                       |
|------------------------|---------------------------------|------------------------------------------------|
| Web front end          | `autosense/app.py`, `templates/`| sends the four answers to the API              |
| Recommendation API     | `autosense/api.py`              | `RecommendationService.recommend(request)`     |
| Vehicle Data           | `autosense/vehicle_data.py`     | `VehicleData.load()`                           |
| Recommender (AI)       | `autosense/recommender.py`      | `Recommender.recommend(profile, k)`            |
| Cost Calculator        | `autosense/cost_calculator.py`  | `yearly_cost`, `max_l_per_100km`, `rounded_yearly_cost` |
| Explainer              | `autosense/explainer.py`        | `Explainer.explain(car)`                       |
| Fuel price source      | `autosense/fuel_price.py`       | `price_per_litre(fuel)`, `describe(fuel)`      |

The recommender has two implementations behind the same interface: `KnnRecommender`
(the AI component) and `FilterRecommender` (a plain filter, used as the fallback and
as the baseline for evaluation). `build_service()` in `api.py` is the one place that
chooses which implementations are used.

## Data

`data/vehicles.csv` is the fueleconomy.gov vehicle file (about 50,000 rows). The
Vehicle Data module keeps petrol and diesel cars from model year 2015, groups the
vehicle classes into 12 sizes, converts miles per gallon to litres per 100 km, and
removes duplicates. No personal data is used or collected.
