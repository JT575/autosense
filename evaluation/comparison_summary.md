# k-NN vs plain filter: comparison summary

Cases: 57 (every size and fuel with cars, 3 limits each). Both gave a full shortlist of 5 in 47 of them.

## Overlap
- Average overlap: **2.12 of 5** cars shared (same make and model).
- Identical shortlists: **2** of 57 cases.
- No cars in common: **4** of 57 cases.

## Shortlist profile (average over the 47 full-shortlist cases)
| Measure | k-NN | Plain filter |
|---|---|---|
| Fuel use (L/100 km) | 9.11 | 8.31 |
| Engine size (litres) | 2.27 | 2.04 |
| Cylinders | 4.48 | 4.31 |
| Distinct fuel-use figures in the 5 | 4.64 | 3.00 |

## Repetition (the 'shortlist cars share identical figures' risk)
(Counted over the 47 cases where both gave a full shortlist of 5.)
- Shortlists where all 5 cars share one fuel-use figure: k-NN **0**, plain **0**.
- Shortlists with 3 or fewer distinct figures: k-NN **5**, plain **35**.

## Effect of the variety rule (k-NN before and after)
| Measure | k-NN before | k-NN now | Plain filter |
|---|---|---|---|
| Average distinct figures in the 5 | 1.94 | 4.64 | 3.00 |
| Shortlists where all 5 share one figure | 16 | 0 | 0 |
| Shortlists with fewer than 5 cars | 10 | 10 | 10 |

## Short shortlists (fewer than 5 cars)
- k-NN: **10** cases. Plain filter: **10** cases.

## Reading the numbers
- Overlap is how different the two methods really are. A low overlap means k-NN is choosing different cars, not just re-sorting the same ones.
- A higher fuel use for k-NN means it picks more typical cars than the single most economical ones. That is by design (see KnnRecommender), but it also means the plain filter is cheaper to run on average.
- Distinct figures near 5 means little repetition.
