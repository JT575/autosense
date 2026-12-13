# IS3329 – Deliverable 3

## AutoSense – Know the cost before you drive.

### Test Report

John Terce – 124420722

---

## Test Approach

Throughout the development of AutoSense, I tested the prototype at four different levels, and I can confirm that all 147 automated tests currently pass on my own laptop, which runs Python 3.13.7 and pytest 9.2.0 on Windows. Each level was chosen to check a different part of the application, so that a problem in one component would not be hidden behind others.

The first level is the unit tests, which check each component on its own using made-up cars: Vehicle Data, Cost Calculator, the Recommender (both the k-NN and the plain filter) and the Explainer. The second level is the service tests, which check the Recommendation API, including the input checks, the yearly limit, the fallback and the failure cases, with the AI replaced by stand-ins that fail on purpose. The third level is the front end tests, where the Flask test client is used to check both screens, such as form, the shortlist, the messages and whether typed text is handled safely. Finally, the real data tests run the real service and the real app on the real fueleconomy.gov file, which in my view is the most important level since it checks the whole path from form to the shortlist.

Outside of pytest, I also carried out a usability walkthrough with one person, which is explained in Section 5, and I wrote a comparison script (`evaluation/compare_recommenders.py`) that measures the k-NN against the plain filter on all 57 size, fuel and limit cases.

## Test Plan and Results

| Scenario | Expected Result | Test Files | Result |
|---|---|---|---|
| A valid request, e.g. Compact, petrol, 10,000km, €1,500 | Up to 5 cars, each with name, year, yearly cost, reason and the fields the screen shows | test_api, test_app | Pass |
| Cost is worked out correctly | Matches a hand calculation, rounded to the nearest €10, never over the limit | test_cost_calculator, test_api | Pass |
| Petrol and diesel prices | Petrol €1.76 and diesel €1.68 per litre, shown with the date in the notice | test_cost_calculator, test_api | Pass |
| Bad distance or limit (blank, text, 0, negative, nan, inf) | A message on that field, the form stays on screen, typed answers are kept | test_api, test_app | Pass |
| Missing or unknown size and fuel | A message for each missing choice, all reported at once | test_api, test_app | Pass |
| Limit too low, e.g. €1,000 at 12,000km | A clear message that says what the cheapest car costs, and that amount really works as a limit | test_api, test_app | Pass |
| No cars for that fuel size and fuel | A message, not an empty page | test_api | Pass |
| Shortlist rules, on both recommenders | Right fuel and size, under the fuel-use ceiling, one per car model, never more than 5, same input gives the same list | test_recommender | Pass |
| Variety rule (new implementation) | Five cars do not all show the same fuel-use figure, and the list is still filled when figures run out | test_recommender | Pass |
| Data cleaning | Electric, second-fuel, pre-2015, missing or impossible and duplicate rows are dropped; 34 labels map to 12 sizes | test_vehicle_data | Pass |
| Reasons are honest | Typical and thirsty cars are described fairly, with no comparison across fuels | test_explainer | Pass |
| Privacy and safety | Typed HTML is escaped, the request log is off, and the Change my answers link keeps the answers | test_app | Pass |
| Unknown web address | A 404 page, no crash | test_app | Pass |
| Whole path on the real file | Read vehicles.csv loads clean, and the real service and app return valid shortlists | test_vehicle_data, test_recommender, test_api, test_app | Pass |
| Assumptions notice | Every result shows the price, the distance, US data, what is left out and a prompt to check the model is sold in Ireland | test_api, test_app | Pass |

## Automated Test Evidence

When I ran `py -m pytest` from the project folder, the result was 147 passed in 5.94 seconds, with none skipped. This is an increase from 139 tests in D2, as I added 4 tests for the variety rule and another 4 for the limit-too-low hint, which came from the usability walkthrough. The table below shows how these tests are divided between the components.

| Test File | Component Tested | Tests |
|---|---|---|
| test_vehicle_data.py | Vehicle Data | 33 |
| test_cost_calculator.py | Cost Calculator and Fuel Price | 16 |
| test_recommender.py | Recommender (k-NN and plain filter) | 38 |
| test_explainer.py | Explainer | 6 |
| test_api.py | Recommendation API | 39 |
| test_app.py | Front end | 15 |
| **Total** | | **147** |

The terminal with all 147 tests passing:

![The terminal with all 147 tests passing](images/figure1_tests_passing.png)

## AI Failure and Poor-output Tests

One of main requirements of this deliverable is that the application should not crash or mislead the user when the AI component fails, so I tested this in multiple ways. If the k-NN throws an error, takes too long or returns a bad answer, the user is given the plain filter list under a “simpler list” banner instead. To test this, I replaced the k-NN with stand-ins that misbehave on purpose, and every case in the table passes in the test_api.py.

