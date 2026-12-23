# Test protocol, written before any model was trained

Written 2026-12-22. Private, local, no paid API call. Changes after the first run are listed at the end, never edited in place.

## Question
The city closes a request. Which residents should it call back first, because they will say they are unhappy? Does a model find more of them than a rule a team could build in a spreadsheet?

## Data
- Cincinnati "Customer Service Requests (CSR) Survey Feedback Responses" (`umfh-cri7`, Public Domain), 31,625 rows, downloaded 2026-12-22 without address, map position or postcode. SHA-256 `9da9767c0cfcb27ab53efc84b1aad8f3a8a79493835fbda6a44d877feeb79bbe`.
- Kept: closed from 2015-10-01 to 2022-09-30, with an answer to the overall satisfaction question. One row per request number; requests with contradictory answers are dropped.
- Unhappy = "Unsatisfied" or "Very Unsatisfied".

## Time
- Learning: closed before 2021-09-01. Then a 30-day gap, because the file does not say when an answer arrived.
- Exam: closed from 2021-10-01 to 2022-09-30. Sealed in its own file, opened once.
- Choices (rule, model, settings) use four rolling windows inside the learning years, starting 2019-09-01, 2020-03-01, 2020-09-01 and 2021-03-01, six months each, each trained on requests closed at least 30 days earlier.

## What may be used
Known on the closing day: request type, team, department, channel, dates and hour of the request, closing date, planned dates and delays.
Never used: any `csr_svy_*` answer, `date_status_change` and `time_status_change` (they can move after the survey), request number.
Neighborhood is left out of the main model: it can stand in for income or origin. Its effect is reported once, separately.

## Contestants
- Chance: the average share of unhappy people.
- Rule 1, lateness: the most days past the planned date first.
- Rule 2, type: past share of unhappy people for that request type, pulled towards the average for rare types (20 pseudo-answers).
- Rule 3, type and timing: the same, by type and by closing time against plan (more than 14 days early, early, on time or late), pulled towards Rule 2.
- Model 1: logistic regression. Model 2: gradient-boosted trees.
- The best rule and the best model on the rolling windows go to the exam. Nothing else does.

## Measure
Each calendar month the team can call 10 % of the closed requests (rounded up). Main figure: unhappy people found among those calls over the 12 exam months.
Also reported: 5 % and 20 %, AUC, and AUC inside the same request type (can it tell two similar requests apart?).

## Decision
- **The model earns its place** if it finds at least 10 % more unhappy people than the best rule, and the 95 % interval of the difference (2,000 paired resamples within months) stays above zero.
- Otherwise the tool ships the rule, and says so.

## Side test: AI personas
400 exam requests drawn at random (seed 311). AI agents play the resident from the same facts, with no past answers, and give the chance of being unhappy. AUC compared with the chosen rule and model on the same 400 requests. This does not change the decision above.

## Known limits
Only residents who used the web site or the app and chose to answer. It says nothing proven about people who stayed silent. The quarterly share of unhappy answers was seen for all years before this protocol was written; no link between a feature and an answer was looked at in the exam year.

## Changes after the first rehearsal (2026-12-22, exam still sealed)
1. The side test on AI personas moves from the exam year to the last rolling window (closed 2021-03-01 to 2021-08-31), so the exam file stays unopened while the model is still being improved. Same size, same seed.
2. New features may be tried on the rolling windows. Each one tried is written down, kept or not.
3. AI residents (Claude Sonnet 5.6, four agents, 100 requests each): one agent renumbered its sheet from 1 to 100. Its answers were thrown away before any score was computed, and the sheet was given to a new agent. Transcripts checked: each agent opened its own sheet and nothing else.
4. After an independent replication and a hostile audit (exam still sealed): 39 further runs, listed in `explore/TRIED.md`, did not bring the model near the bar. Best guess: 3 to 4 % more than the rule, so the rule should ship.
5. Wording: "10 % of the closed requests" means 10 % of the closed requests **that got a survey answer**.
6. Rule 2 goes to the exam, counted as the average over random orders of equal scores. The trees go in unchanged, with early stopping stated and ten seeds averaged. Both are also reported without the features built on the closing date, because that date may be a later re-closing.
7. New main subject: "closed is not fixed" (`src/gap.py`), resident answer `csr_svy_rslvd`, learning years only. Before the exam is opened, a forecast range for each type will be written here and frozen, with one claim: on average, inside the same type, requests closed on time are not called fixed more often than late ones. (First wording, dropped the same evening: "makes no difference inside a type". Types differ, and inside type and year late requests do slightly better, 2.6 points, 95 % range 1.1 to 4.2.)
8. **AI residents answer the real survey, one by one** (written before any answer was collected). 240 requests of the learning years, closed from March to August 2021, drawn at random (seed 312) among the 29 most common types, none of them used in the first AI test. Claude Sonnet 5.6 plays each resident and answers two questions of the city's survey: resolved or not, and satisfied on four levels. The exact instructions are in `residents/PROMPT.md`.
   - Two conditions, four agents of 60 residents each: **blind** (facts of the request only) and **briefed** (the same facts, plus what residents with the same kind of request answered before 2021-01-30).
   - Simple rule to beat: give every resident the most common past answer for that kind of request.
   - Main measure: how many of the 240 get the right "resolved" answer. Second: the exact satisfaction level. The AI residents are useful person by person only if the briefed ones beat the simple rule and the 95 % interval of the difference stays above zero.
   - Crowd measure: distance between the four-level picture given by the AI residents and the real one (half the sum of the absolute gaps), against the past answers of the same kinds of request.
   - One run. Every result is reported, good or bad. The page shows coarse facts for each request: no request number, no district, no date.
9. **Result of point 8** (one run, transcripts checked: each agent opened its instructions and its own sheet, nothing else). Right on "resolved", out of 240: blind 154, briefed 177, simple rule 193. Briefed minus simple rule: 95 % interval from -11.7 to -2.1 points, so the AI residents are **not** useful person by person. Right on the exact satisfaction level: 66, 109, 148. Distance to the real four-level picture: blind 30.4 points, briefed 10.4, past answers of the same kinds of request 4.8. Share "resolved": blind 71.7 %, briefed 69.6 %, past answers 69.1 %, real 72.5 %.
   Added after the result was known, at the request of a reviewer: saying "resolved" for everybody is right 174 times out of 240, so the blind AI is worse than that and the briefed one shows no clear gain on it. The simple rule is 24.6 points away from the real four-level picture. The instructions ask the AI to answer as one person and not as an average, which makes it harder to beat a rule that always gives the most common answer.

