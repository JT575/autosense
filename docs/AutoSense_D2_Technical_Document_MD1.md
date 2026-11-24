# IS3329 – Deliverable 2

**AutoSense – Know the cost before you drive.**

**Technical Document**

John Terce – 124420722

## Current Architecture

The architecture is still the modular monolith I chose in D1: one application, split into modules that each have one job and are only reached through their interfaces between them. The updated architecture diagram shows the current components and the interfaces between them. The component boundaries did not change, but the flow through them changed in five places, which are shown in the updated flowchart.

### Current Architecture Diagram

![Current Architecture Diagram](figure1_architecture.png)

### Updated Flowchart

![Updated Flowchart](figure2_updated_flowchart.png)

### Limit Applied Earlier

In D1, the yearly limit was only checked after the cost was worked out. I now use the Cost Calculator to turn the limit into a fuel-use ceiling before the search starts, so every car the Recommender looks at already fids the limit, and I check the limit again after costing as a safety net.

### Fuel Price

In D1, the Cost Calculator was going to read the fuel price. In the build, the Recommendation API reads the price for the chosen fuel and passes it in, which still matches the yearly_cost(car, km, fuel_price) interface from D1.

### Vehicle Data

The file is now loaded and cleaned once when the app starts, instead of on every request, and the Recommender then filters by fuel type and size.

### Failure Handling

The fallback now runs in three cases: when the Recommender raises an error, when it does not answer within 3 seconds, or when its result breaks the rules (wrong fuel or size, or over the limit). If the fallback fails as well, the user sees an error message instead of an empty page.

### Recommender

The real k-NN model was built in D2, whereas D1 planned a mock for this stage.

## Deviation Log

| Decision | Context | Alternatives considered | Consequence | To reach target |
|---|---|---|---|---|
| I grouped the 34 vehicle classes into 12 sizes | 34 labels is too many for a simple form | Show all 34, or use 3 broad sizes | Clear choice of 12, but some detail is lost (small and standard pickups both become Pickup) | Map each label to the size names used in Ireland |
| Petrol and diesel only, with no hybrids | A yearly fuel cost needs one fuel and one price | Include hybrids using the combined mpg figure | Estimates stay simple, but hybrids and EVs cannot be recommended | Add a price per fuel type, then include hybrids |
| Model years 2015 and later only | Older cars skewed the results in the CSV file | No cut-off | 11,438 cars remain, but owners of older cars get not match | Let the driver change cut-off |
| Duplicates removed, and one car per make and model | Many rows were near copies of the same car | Show all matching rows | Five different models per shortlist, but the trim choice is hidden | Show trims as an expandable detail |
| One fixed price per fuel (petrol €1.76, diesel €1.68 per litre, July 2025) | D1 planned one price, but the two fuels cost different amounts | One price for both, or a live price | Repeatable and easy to test, but it goes out of date | Add a live price class behind the same interface |
| Year cost rounded to the nearest €10 | US test data and a fixed price cannot support an exact figure | Exact cost, or nearest euro | Reads as an estimate, but small differences disappear | Round more finely once live prices and Irish figures exist |
| k-NN targets the typical car in the most economical quarter | The typical car of the whole group returned five luxury performance cars | The typical car of the whole group, or the single cheapest car | Economical, similar-sized shortlists, but this target was not in D1 | Test other targets against the plain filter in D3 |
| Limit applied before the search (as a fuel-use ceiling) and checked again after | D1 checked only after cost, which could leave fewer than five cars | Check only after costing | Every candidate already fits, and the second check catches the edge cases | None needed, as there is a new flow order as seen in the flowchart. |
| Soundness check on the recommender’s output | The brief asks for a fallback on poor output, not only errors | Fall back on errors only | Wrong fuel or size, over the limit, or a malformed result triggers the plain list | Add checks for duplicates and similarity |
| 3-second time limit on the recommender | The brief names a timeout, and the real k-NN takes about 0.07 seconds | No time limit (the gap in my first version) | A slow answer is dropped for the plain list. Python cannot kill a thread, so it is abandoned | Run the recommender as a separate process |
| Flask front end over a service that does not depend on Flask | The API must be testable without a web server | Put logic inside Flask routes | Components are tested without a web server, and the pages have their own tests | Swap in another front end using the same service |
| US data used as it is, with no Irish adjustment | The Irish dataset was only a list of car names | Filter by an Irish name list, or adjust the figures | Thin diesel cover (20 compact and 20 midsize), and estimates only | Add an Irish source and more diesel cars |
| Real k-NN built in D2, not a mock | D1 planned a mock for D2 and k-NN for D3 | Mock in D2 as planned | AI and fallback are tested in D2 and the swap is still shown by the plain filter and test stand-ins | None needed, as D3 evaluates k-NN against the plain filter |
| Three interface names and inputs changed | D1 said names could change, recommend_cars(request), explain(match, profile) became explain(car, simple), and recommend (profile) gained k and a fuel-use ceiling | Keep the D1 names | Names match the code, and CostCalculator gained max_l_per_100km and rounded_yearly_cost | Update the D1 interface list |

