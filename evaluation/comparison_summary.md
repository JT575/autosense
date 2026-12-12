# k-NN vs plain filter: comparison summary

To test whether the k-NN was actually worth having, I compared it against the plain filter on 57 cases, which covered every car size and fuel type in the data at three different yearly limits. Both recommenders returned a full shortlist of 5 cars in 47 of these cases, so the averages below are taken from those.

## How different the two shortlists are

On average, 2.12 of the 5 cars were shared between the two lists. The shortlists were identical in 2 cases and had no cars in common in 4 cases, which shows how much the k-NN is choosing its own cars instead of just re-sorting the same ones.

## What the shortlists look like

| Measure | k-NN | Plain filter |
|---|---|---|
| Fuel use (L/100 km) | 9.11 | 8.31 |
| Engine size (litres) | 2.27 | 2.04 |
| Cylinders | 4.48 | 4.31 |
| Different fuel-use figures in the 5 | 4.64 | 3.00 |

The k-NN aims at a typical car from the most economical quarter of the group, whereas the plain filter goes straight for the most economical cars, so I expected the k-NN figures to be a little higher, and this is by design. It also means the plain filter would give a lower running cost if that was all the user cared about.

## Repeated figures (the 'identical figures' risk from D2)

Out of the 47 full shortlists, there were 0 where all five k-NN cars showed the same fuel-use figure, against 0 for the plain filter. There were 5 k-NN shortlists and 35 plain filter shortlists with three or fewer different figures.

## Before and after the variety rule

| Measure | k-NN before | k-NN now | Plain filter |
|---|---|---|---|
| Different fuel-use figures in the 5 (average) | 1.94 | 4.64 | 3.00 |
| Shortlists where all 5 share one figure | 16 | 0 | 0 |
| Shortlists with fewer than 5 cars | 10 | 10 | 10 |

The variety rule makes the k-NN skip a car if one it has already picked shows the same fuel-use figure, and it only reuses repeats when there are not enough different figures to fill the list. The number of short shortlists did not change, so those come from the data (for example the thin diesel cover) and not from the AI.

## Reading the numbers

- A low overlap means the k-NN is choosing different cars.
- A higher fuel use for the k-NN is expected, as it picks more typical cars.
- Different figures near 5 means very little repetition.