## Frozen before the exam (2026-12-22, evening)
10. **The exam script is `src/exam.py`.** It was rehearsed from end to end on requests closed from 2020-09-01 to 2021-08-31. It opens the sealed year once and refuses to run twice or with uncommitted changes. It reports all four parts below, good or bad.
    - **A. Who to call first.** As in "Decision" above: rule 2 against the trees, 10 % of each month. Rule: average over 200 random orders of equal scores. Trees: ten seeds averaged, scikit-learn's automatic early stopping on. Also reported: the trees without the three facts built on the closing date. In the rehearsal the trees found 3.6 % more, so the rule is expected to ship.
    - **B. Forecast of "not fixed" for 29 types**, in `page/forecast.json`: one forecast and one 90 % range each. Method: the average of all past years, the simplest of the three tried and the one with the smallest error (6.1 points on 71 past forecasts, against 19.6 for the city average). A type is scored if it gets at least 30 answers. **It passes** if the mean error is at most half that of the city average **and** at least 80 % of the ranges hold. In the rehearsal the error passed (7.0 against 20.4) and the ranges did not (19 of 25), so this can fail.
    - **C. Claim:** on average, inside the same type, requests closed on time are not called fixed more often than late ones. It fails if the 95 % interval of "on time minus late" lies entirely above zero.
    - **D. The headline figures** of the page for the sealed year: closed on time, not fixed, both. No target.

## Exam result (opened once, right after commit `f7dc414`)
Requests closed from 2021-10-01 to 2022-09-30. Full output in `page/exam.json`.
- **A.** 5,404 requests, 1,875 unhappy, 547 calls. Unhappy people found: rule 346.9 (average over random orders), trees 384, chance 189.8. The trees find 10.7 % more, 95 % interval 4.5 % to 16.5 %. **By the rule written in advance, the model earns its place, by a small margin.** The interval includes gains below 10 %, and the gain on earlier years was 3 to 4 %, so one good year is not proof of a steady gain. Without the closing date facts: 379.
- **B. Passed.** Mean error 6.1 points against 16.8 for the city average; 25 of 27 ranges held. Missed: graffiti (23 % forecast, 41 % real) and slippery street (22 %, 46 %). Two types had fewer than 30 answers and are not scored.
- **C. Holds.** On time minus late, inside the same type: -4.2 points, 95 % interval -7.3 to -1.1. Requests closed on time were called fixed a little less often.
- **D.** 5,403 answers: 61.9 % closed on time, 32.2 % not fixed, 23.7 % both.

## Checks made after the exam (they decide nothing)
- **An independent recomputation**, from the raw file and with other code, found the same figures: gain 10.3 % (4.1 to 15.6), same 27 types, same misses, no leak.
- **The gain of the trees is not steady** (`src/after.py`, `page/after.json`). In the sealed year, 33 of the 37 extra people were found from June to September; the other eight months brought 4. The same comparison on earlier October-September years gives -4.5 %, +7.9 %, +2.9 % and +2.9 % (the last one has eleven months). Without the facts built on the closing date the gain is 9.3 %, below the bar. Another set of ten seeds can fall just under 10 %.
- At 5 % of calls the gain is 13.6 %, at 20 % it is 3.7 %.
- Calls are 10 % of the requests that got a survey answer. The city cannot know at closing time who will answer, so this measures the ranking, not a real call campaign.
- The forecast ranges are wide: about 14 points on each side on average.
- **Result of the first AI test** (400 requests, points 1 and 3; left out until now, no target had been set): AUC 0.671 for the AI residents, 0.789 for the rule and for the trees. Among the first 40 people on each list, 19 were unhappy for the AI, 34 for the rule, 32 for the trees, about 14 by chance.
- Added later: "Private, local" at the top describes the project on the day this was written. The AI residents ran on Claude, an online model; their sheets held no request number, district or address.

## Evidence saved after the exam (it decides nothing)
- `residents/` now also holds the eight sheets of point 8 (`sheets/`), one record per agent (`run.json`) and the instructions of the first AI test (`FIRST-TEST.md`). The sheets come from `src/residents.py sheets`; each one is identical to what its agent read. The sheets of the first test stay out, because they hold exact dates.
- "Nothing else" in point 9 is about files and tools. Each session also loaded the author's general working instructions, an index of the author's private notes, a one-line message from the author, and lists of tools and skills. A word search found no survey result in them.
- The first agent of point 8 got its task 8 seconds after commit `1456b8d`, which holds point 8 and the instructions.
- `src/check.sh` rebuilds the results saved in `page/` and the eight sheets, and compares them. It does not compare the figures that the scripts only print (the AUC of the first AI test, the rehearsal), nor the two separate recomputations: `replica/`, and the one that found 10.3 %, whose code is not here.
- The tests need no data. They compare the main figures of the README, and the data inside the page, with the saved results. Apart from the name of the AI model, they do not check the sentences of the page, or the figures of this file. On the page, only `src/check.sh` checks the share closed on time, the number of answers, the typical times and the curve over the years against the city's file.
- The time each agent took, and what it opened, come from its private log. Nothing in this repository can confirm them.

## One fair test: play the resident, or give the odds? (rule written before any answer was collected)
Done after the exam, decides nothing. The question: does an AI agent rank unhappy residents better when it **gives the odds** that a resident is unhappy (version B) than when it **plays the resident** (version A, as in point 8)? The idea came from comparing the two earlier AI tests, so neither of them can settle it. This test uses new residents and new runs of both versions.