## Risk Update

All seven risks from D1 now have a mitigation in the code. While checking the code against D1, I found two gaps, the missing Ireland availability prompt and the answers appearing in the server log, and I fixed both. I have also added five new risks.

### Progress on the D1 Risks

- **A rounded figure looks exact**
  I round the cost to the nearest €10, and the notice “Fuel cost only, rounded estimate” shows the fuel price, distance and data source beside every result. This is done and covered by tests in test_api.py and test_app.py.

- **US market cars are not sold in Ireland**
  The form footnote and the notice say data is US-based, and the notice asks the user to check a model is sold in Ireland. This is done. The availability prompt was missing at first, and I added it after checking the code against D1 (test_app.py).

- **The recommender fails, or no cars fit the limit**
  The plain filter takes over with a “simpler list” banner, and clear messages appear when the limit is too low or no cars exist. I also added a check on the quality on the answer and a 3-second time limit. This is done, and this is the mitigation I will demonstrate in D3 (tests in test_api.py, and a forced-failure demo with AUTOSENSE_FORCE_FAILURE=1).

- **US and imperial gallons mixed up**
  There is one conversion function (235.215 divided by mpg, using US gallons) in vehicle_data.py and nowhere else. This is done and checked by test_conversion_matches_hand_calculation in test_vehicle_data.py.

- **The fuel price goes out of date**
  The price is held in one place (FixedFuelPrice), and its date and source are shown in the notice. This is done, although the price will still go stale over time (fuel_price.py and a date check in test_api.py).

- **A bad or altered vehicle file**
  The file comes straight from fueleconomy.gov, and cleaning rejects missing or impossible values, electric and second-fuel cars, old cars, unknown sizes and duplicates. This is done in (test_vehicle_data.py).

- **Distance and limit saved in logs**
  Nothing is stored, there are no accounts, and answers are held for one request only. I also switched off the server request log, because the Change My Answers link puts the answers in the web address. This is done, and I found the logging gap during this check and fixed it (log test in test_app.py, and I checked the server output by hand).

### New Risks

- **Diesel cover is thin**
  There are only 20 compact and 20 midsize diesel cars, so diesel drivers often get few or no cars. I rate the likelihood high and the impact medium. The no-cars and limit-too-low messages are in place, and I would add a wider or Irish diesel source.

- **k-NN gives the same shortlist as the plain filter**
  If it does, the AI adds little. I rate both the likelihood and the impact medium. I will compare it with the plain filter in D3 and report the result honestly.

- **Shortlist cars can share identical figures**
  For example, five cars can sit at 7.6 litres per 100km, which makes the list look repetitive. I rate the likelihood medium and the impact low. I will look at this in the D3 usability walkthrough and consider s different target.

- **The submitted zip leaves out data/vehicles.csv**
  The real data tests would then skip, and the app would not start. I rate the likelihood medium and the impact high. I will include the file and run the README on a clean copy before submitting.

## Generative AI Declaration

I used Claude (Anthropic) as a coding assistant. Claude helped me write the Python code and the unit tests for the AutoSense prototype, working from the design in my D1 document, and it helped me format the deviation log and identify any new risks found in D2. It also assisted me in the conceptualisation of the updated architecture diagram from the finished code. The original idea for AutoSense came from me, although Claude recommended adjustments and revisions as D2 was being developed. Again, I downloaded the fueleconomey.gov CSV dataset myself. I ran the full test suite on my own laptop, ran the application and checked the output in the browser, tested the fallback by forcing the recommender to fail and committed the work to git in stages. I also compared D1 and D2 to confirm that it aligns with expectations.
