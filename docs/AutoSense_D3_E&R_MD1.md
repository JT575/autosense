# IS3329 – Deliverable 3

## AutoSense – Know the cost before you drive.

### Evaluation & Reflection

John Terce – 124420722

---

## What Works and Why

In my opinion, the main feature of AutoSense works well, as a driver can enter a yearly distance, car size, a fuel type and a yearly limit, and in return receive up to five cars, each with a rounded yearly cost, a reason and an assumptions notice. The part I am proudest of is the AI component, the k-NN, which gives the driver the vehicles they are after based on their budget and does so seamlessly, without needing to know anything about fuel economy figures. All 147 automated tests pass and all 15 scenarios in my test plan passed, which personally gives reasonable confidence that the whole path from form to the shortlist behaves the way I intended it to. I am also pleased with the failure handling: when the k-NN throws an error, takes longer than 3 seconds or returns something unsound, the user is shown a simpler list under a banner instead of a crash, and I tested this with stand-ins that fail on purpose as well as on the real data.

The comparison script also showed me where the k-NN is genuinely useful. Across the 57 cases, the k-NN gave an average of 4.64 different fuel-use figures per shortlist, compared with 3.00 for the plain filter, and only 5 of its shortlists had three or fewer different figures, whereas the plain filter had 35. To put it simply, the k-NN gives the driver a wider spread of cars to choose from, while the plain filter tends to show five very similar ones. This is only true because of a fix, since the new version showed exactly the sane fuel-use figure, and the variety rule I added brought that number down to 0.

## What Does Not Work and Why

During the development of AutoSense, there are features that do no work as well as I would like them to. The k-NN picks slightly thirstier cars than the plain filter, at an average of 9.11L/100km compared to 8.31, and this is because it aims for the middle of the most economical quarter instead of simple taking the cheapest cars. I believe this is a fair trade for more variety, but it does mean that the k-NN is not the cheapest option, and I do not want to claim that it is better in every way. The two lists also have only 2.12 of 5 cars in common on average, which shows that they are different, yet it does not show which one is more useful to a real driver, as I have no way of measuring that without a larger user test.

The other problems are mostly about the data and model itself. The cars come from US fueleconomy.gov test data, so a model may not even be sold in Ireland and the fuel figures come from a different test, while the fuel price is one fixed value for each fuel, which will inevitably go out of date. The diesel data is also thinner than the petrol data, and 10 of the 57 shortlists had fewer than 5 cars for both recommenders. In my view the k-NN is also quite a limited model in terms of what it can do, as it only compares a few numbers, and a generative model could exceed it if more features were added. Finally, a slow k-NN call is abandoned rather than stopped, because Python cannot kill a thread, so as far as I am concerned the slow calls would pile up under real load.

## Limits of the AI and Who is Affected

From my perspective, three types of people could be given a worse or misleading result. The first are Irish drivers, as the app does not fully use cars from the Irish market, so a car on their shortlist may not even be sold here. The second are first-time car buyers, who may think that the figure shown is the full price of owning a car, when it only covers fuel and leaves out servicing, repairs, insurance and tax. The last are drivers who want electric or hybrid car, as there is no facilitation for them at all, and they are left out entirely. The notice on every result does say what is left out, but I believe a notice is easy to ignore, meaning these risks are only reduced and not removed. More generally, the estimate looks more exact than it really is, since a figure such as €1,280 a year depends on US test data, a fixed price and the distance the driver typed in.

## What I Would Change Before Real Users Rely on It

If I had another month, the first thing I would do is replace the US data with Irish data, since this is the biggest weakness of the app and it was also raised by my friend during the walkthrough. I would then add running costs beyond fuel, such as servicing, general maintenance and part replacements, so that a first-time buyer is not left thinking the current figure is the whole cost, and replace the fixed price with a live fuel price to keep track of how petrol and diesel prices fluctuate. I would also look at adding a generative model that could give a more in-depth summary of each car compared to a simple k-NN, although it would need the same failure handling that I built for the k-NN. Before any of this reaches real users, I would move the recommender into its own separate process, which is the first component I would split out, as a process can be stopped when it is too slow, whereas a thread cannot. Having said that, none of these would matter much without a larger user test with people from different backgrounds, as one person is just too small a sample to show how most users would behave.

## What I Take into 4th Year

Looking back over from D1 to D3, the first lesson is that the risks I wrote down early only became real once I measured them. The risk of identical fuel figures way in my D2 design, yet it was not until the comparison script in D3 that I saw it happen in 16 of 47 shortlists, and that the script worked because it compared the k-NN against a simple plain filter. In 4th year, I would compare an AI feature with a simple baseline from the very start, as this shows what the AI is actually adding and catches problems that a few examples would never reveal. The second lesson is that I should check the data fits the users early, since the US-only data turned out to be the biggest weakness of AutoSense, and I could have asked at the beginning whether it really matched the Irish drivers the app is meant for. Planning for failure from the start also paid off, as the fallback I designed for the k-NN in D2 was easy to test in D3, and it is the part of the app I trust the most.

The final lesson is that one walkthrough with my friend found two problems that 139 automated tests had missed, which makes me realise that one person is not enough. If I am working on a full-scale application in 4th Year, I would test with many more people from different demographics, such as different ages, first-time and experienced car buyers, and drivers who are not students, and I would do it much earlier instead of leaving it until the end.