- **Residents.** 480 requests closed from March to August 2021, drawn at random (seed 313) among the 1,993 of the 29 most common types that were in neither of the two earlier AI tests. `python src/odds.py sheets <folder>` draws them and writes eight sheets of 60. The facts are those of the blind sheets in point 8, with no past answers. The eight sheets, one after the other, have the SHA-256 `ad54420d31689c5d2dad40820f2acba6a26e380ec0e2144d24d734ff0b47fa1f`. The city's file gives no channel for one of the 480; its line says "city website", as the code has done since point 8.
- **Two versions, same residents, same sheets.** A gets `residents/PROMPT.md`, unchanged. B gets `residents/PROMPT-ODDS.md`: the chance from 0 to 100 that the resident is unhappy, then resolved, `Yes` or `No`. A also gives a reason in the resident's words, and B does not. So this compares two full sets of instructions, not one sentence.
- **Agents.** Claude Sonnet 5.6, as in point 8. 16 new agents, one sheet each, one run of each version. A sheet with a missing or renumbered line is thrown away before any score, and a new agent gets it, once. If that fails too, the test ends without a score.
- **Check before any score.** A script reads the log of each agent: the model, the files it opened, and all it received before its first answer. It should have only its sheet and its instructions, and no survey result, no earlier score and no hint of the expected answer. If one agent fails this check, its sheet number is left out of both versions, and the result says so. If the 16 agents did not all run on the same model, there is no result.
- **Unhappy** = the real answer is "Unsatisfied" or "Very Unsatisfied".
- **Main measure.** Take every pair made of one unhappy resident and one who is not: how often does the unhappy one get the higher score (AUC, all 480 together, equal scores count for half)? The score of A is its answer on the four levels, from "Very Satisfied" (lowest) to "Very Unsatisfied" (highest). The score of B is its chance.
- **Rule.** B wins only if it is at least 0.05 ahead of A **and** the 95 % interval of the difference stays above zero. The interval comes from 2,000 paired resamples of the residents, made as in `src/residents.py` (seeds 0 to 1999, percentiles 2.5 and 97.5). A wins if the same holds the other way round. Anything else is written: "We found no clear difference between playing the resident and giving the odds." The comparison uses the figures before rounding.
- **Also reported, no target.** The AUC of A, of B and of the simple list, with their 95 % intervals. Here the simple list is the share of unhappy answers for the same type of request, closed before 2021-01-30 (`past` in `src/residents.py`). Then "resolved", yes or no: right answers out of 480 for A, for B, for the most common past answer of the type and for "Yes" every time, and the 95 % interval of B minus A.
- **One test only.** No second wording, no other model, no extra run, whatever the result. It is added below, win or lose, with its interval, "one city, one model, one run" and "done after the exam, decides nothing".
- **One more condition for a win, added before any answer was collected.** The interval above treats the types of request as fixed. But a score depends a lot on the type, and bulky items alone are 151 of the 480 residents. So a version could win only because it sees a few big types differently. We ran the rule on simulated answers, with two versions of equal skill, 1,500 times per case (`explore/luck.py`). When the two versions see the types as alike as the two earlier AI tests did (correlation 0.82), B won 12 to 13 % of the time by luck. At 0.94, it won 7 % of the time. So a win now **also needs a second 95 % interval on the same side of zero, made by resampling the types**: the types present among the 480, in alphabetical order, are drawn again 2,000 times (as many types as there are, seeds 0 to 1999, percentiles 2.5 and 97.5), and each drawn type brings all its residents. With it, B won by luck at most 5 % of the time in the same cases. The cost: a real lead of about 0.10 is found about 62 % of the time, instead of 84 %. So "no clear difference" will not prove that the two versions are equal. Both intervals are reported.

### Result of the fair test (one city, one model, one run; done after the exam, decides nothing)
- **We found no clear difference between playing the resident and giving the odds.** B is 0.036 ahead of A (AUC 0.553 against 0.517), less than the 0.05 asked, and both 95 % intervals of the difference include zero: -0.001 to 0.075 over the residents, -0.014 to 0.086 over the 29 types. A real lead can still exist: in the simulations above, a lead of 0.10 was missed about 38 % of the time.
- **Neither version is clearly better than chance, and the simple list is far ahead.** Chance is 0.5. 95 % intervals: B 0.498 to 0.607, A 0.464 to 0.569. The simple list: 0.734 (0.687 to 0.781). 174 of the 480 residents are unhappy.
- **Resolved, yes or no.** Right answers out of 480: A 290, B 307, the most common past answer of the type 358, "Yes" every time 318. B minus A: 95 % interval -0.2 to 7.5 points. Both versions are below "Yes" every time.
- **The check before the score: passed.** A script read the 16 logs. All ran on Claude Sonnet 5.6. Each agent opened its instructions and its sheet, nothing else, and gave its 60 answers in one reply. Apart from these two files, the task line and the form of the answer, the 16 received the same text: general working instructions, an index of private notes, lists of tools. We searched it for the words and figures of the survey and read each passage found: no survey result, no earlier score, no hint of the expected answer. The folder names in the task line held the words "fair_test" and the letter A or B. No sheet was left out and no answer was thrown away. The first agent started 80 seconds after commit `64a0442`, which holds the last condition of the rule.
- **Evidence.** `residents/odds-answers.json` (the 960 answers), `residents/odds-run.json` (one record per agent), `residents/odds-score.json` (this result, with the 480 lines and the real answers). `python src/odds.py score` rebuilds the result from the city's file, and `src/check.sh` now runs it too. The figures were computed a second time from the raw file and the logs, with other code (not in this repository): they are the same.
- **Added after the result was known.** B is far off on some common types. For junk vehicles and police requests (44 residents), the average odds of B were 63.5 %, and 27 % were unhappy. For tall grass and litter on private property (46 residents), the average odds were 34 %, and 76 % were unhappy. The first AI test scored higher (0.671), but on other residents, and its sheets gave more facts: the team, the department and exact dates. The two figures cannot be compared directly.