| AI Failure | How it is simulated | Expected Behaviour | Result |
|---|---|---|---|
| The model raises an error | A stand-in that throws an exception | Falls back to the plain filter and shows the banner | Pass |
| Wrong answer: a diesel car for a petrol request | A stand-in that returns a diesel car | Result rejected, plain filter used | Pass |
| Wrong answer: a car over the fuel-use ceiling | A stand-in that returns a 40 L/100km car | Result rejected, plain filter used | Pass |
| Malformed answer: text instead of a list | A stand-in that returns “rubbish” | Results rejected, plain filter used | Pass |
| Malformed answer: cars with missing fields | A stand-in that returns a car with only a make | Results rejected, plain filter used | Pass |
| Too slow | The same stand-in that answers correctly after 1 second, against a shorter limit in the test | Dropped after the time limit (3 seconds in the app), plain filter used | Pass |
| Fast enough | The same stand-in inside the limit | The k-NN answer is used and no banner appears | Pass |
| The fallback respects the rules | Force a failure, then check the list | Still the right fuel, under the limit | Pass |
| Both the model and the fallback fail | Two stand-ins that both throw | A calm message, no crash, nothing raised to the caller | Pass |
| Failure on the real data and the real app | Environment variable AUTOSENSE_FORCE_FAILURE=1 | 5 plain-filter cars and the banner on screen | Pass |

The failure on the real data and the real app is also a manual demo, as I started the app with the environment variable set and the banner appeared above the simpler list, with the screenshot saved in the evidence folder. This is the risk mitigation that I will show in my demo.

The fallback banner above the plain-filter list:

![The fallback banner above the plain-filter list](images/figure2_fallback_banner.png)

## Usability Walkthrough and What Changed

To find problems that automated tests cannot, I asked on friend to use AutoSense for the first time while I watched without giving any help. He was given three tasks: finding a Compact petrol car at 12,000km a year and €1,200, trying a limit that was far too low, and then changing his answers to try diesel. In total, two of his findings led to changes in the app, while the other two confirmed limitations that I had already logged.

**Finding 1:**

The first finding was that the message for a limit that is too low gave us no idea how high the limit should be. My friend tried €100 and then €1,000, and both showed “No cars matched”, after which he asked what happens if he only wants to spend €1,000 a year on fuel and the guessed higher limits under something worked. To fix this, the message now says what the cheapest car of that size and fuel costs, which is about €1,280 a year for a compact petrol car at 12,000km, and the amount is rounded up so that it works when it is typed in as a new limit. I added 4 new tests for this, including one where it checks that the suggested limit really does return cars, and the before and after screenshots show the difference (using the testing interface).

**Finding 2:**

The second finding was that he thought the interface looked bland, although it was only a test interface at the time. In response, I redesigned the front end with a landing page, a clearer form, and shortlist cards that show the cost and a bar of how much of the yearly limit each car uses. The wording and the rules of the app were not changed, so all the tests still pass, and the before and after screenshots are included as evidence.

**Finding 3:**

The third finding did not need any changes to the code, as it confirmed a limitation that I had already logged. He noted that the cars come from the US test data, which may not be reliable for the Irish market, and he suggested using Irish data if any exists. The notice on every result already tells users to check that a model is sold in Ireland, so Irish data could possibly be a considerable option, with the notice text and test_app as the evidence.

**Finding 4:**

The fourth finding was the same story. He also pointed out that fuel prices fluctuate, which is true, as the app uses one fixed price per fuel with its date shown in the notice, so no code change was needed here either. A live price source could be another option to consider here, with the notice text and test_api as the evidence.

The limit-too-low message before and after the change (using the old test interface):

Before:

![Limit-too-low message before the change](images/figure3_limit_too_low_before.png)

After:

![Limit-too-low message after the change](images/figure3_limit_too_low_after.png)

Front web page redesign:

![Front web page redesign](images/figure4_front_page_redesign.png)

The comparison script also found a fifth problem. In 16 of the 47 full shortlists, all five k-NN cars showed exactly the same fuel-use figure, which was the “identical figures” risks from D2. After I added a variety rule this count dropped to 0, with the average rising from 1.94 to 4.64 different figures per shortlist (4 new tests).

Undoubtedly, a walkthrough with one person is quite small, so it cannot show how most users would behave. Nonetheless, it found real problems before real users rely on the app.

## Generative AI Declaration

I used Claude (Anthropic) as a tool while working on D3. It helped me to understand how to write the code for the variety rule, the limit-too-low hint and the redesigned front end via HTML, to assist me in writing the extra tests and the comparison script and to explain parts of the brief and certain blocks of code to me when I was unsure. It also helped me to structure the layout of this test report, including suggesting different formats for the test plan and results table. The final decisions are evaluated and refined by me. I chose what to improve in D3, I ran the usability walkthrough with a friend, I ran the tests and the comparison script on my own laptop, and I checked the results and the numbers in this report against what I saw on my own screen. The AI component inside AutoSense itself is the k-NN recommender built with SciKit-Learn, and it does not use a generative model.