### Added after a review of this result (no figure above changes)
- **The earlier run to compare with A** is the blind one of point 8: same instructions, same kind of facts. Its AUC is 0.488 (0.416 to 0.564), also not clearly better than chance. The first AI test, with more facts, was 0.18 ahead of it. Here, B is 0.04 ahead of A.
- **Resolved, against "Yes" every time** (95 % intervals). A is clearly worse: -10.8 to -0.6 points. B is lower too, but not clearly: -6.0 to 1.3 points.
- **Agent A-3** used an extra reading option on its own sheet, and our script first flagged it. We accepted it before any score, because it had opened its two files and nothing else. Without sheet 3, B is 0.041 ahead (-0.003 to 0.084 over the residents, -0.010 to 0.097 over the types): still no clear difference. B alone would then be just above chance: 0.569 (0.510 to 0.626).
- **What this test can miss.** The "about 38 %" above holds when the two versions see the types very much alike (correlation 0.94). At 0.82, the last case of `explore/luck.py`, a lead of about 0.10 is missed about 55 % of the time.
- **What the tests check.** "Evidence saved after the exam" says that the tests do not check the figures of this file. For the fair test, this is no longer true: `test/test_odds.py` compares the main figures with the saved answers, and fails if the rule is edited. It does not check the simulated percentages, the 0.671 of the first AI test, what the logs say, or the counts in the next point. Only `src/check.sh` compares the 480 real answers with the city's file.
- **Finding a request again.** 165 of the 480 lines match only one of the 2,590 requests of those six months (same 29 types, both questions answered). So do 89 of the 240 cards on the page. The city's public file already holds the same answers, with the request number and the neighborhood.

## How many real answers does the simple list need? (rule written before the curve was computed)
Done after the exam, decides nothing. The simple list of the fair test had learned from years of answers. A team that starts a survey has none. So: from how many real answers is the simple list ahead of the two AI versions of the fair test? We had already seen a rough curve of this kind on the 400 residents of the first AI test, so we expect the list to pass the AI early.

- **Same people, same measure.** The 480 residents of the fair test and their AUC: out of all pairs made of one unhappy resident and one who is not, how often does the unhappy one get the higher score? The two AI versions are the saved ones: 0.517 and 0.553.
- **What the list learns from.** 10, 20, 50, 100, 200, 500, 1,000, 2,000 or 3,000 answers in a row, in the order the requests were closed (then by request number), as a new survey collects them. All were closed before 2021-01-30, and all are about the 29 types. For each size, 200 starting points, spread evenly from the oldest answer to the last possible one. For the large sizes, these groups of answers overlap.
- **Score of a type.** The share of unhappy answers, pulled towards the average of the same answers as if 20 more average answers had been given (`share` in `src/score.py`, as in the call list). A type with no answer yet gets the average.
- **Shown.** The average AUC over the 200 starting points, and a band that holds the middle 8 out of 10 of them.
- **The sentence.** "The simple list is ahead of both AI versions from N answers." N is the smallest size where, for this size and every larger one, two things hold: the lower edge of the band is above both AI versions, and the 95 % interval of the lead of the average list over the better AI version stays above zero (2,000 resamples of the residents, seeds 0 to 1999, percentiles 2.5 and 97.5). If no size does, the page says that the list is not clearly ahead.
- **Not tested:** other cities, and other ways to learn from few answers. Most starting points are years before the six months of the test, so the list also pays for what changed since.

### Result of the learning curve (one city; done after the exam, decides nothing)
- **The simple list is ahead of both AI versions from 50 answers.** There, its average AUC is 0.646, and the band goes from 0.599 to 0.689. The AI scores 0.517 when it plays the resident and 0.553 when it gives the odds. The lead over the better one: 0.032 to 0.152 (95 % interval over the residents).
- **With fewer answers, it is not clear.** With 10 answers, the average is 0.571, but the band goes from 0.402 to 0.657: a bad start is worse than chance. With 20 answers, the lower edge of the band is still below both AI versions (0.496).
- **Then it rises slowly.** 100 answers: 0.666. 1,000: 0.711. 3,000: 0.724 (0.718 to 0.733). With all 18,838 past answers, the list of the fair test scored 0.734.
- **The band shows the luck of the starting point only.** The luck of the 480 residents comes on top: each AI score could be about 5 points out of 100 higher or lower.
- **Evidence.** `residents/odds-curve.json`, rebuilt by `python src/odds.py curve` and by `src/check.sh`. A second computation from the raw file, with other code (not in this repository), gives the same averages and bands for five of the nine sizes.

### Added after a review of the learning curve, 2026-12-23 (the rule and every figure above stay as they are)
- **The rule above is easier than the rule of the fair test, and it did not say so.** The fair test also asks for an interval made by drawing the types of request again, because a few big types weigh a lot. We left it out. Made the same way, the lead over the better AI version is -0.099 to 0.151 with 50 answers, -0.019 to 0.195 with 500, and 0.002 to 0.208 with 1,000. It stays above zero for 2,000 and 3,000. **With the condition of the fair test, N is 1,000, not 50.**
- **With 50 answers, the lead comes from one type.** Without the 151 residents who asked for a bulky item pickup, the list scores 0.572 and the AI that gives the odds 0.573: level. The 95 % interval of the lead, over the residents, is -0.058 to 0.057 with 50 answers, -0.010 to 0.108 with 200, and 0.018 to 0.138 with 500. The rough curve seen before the rule had already shown that the list needs more answers without bulky items. The rule should have said it.
- **What the page and the README say now.** 1,000 answers in the title and on the chart, and the reason why 50 is not enough.
- **A tie counts for half here too**, and there are many ties. Out of 100 pairs, the AI that plays the resident ranks the unhappy one first in 38.6 and gives a tie in 26.0. The AI that gives the odds: 54.1 and 2.4.
- **Both AI versions of this test saw no past answers.** An AI with the same answers as the list was not tested. The AI with past answers of point 8 scores 0.650 (0.574 to 0.726) on this measure, with other residents and years of answers to learn from.
- **Older starting points did not score lower.** With 50 answers and a start every 5 answers, the starts in 2016 average 0.661 and those in 2020 0.627 (computed once, not saved).

## The page, changed after the fair test (what its new figures are)
The visitor now guesses before seeing the answers. No result changed. Four figures were not written in this file before. They describe answers already used above, and they decide nothing.
- **Two types to guess, chosen for contrast.** Litter on private property: 94 of 100 on time, 29 fixed. Missing street sign: 29 on time, 84 fixed. They are far from the usual type, on purpose, and the page says so.
- **33 points.** For each of the 29 types with at least 150 answers, take the distance between the share closed on time and the share fixed. The average distance is 33.4 points (32.4 to 34.6, 95 % interval over the answers). Each type counts the same. If each answer counted the same, it would be 29.5.
- **24 of 68.** Among the 240 residents, the AI that saw only the request said "not fixed" for 68, and 24 of them really said so. 66 of the 240 did, so 68 people drawn at random hold 19 on average, give or take 6 (95 %). So this is not clearly better than chance.
- **45 % against 75 %.** The share of "very satisfied" and "very unsatisfied" answers together, AI against real residents: 30 points too low.
- **What the tests check now.** The 33 points and the figures under the 240 squares are computed in `src/page.py`, and the tests recompute them from the saved answers. Of the page's sentences, the tests check two: the name of the AI model, and "wrong for one person in three". They do not see the squares flip on the screen.

## The call list from a visitor's own file (rule written before this check was computed)
Done after the exam, decides nothing about it. The page now takes every closed request of a file, answered or not. It gives the lines with the answer "not fixed", then the lines with no clear answer, worst types first. The score of a type is the one of the simple list (20 average answers added). Three things on the page need a check: the warning "the types do not clearly differ", the figure "about N times as many as calling at random", and the column "Likely between". A rough trial of the same three ideas had been seen before this rule, on one year of answers. It gave 1 to 2.5 % of false all-clears.

- **Answers used.** Cincinnati, closed from October 2015 to August 2021, cut into six years that end in August. In each year, 200, 500 or 1,000 answers are drawn and shown to the page's own functions (`page/own.js`). All the other answers of that year are hidden, and play the customers with no answer. 100 draws per year and size.
- **The warning.** "The types differ" when a chi-square test passes at 5 %, and with at least 30 answers. Pass mark: when the answers are shuffled between the lines, so that the types tell nothing, the page still says "the types differ" in at most 5 % of the draws, at each size.
- **The figure.** Order the types with a random half of the answers, call the other half, compare with calling at random; average of 100 halves. The page shows it from 200 answers. Pass marks, for a list of one hidden request in ten, at each size: the average figure is within 0.1 of the real average, and 8 draws out of 10 are within 0.3 of their real figure. If a size fails, the page hides the figure at that size.
- **The list itself.** Pass mark: when the page offers a list, it finds more unhappy residents than calling at random in at least 95 % of the draws.
- **"Likely between".** A 90 % Wilson interval. Pass mark: over types with at least 10 answers shown and 100 hidden, it holds the hidden share in 85 to 95 % of the cases.
- **Reported without a pass mark:** the same figure when unhappy residents answer twice as often, or half as often, as the others.
- **What this check cannot say.** The hidden residents did answer the survey. Customers who never answer may be different, in any file, and the page says so.

### Result of this check (one city; done after the exam, decides nothing)
25,104 answers, 600 draws at each size, computed right after the rule. "Real" is what the hidden residents of the same year said.

| Answers shown | Page says "the types differ" | Same, once the answers are shuffled | Figure shown, average | Real, average | Within 0.3 of its real figure | "Likely between" holds |
|---|---|---|---|---|---|---|
| 200 | 98.2 % | 1.7 % | 1.92 | 2.01 | 54.5 % | 87.8 % |
| 500 | 100 % | 1.3 % | 2.05 | 2.14 | 76.3 % | 87.9 % |
| 1,000 | 100 % | 2.2 % | 2.14 | 2.18 | 88.7 % | 84.0 % |

- **The warning: passed**, at each size.
- **The figure: failed with 200 and with 500 answers, passed with 1,000.** The average is within 0.1 at each size, always a little too low, but one file can be far off. So the page gives the figure from 1,000 answers. From 200 to 999, it only says that the list found more than calling at random, when that is what its test on the file shows. Below 200, it says nothing about it.
- **The list itself: passed.** It found more unhappy residents than calling at random in every draw where the page offered it.
- **"Likely between": passed with 200 and 500 answers, just failed with 1,000** (84.0 %, for a mark of 85 %). The check was badly built: the hidden share is itself drawn from as few as 100 answers, so it moves too. See below.
- **When unhappy residents answer more or less often than the others, the figure is wrong.** Twice as often, with 1,000 answers: shown 1.78, real 2.37. Half as often: shown 2.52, real 2.03. On average, the list still beats calling at random. This is why the page says that the customers who did not answer may differ.

### Changed after this result, 2026-12-23
- **A stricter warning.** On fictional files with many rare types, the first version said "the types differ" by mistake in up to 13 % of the cases (60 types, 300 answers, 5 % not fixed). Now the rare types count as one group (fewer than 5 expected answers of either kind), and the test is at 1 % and no longer at 5 %. Grouping them and staying at 5 % failed the mark above: 5.2 %, 7.0 % and 4.7 %. The same fictional files: at most 1.2 %. The check above, run again: 0.8 %, 1.5 % and 1.2 % once shuffled. The price: with 200 real answers, the page offers the list in 87.5 % of the draws, not 98.2 %. Every other figure moves by less than 0.05, or by less than half a point.
- **"Likely between", checked against a known share.** We drew the answers again, with replacement, from each whole year: the real share of each type is then known. The range holds it in 90.5 %, 89.8 % and 90.4 % of the cases. So the page says "9 times in 10".
- **Another seed** (7, not 311) gives the same passes and failures. There, the list beat calling at random in 99.6 % of the draws with 200 answers, and in all of them with more.
- **Evidence.** `node explore/own_file.mjs` runs the check with the stricter warning, in about 45 seconds. The first version of the warning, and the checks on the fictional files with rare types and on the known share, are not in this repository. The tests do not check the figures of this section.

### Corrected after a review of this check, 2026-12-23 (the rule and every figure above stay as they are)
- **The figure knew a little too much.** Types with the same score were called in the order of the page, and that order comes from all the answers, the hidden half included. With many rare types, this pushed the figure up. They are now called in a random order. When the answers are shuffled, the figure should be 1.00: it was 1.01 to 1.04, and it is now 0.99 to 1.01. The check above, run again (in brackets, seed 7):

| Answers shown | Figure shown, average | Real, average | Within 0.3 of its real figure |
|---|---|---|---|
| 200 | 1.87 (1.86) | 2.01 (1.99) | 51.6 % (52.5 %) |
| 500 | 2.03 (2.04) | 2.14 (2.14) | 75.2 % (75.2 %) |
| 1,000 | 2.13 (2.14) | 2.18 (2.18) | 88.2 % (90.0 %) |

- **So the mark on the average is missed with 200 and with 500 answers.** "The average is within 0.1 at each size", above, was true only because of this error. With 1,000 answers, both marks are still met. The decision does not change: the page gives the figure from 1,000 answers.
- **The check covers a list of one request in ten, and nothing else.** The page opened on 100 calls, which is 2 to 4 % of the hidden residents here. For 100 calls, with 1,000 answers, the figure is within 0.3 in only 74.0 % of the draws (73.5 % with seed 7): below the mark of 8 in 10. So the page now always gives the figure for one request in ten, and says so, whatever the number of calls.
- **"Likely between" holds less often for the first type of the list:** in 85 to 89 % of the draws, against 90 to 91 % over all the types with at least 10 answers. This type is first partly by luck.
- **"Look at the process, not only at the calls" needed its own test.** The first version said it as soon as all the calls were of one type. On fictional files with six equal types (40 % not fixed), one good type (5 %) and 1,200 answers, that was 995 draws in 1,000, and the type was named by luck. Now every other type with at least 30 answers must differ from the first one, with the same test at 1 %. Otherwise the page names the types that may be as bad. On the same files: never in 1,000 draws. With one type at 60 % and six at 30 %: 993 draws in 1,000.
- **Evidence.** `node explore/own_file.mjs` runs the check with these corrections, in about a minute. The figures on shuffled answers, on the first type of the list and on the fictional files come from scripts that are not in this repository.

## Added at the last reading, 2026-12-23 (no rule and no figure above changes)
- **1,000 answers only just pass.** With the condition of the fair test, the lead of the simple list has a lower bound of 0.002 for 1,000 answers. That is close enough to zero to depend on the draw: made again with 200 other seeds, the bound is above zero in 70 % of them. With 400,000 draws instead of 2,000, it is 0.0017. For 2,000 and 3,000 answers it is above zero for all 200 seeds, and for 500 it never is (`explore/threshold.py`). The page and the README now say that 1,000 only just pass, and that 2,000 pass clearly.
- **33 points, in either direction.** In 9 of the 29 types, the share fixed is higher than the share closed on time. The page and the README now say so. The 29 types hold 21,927 of the 25,104 answers; the others have fewer than 150 answers each.
- **The code was reformatted after the exam.** A formatter changed the layout of `src/` and `test/`, then a few long lines were split by hand. The results are the same: `python src/exam.py check` still answers "same as page/exam.json".
- **Two expressions were also rewritten**, without changing what they do: a printed value in `src/exam.py`, and `decide()` in `src/odds.py`, which applies the rule of the fair test.

## A forecast before the calls of a visitor's file (rule written before this check was computed)
Done after the exam, decides nothing about it. The page now gives one list: the customers who said "not fixed", then those with no clear answer, worst types first. Before the calls, it can also say how many of the customers with no clear answer should say "not fixed", if they are like those who answered. The team's own calls can then show that they are different, which no survey file can show.

A trial of this range on three fictional sets of types was seen before this rule. The range held the real count in 84 to 100 % of the draws, and the lowest figures came with 200 answers. Nothing was computed on real answers.

- **The range.** For each type in the calls: m calls, n answers, p its share of "not fixed", s its score in the simple list (20 average answers added). Expected count: the sum of m·s. Variance: the sum of m·s(1−s) + m²·(s(1−s)/(n+20) + (p−s)²). The first part is the luck of the calls. The second part is what the answers do not tell about the type. A type with no answer has the average as its score, n = 0, and no last term. The range is the expected count, plus or minus 1.645 standard deviations, rounded outwards, and kept between 0 and the number of calls.
- **Answers used.** Cincinnati, closed from October 2015 to August 2021, with the six years and the draw of `explore/own_file.mjs`. 500 or 1,000 answers are shown to the page's own functions. All the other answers of that year are hidden, and play the customers with no answer. 100 draws per year and size, seed 311.
- **Calls.** The first 50, 100 and 300 hidden residents, in the order of the page: worst types first, and a random order inside a type. Only the draws where the page says that the types differ count: without this, it gives no such list.
- **Pass mark.** The real count of "not fixed" is inside the range in at least 85 % of the draws, in each of the six cases (two sizes, three numbers of calls).
- **What the page does with it.** If both sizes pass, the page shows the range from 500 answers. If only 1,000 passes, from 1,000. If 1,000 fails, the page does not show it, whatever 500 gives. The formula is not tuned on these answers. The page shows it from 50 calls to customers with no clear answer, because fewer calls were not tested.
- **Reported without a pass mark:** the average width of the range, and how often the real count falls outside when unhappy residents answer twice as often, or half as often, as the others. That says whether the comparison can detect a difference.
- **What this check cannot say.** The hidden residents did answer the survey. And a team rarely reaches everybody it calls: the count supposes that it does.

### Result of this check: failed, so the page does not show the range (one city; done after the exam, decides nothing)
25,104 answers, 600 draws for each size, computed right after the rule. "Expected" is the expected count of the rule. "Real" is what the called residents said. The last two columns say how often the real count falls outside the range when unhappy residents answer twice as often, or half as often, as the others.

| Answers shown | Calls | Real count inside | Average width | Expected, average | Real, average | Outside, twice as often | Outside, half as often |
|---|---|---|---|---|---|---|---|
| 500 | 50 | 98.3 % | 39.5 | 27.0 | 34.8 | 0.0 % | 16.2 % |
| 500 | 100 | 98.8 % | 74.9 | 54.0 | 69.7 | 0.2 % | 23.7 % |
| 500 | 300 | 88.3 % | 154.7 | 153.0 | 203.4 | 0.2 % | 75.1 % |
| 1,000 | 50 | 97.3 % | 29.4 | 30.0 | 35.0 | 2.0 % | 28.5 % |
| 1,000 | 100 | 97.5 % | 53.1 | 59.8 | 70.1 | 1.7 % | 40.2 % |
| 1,000 | 300 | **82.7 %** | 100.8 | 167.3 | 204.2 | 3.7 % | 95.8 % |

- **Failed.** Five cases of six pass. With 1,000 answers and 300 calls, the range holds in 82.7 % of the draws, for a mark of 85 %. The rule above says that the page then shows no range. We did not change the formula to make it pass.
- **Why.** Every miss is above the range. The score pulls the worst types towards the average, which is safe for an order, but too low for a count. With many calls, several types are too low together.
- **It would also have said little.** With 100 calls, the range is 53 to 75 calls wide. When unhappy residents answer twice as often as the others, the count falls outside in 4 % of the draws at most: the calls would almost never have shown it.
- **Corrected after a review: the line above gives only half of the result.** The comparison would have worked in one direction only. When unhappy residents answer twice as often, the count falls outside in about 5 % of the draws at most (3.7 % here, 5.2 % with seed 7). When they answer half as often, with 300 calls, it falls outside in 75.1 % of the draws with 500 answers and in 95.8 % with 1,000, partly because the formula's count is too low to begin with.
- **What the page says instead**, as before: "Customers who did not answer may differ from those who did."
- **Evidence.** `node explore/own_file.mjs forecast` gives this table again, in about half a minute; the formula is in `explore/forecast_calls.mjs`. When unhappy residents answer half as often, with 500 answers, the page offers a list in 587 of the 600 draws, and only these count. Another seed (7) fails in the same case (82.3 %) and passes in the five others. So does a second computation with other code, run three times (80.7 to 82.5 %); its script is not in this repository.

### Changed on the page at the same time, 2026-12-23 (no rule and no figure above changes)
- **One list, and one number of calls.** Before, the number of calls only drove the second list, and the customers who said "not fixed" came in the order of the file. Now the calls go first to those who said "not fixed": the worst score first when the answer is a score, then the worst type. Then come those with no clear answer, worst types first.
- **Equal lines are in a random order**, always the same for the same file, and no longer in the order of the file. This changes a little which hidden residents the check of the call list calls. Run again, the figure is within 0.3 of the real one in 51.0 %, 75.3 % and 88.7 % of the draws with 200, 500 and 1,000 answers, and in 73.7 % for 100 calls. Every pass and every failure stays the same.
- **A type with few answers is named** when its range reaches the share of the first type: "too few answers to compare". Before, "look at the process" left it out without a word.

### Changed on the page after that, 2026-12-23 (no new result; no figure above changes)
- **NPS has its own groups.** When the title says NPS, net promoter or recommend, and the scores are whole numbers from 0 to 10 with at least one above 5: 9 and 10 count as "fixed", 7 and 8 as no clear answer, 0 to 6 as "not fixed". Before, a 6 counted as "fixed". The page writes the three groups, and the visitor can change each value.
- **More words count as "fixed"**: "very", "extremely", "completely", "fully" or "totally" before "fixed", "resolved", "solved" or "satisfied", and answers such as "Yes, completely". Before, only "Very satisfied" did. The others counted as "not fixed", or the page asked.
- **The page asks when another answer sounds happy**, such as "Somewhat satisfied", "Yes, partly" or "Very good" next to "OK". It looks for a few usual words: satisfied, happy, good, great, excellent, yes. Before, it counted such an answer as "not fixed" when it knew another word of the scale.
- **Words are in order too.** "Very dissatisfied" and "Not at all" now come before "Dissatisfied" and "No", and these before "Partly" and "Not completely fixed". A happy answer, or an "OK", that the visitor counts as "not fixed" comes last. But when "No" is the good answer, as in "Still not fixed?", "Yes" comes before "Partly". Before, only scores had an order. The order comes from a short list of usual words, in English and in French. It was tried on fictional files only.
- **"Counted as not fixed".** For a score or a scale of words, the page and the downloaded list no longer say that the customer *said* "not fixed".
- **A type with few answers is named in its row of the table**, "may be as bad", and no longer under the calls. The rule is nearly the same: its range reaches the share of the worst type, when that one has at least 30 answers. It no longer depends on the number of calls.
- **The test of the order is shown only when it speaks of calls on the page**, that is, when at least one call goes to a customer with no clear answer. Its figure and its conditions (200 and 1,000 answers) are the same.
- **On a laptop, 100 squares show the visitor's own answers**, next to one number. A phone shows only the number. They count the lines with a clear answer, and with an "on time" value if the file has that column. Below 30 such lines, the page shows neither.
- **Evidence.** For a file with yes and no, the lines of the list and their order are the same as before. `node explore/own_file.mjs` gives the same figures as before these changes.

### Changed on the page once more, 2026-12-23 (no new result; no figure above changes)
- **An answer is counted only if the page knows it, or if the visitor chose it.** The page knows a plain yes, a plain no, a neutral answer, a score that it can read, and the clear words of satisfaction: "Satisfied", "Very satisfied", "Dissatisfied", "Very dissatisfied", "Not satisfied". The same words are known in French. Any other answer starts on "Choose": "Mostly", "Kind of", "Partly", "Somewhat satisfied", "OK", "Not yet". So does every value when the scores cannot be read (a 99, or "5 - Very satisfied"), or when the title says the opposite ("SLA breached", "Still unsolved?", "Unhappy", "notFixed", "effort"). Until every value is chosen, there is no list, no squares and no table. Before, "Mostly" next to "Yes" and "No" counted as "not fixed" without a question. This rule replaces the two points above on words that count as "fixed" and on answers that sound happy.
- **Order of words.** The bad answers that the page knows come first, "Very dissatisfied" before "Dissatisfied". Then come the ones that the visitor counted as "not fixed", and the happy ones last. So "Mostly" and "Kind of" never come before a "No" that counts as "not fixed", also when a happy answer starts with "no", such as "No more problems".
- **NPS.** A column whose title says NPS, net promoter or recommend is found without help when no other column fits, and when its scores are whole numbers from 0 to 10.
- **The "on time" column.** The page takes it without help when the title says on time, in time, SLA, breach, overdue or late, as words and not inside another word such as "Resolution time". A title with deadline, target or "délai" also needs a plain yes or no below it. A column with other numbers than 0 and 1, such as a number of days, is never taken. Then the list does not wait for it, and the visitor can still choose the column. Nor is a column with one of these titles taken as the type of request: when no other column fits, the page asks.
- **The visitor guesses first.** With an "on time" column and at least 30 answers, the 100 squares show what was closed on time, and the page asks how many are fixed. The share for all types stays hidden until then. The call list never waits for the guess. Without an "on time" column, the squares are there at once. A phone now shows the squares too, and folds the table of types.
- **Few answers.** Under 5 answers, the table says "Too few answers to say" and gives no share. From 5 to 29, a type whose range reaches the share of the worst one is named again under the calls, if none of the calls to customers with no clear answer goes to it. When these calls do go to a type under 5 answers, the order stays the same, and the page writes next to its name "fewer than 5 answers, too few to be sure". When the answers do not separate the first type from others, the page says so, but the order of the calls stays the same.
- **Shorter texts, and where each fact is now.** Under "More scores": the 24 of 68, ties, the 5 points around each AI score, the first rule of 50 answers with the bulky items, and the list that can be worse than chance with 10 answers. Under the table: "Likely between". In this file: the 1.9 times is counted when calling one in ten of the hidden half, not of the visitor's calls.
- **Off the page.** The first AI test (40 picks out of 400 requests) is above, in "Checks made after the exam", in `page/calls.json` and in `residents/FIRST-TEST.md`. There, the AI said that 32 % were unhappy, against 35 % in the real answers. The four bars for 154, 174, 177 and 193 are gone too: the same four numbers are in a sentence on the page.
- **Evidence.** For the sample, two files with yes and no (one also has "Partly", chosen as "not fixed"), two with scores from 1 to 5 and two with an NPS, the downloaded lists are the same as before, byte for byte. `node explore/own_file.mjs` gives the same figures. The way answers are read was tried on fictional files only.

### Changed on the page at the finish, 2026-12-23 (no new result; no figure above changes)
- **An unclear "on time" column no longer stops the call list.** The list never uses this column. With "SLA breached" and its yes and no, the list and the table are there at once, and the question takes the place of the 100 squares. With fewer than 30 answers that have a value in this column, there are no squares, so no question. This replaces "Until every value is chosen, there is no list, no squares and no table" for this column only: an unclear answer of the customer still stops everything.
- **The guess comes before anything that gives the answer.** With an "on time" column that the page can read and at least 30 answers, the list and the table wait for the guess, or for "Skip to the list". Before, "478 said not fixed" stood just above the slider. This replaces "The call list never waits for the guess". Once the list has been shown for a file, the page never asks for a guess on that file again.
- **Only the unclear values are asked about**, right under the message. The choice of the columns and the values that the page knows stay behind "Change".
- **Scores with words**, such as "5 - Very satisfied", are read as scores when two things hold: the page knows at least one good and one bad word of satisfaction among them, and every word that it knows says the same as its number. If not, as with "1 - No, 2 - Mostly, 3 - Yes", the page asks, in the order of the numbers. Before, it always asked.
- **"On time" columns that hold a number**, such as "Late by 1 day" or "1.0", are found. A number may stand there only as 0 or 1, or next to a word such as "no", "late" or "missed". So a date, "24 h" or "1-2 days" is still never taken.
- **The 1.9 times** now comes with its limits in the same sentence: only for customers with no clear answer, when one in ten of them is called. That is 380 calls in the sample, not the 600 calls shown.
- **Two bad results are back in view.** When the AI that saw only the request said "not fixed", it was right for 24 of 68 people (chance: 19, give or take 6). And the first rule of 50 answers, which did not hold, is next to the chart, with the 5 points around each AI score.
- **Off the page.** "More scores" is gone. The four bars of satisfaction stay in `page/residents.json`, and so do the exact answers on the four levels, out of 240: 66 for the AI with the request only, 133 for "very satisfied" every time, 109 for the AI with past answers, 148 for the simple rule. Ties count as half, and the list can be worse than chance with 10 answers: see "Added after a review of the learning curve" above.
- **Evidence.** For the sample, a file with scores from 1 to 5 and one with an NPS, the downloaded lists are the same as before, byte for byte. `node explore/own_file.mjs` gives the same figures. The new ways to read a file were tried on fictional files only.

### One page becomes two, 2026-12-23 (no new result; no figure above changes)
- **The first page is shorter.** It keeps three steps (guess, see the gap, meet the AI residents), then the call list from a visitor's own file. It gives four scores in fewer words: 154, 174 and 193 as large numbers, and the AI with past answers as a sentence, "did not beat the simple rule either". Its score, 177, is on the second page.
- **The tests move to a second page, "How we tested"** (`page/how.html`): the forecast and the sealed year, the city's calls, the AI residents with the 24 of 68, the learning curve with the rule that did not hold, bulky item pickup over the years, the table of every type, and all the limits.
- **Also on the second page only:** the 33 points between "on time" and "fixed" inside one type, and the finding that requests closed on time are not called fixed more often than late ones of the same type.
- **Still on the first page:** the AI is too mild (45 % "very" satisfied or "very" unsatisfied, against 75 % of the real residents), next to the figures where it looks right. The last card gives the result of each test, good or bad.
- **Off both pages.** The button that showed the AI with past answers, person by person. Its 240 answers stay in `residents/answers.json`.

### Changed after three fresh readers, 2026-12-23 (no new result; no figure above changes)
- **The number of agents is next to the number of people.** Both pages now say that four AI agents answered for 60 people each, and that the AI was told to answer as one person, which makes a simple rule harder to beat. Before, the first page gave the 60 at its end only, and the reason on the second page only.
- **The 1.9 times** is now told in the past, as the result of a test on half of the visitor's answers. "Should find" read like a forecast for the customers who did not answer. The calculation is the same.
- **The call list comes before the AI residents**, on the page and in its first links.
- **Not changed:** the calculations, the saved results, the AI answers, and the figures inside the two pages.
