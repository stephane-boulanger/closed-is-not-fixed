# Ideas tried on the rolling windows

All these runs, except those at the end, were made before the sealed year was opened; its result is in [`PROTOCOL.md`](../PROTOCOL.md). They read only `data/work/learn.csv` (closed before 2021-09-01), except where a line says otherwise. Rule 2 is the simple list, the trees are the machine learning model, and a window is a six-month practice period.

## Rules set before the first run
- At most 15 ideas. Every one is listed here, kept or not.
- Main figure: unhappy people found with 10 % of each month's calls, four windows added up, `measure.called` unchanged.
- Fair comparison: a contestant that is refreshed every month, or that uses answers received during the window, is compared with rule 2 refreshed every month. A contestant trained once per window is compared with rule 2 trained once per window.
- An answer may be used only if its request closed at least 30 days before the day being scored.
- "Kept" means: more found than the fair rule in at least 3 of 4 windows, and more in total than the unchanged trees at the same refresh rhythm. Kept does not mean proven.
- Neighborhood appears only in runs marked [N].

## Short answer
No idea reaches +10 %. The best run finds 730 unhappy people where the fair rule finds 694 (+5.2 %), and only 3 more than the unchanged trees at the same rhythm (727). The bar is 760.

## Results
15 ideas, 39 rows below (variants and refresh rhythms included). Trees are averaged over five seeds, so row 0 gives 719 where `rehearse.py`, with one seed, gives 712.
"Kept" applies the rule written above to the letter. Every kept idea beats the unchanged trees by 1 to 3 people, which is noise: none is recommended.

| Idea | Refresh | Found | Fair rule | Gain | Per window (against the rule) | AUC same type | Kept |
|---|---|---|---|---|---|---|---|
| 0 trees unchanged | static | 719 | 690 | +4.2 % | 146(+9) 176(+2) 167(+4) 230(+14) | 0.547 | reference |
| 0 trees unchanged | monthly | 727 | 694 | +4.8 % | 146(+8) 179(+5) 172(+7) 230(+13) | 0.544 | reference |
| 1 rule 2 refreshed monthly (vs static) | monthly | 694 | 690 | +0.6 % | 138(+1) 174(+0) 165(+2) 217(+1) | 0.470 | no |
| 2 rule, recent answers weigh more, half-life 180 d | static | 685 | 690 | -0.7 % | 140(+3) 176(+2) 159(-4) 210(-6) | 0.500 | no |
| 2 rule, recent answers weigh more, half-life 180 d | monthly | 683 | 694 | -1.6 % | 141(+3) 175(+1) 157(-8) 210(-7) | 0.469 | no |
| 2 rule, recent answers weigh more, half-life 365 d | static | 686 | 690 | -0.6 % | 139(+2) 176(+2) 160(-3) 211(-5) | 0.500 | no |
| 2 rule, recent answers weigh more, half-life 365 d | monthly | 686 | 694 | -1.2 % | 141(+3) 176(+2) 158(-7) 211(-6) | 0.471 | no |
| 2 rule, recent answers weigh more, half-life 730 d | static | 687 | 690 | -0.4 % | 138(+1) 176(+2) 162(-1) 211(-5) | 0.500 | no |
| 2 rule, recent answers weigh more, half-life 730 d | monthly | 696 | 694 | +0.3 % | 140(+2) 175(+1) 163(-2) 218(+1) | 0.471 | no |
| 3 trees + recent shares per type, team, city | monthly | 730 | 694 | +5.2 % | 142(+4) 184(+10) 174(+9) 230(+13) | 0.524 | yes |
| 4 [N] rule, type by neighborhood | monthly | 695 | 694 | +0.1 % | 139(+1) 178(+4) 157(-8) 221(+4) | 0.528 | no |
| 4 [N] trees + type by neighborhood share | monthly | 725 | 694 | +4.5 % | 143(+5) 180(+6) 173(+8) 229(+12) | 0.551 | no |
| 5 trees + workload | static | 714 | 690 | +3.5 % | 142(+5) 176(+2) 168(+5) 228(+12) | 0.548 | no |
| 5 trees + workload | monthly | 719 | 694 | +3.6 % | 145(+7) 176(+2) 171(+6) 227(+10) | 0.540 | no |
| 6 trees + closure flags | static | 715 | 690 | +3.6 % | 142(+5) 173(-1) 168(+5) 232(+16) | 0.547 | no |
| 6 trees + closure flags | monthly | 721 | 694 | +3.9 % | 141(+3) 174(+0) 173(+8) 233(+16) | 0.542 | no |
| 7 [N] trees + time since similar nearby | static | 722 | 690 | +4.6 % | 143(+6) 177(+3) 172(+9) 230(+14) | 0.553 | yes |
| 7 [N] trees + time since similar nearby | monthly | 728 | 694 | +4.9 % | 144(+6) 179(+5) 174(+9) 231(+14) | 0.552 | yes |
| 8 trees, last 2 years only | static | 691 | 690 | +0.1 % | 138(+1) 169(-5) 164(+1) 220(+4) | 0.548 | no |
| 8 trees, last 2 years only | monthly | 713 | 694 | +2.7 % | 140(+2) 172(-2) 171(+6) 230(+13) | 0.542 | no |
| 8 trees, last 3 years only | static | 711 | 690 | +3.0 % | 147(+10) 170(-4) 164(+1) 230(+14) | 0.554 | no |
| 8 trees, last 3 years only | monthly | 721 | 694 | +3.9 % | 143(+5) 182(+8) 164(-1) 232(+15) | 0.541 | no |
| 9 trees, half-life 2 years | static | 719 | 690 | +4.2 % | 141(+4) 177(+3) 167(+4) 234(+18) | 0.549 | no |
| 9 trees, half-life 2 years | monthly | 728 | 694 | +4.9 % | 142(+4) 180(+6) 174(+9) 232(+15) | 0.542 | yes |
| 10a type share + trees on the residual | static | 715 | 690 | +3.6 % | 142(+5) 181(+7) 171(+8) 221(+5) | 0.541 | no |
| 10a type share + trees on the residual | monthly | 714 | 694 | +2.9 % | 143(+5) 178(+4) 171(+6) 222(+5) | 0.527 | no |
| 10b type share + pairs inside the type | static | 690 | 690 | +0.0 % | 142(+5) 173(-1) 158(-5) 217(+1) | 0.508 | no |
| 10b type share + pairs inside the type | monthly | 691 | 694 | -0.4 % | 143(+5) 172(-2) 157(-8) 219(+2) | 0.504 | no |
| 11 blend, half rule half trees (logit) | static | 708 | 690 | +2.6 % | 139(+2) 178(+4) 170(+7) 221(+5) | 0.547 | no |
| 11 blend, half rule half trees (logit) | monthly | 714 | 694 | +2.9 % | 140(+2) 178(+4) 173(+8) 223(+6) | 0.541 | no |
| 12 extra trees, type as its share | static | 707 | 690 | +2.5 % | 144(+7) 176(+2) 165(+2) 222(+6) | 0.545 | no |
| 12 extra trees, type as its share | monthly | 711 | 694 | +2.4 % | 146(+8) 176(+2) 167(+2) 222(+5) | 0.536 | no |
| 13 finer rule: type, channel, timing | static | 684 | 690 | -0.9 % | 139(+2) 174(+0) 154(-9) 217(+1) | 0.509 | no |
| 13 finer rule: type, channel, timing | monthly | 686 | 694 | -1.2 % | 143(+5) 171(-3) 155(-10) 217(+0) | 0.489 | no |
| 14 linear with words of the type name | static | 686 | 690 | -0.6 % | 137(+0) 172(-2) 161(-2) 216(+0) | 0.514 | no |
| 14 linear with words of the type name | monthly | 691 | 694 | -0.4 % | 138(+0) 173(-1) 163(-2) 217(+0) | 0.497 | no |
| 15a average of trees, forest, words, residual | static | 720 | 690 | +4.3 % | 146(+9) 180(+6) 171(+8) 223(+7) | 0.546 | yes |
| 15a average of trees, forest, words, residual | monthly | 721 | 694 | +3.9 % | 142(+4) 181(+7) 174(+9) 224(+7) | 0.540 | no |
| 15b [N] one model with every new feature | monthly | 722 | 694 | +4.0 % | 139(+1) 179(+5) 176(+11) 228(+11) | 0.546 | no |

Notes on the ideas
- 3 and 4 use answers up to 30 days before each closing day. Against rule 2 refreshed every day (700 found), idea 3 gains 4.3 %, not 5.2 %.
- 5 counts only requests that got an answer, because the file holds no others. The city would know the real workload; this is a weak stand-in, and on the closing day nobody knows yet who will answer.
- 6 covers: closed on the day of creation, on the last planned day, the day after it, share of the planned time used, closed in under 10 % of a plan of 7 days or more.
- 8 and 2 say the same thing: old answers still help. Forgetting them costs people.
- 10b, 13 and 14 do no better than the rule: straight lines and finer spreadsheet cells find nothing inside the type.
- The AUC inside the type falls under 0.5 for a refreshed rule because its score moves from month to month. Counted inside type and month, the refreshed rule is at 0.500, the trees at 0.535, idea 3 at 0.533, the best [N] run (15b) at 0.553.

## How much of this is chance (`noise.py`, `final.py`)
- Order of equal scores: rule 2 finds 683 to 703 depending on the draw, 694 on average. The published 690 is a slightly unlucky draw.
- Seed: the unchanged trees find 709 to 724 over 12 seeds, 715.5 on average. The published 712 is ordinary.
- Placebo: the trees plus 5 columns of random numbers find 705 to 725 over 12 draws. Every static variant built on the trees falls inside that range, except "last 2 years only", which is worse (691).
- Paired resampling within months, 2,000 draws, gain over the fair rule: trees static +3.3 % [0.0, +6.8]; trees monthly +4.0 % [+0.7, +7.4]; idea 3 +4.1 % [+0.8, +7.4]. Idea 3 against unchanged monthly trees: +0.1 % [-1.7, +2.1].
- Share of those draws at +10 % or more: 0.1 % at best.
- These intervals do not count the fact that the best of many runs was picked, so the best run is flattered.

## Ceiling (`ceiling.py`, `ceiling_past.py`, `neighbors.py`)
Measured
- Two residents with the same type, team, timing and closing month disagree 34.0 % of the time; two residents who share only the type, 35.4 %. Knowing the rest removes 4 % of the disagreement.
- What a model can use is the past. Among look-alikes closed at least 30 days apart, one request per burst: type, team and timing remove 0.4 % of the disagreement [-1.1, 1.7]; type, team, channel, days open and planned days in bands remove 1.7 % [-0.7, 4.0].
- [N] Adding the neighborhood to type, team, timing and channel removes 3.8 % [1.6, 5.9]. On the types the rule already calls: 5.9 % [2.2, 9.5].
- [N] Agreement between neighbors is strong for closings on the same day (ratio 0.73 to the same type), 0.88 within a week, then flat around 0.94 from one month to several years. The recent part is gone when the 30-day wait ends.
- 5.8 % of requests come in bursts (same type and neighborhood, filed within an hour). In 80 % of bursts all answers are the same. Some of the "people" found may be one resident counted twice; the file has no resident number.
- A simulated clue added to rule 2 shows the strength needed: AUC inside the type of 0.61 gives +5.7 %, 0.64 gives +7.7 %, 0.67 gives +10.5 %. The best real run is at 0.554.
- Ranking types with the true shares of the window itself (cheating) finds 784, +13.6 %; the same cheat gives +7.9 % when nothing but luck is at work. Perfect knowledge of how types drift would be worth about 6 %.
- Learning curve: trees find 664, 684, 699, 712 with 12.5, 25, 50 and 100 % of the past. Still rising by about 13 to 20 per doubling. The rule stays between 678 and 690.

Inferred
- The look-alike figure with days open and planned days equals a clue worth about +3 to +4 %, which is what the trees already get. The hopeful end of its interval is worth about +7 %. The estimate uses bands and leaves out hour and weekday, so it is a strong hint, not a proof.
- With the neighborhood, the ceiling is about +7 to +9 %, and its hopeful end passes +10 %. No run got near it, and the protocol keeps the neighborhood out of the main model.
- If the learning curve kept its slope, +10 % would take about ten times more answers. That is an extrapolation.
- What seems to be missing is what the resident saw: whether the job was done, photos, notes, reopened or repeated requests. None of it is in this file as something known on the closing day.

## Three more ideas, tried after the exam (`alarms_and_returns.py`, `mix.py`)
All three failed, so none is on the page. They use answers from before September 2021 only. The pass marks were written before the runs, but in a working copy: the history of this repository does not show it. The two scripts were rewritten after the runs. They give the same alarms, the same ratio and the same gains; the rest moves a little.
- **An alarm when a type of request changes, for worse or for better.** Each month, the last 30 answers of a type are compared with all its earlier ones. It rang 12 times in 3.9 years, 4 times as often as on shuffled answers (pass mark: 3 times). But the next 30 answers confirmed only 3 of the 11 alarms that could be checked (pass mark: two thirds). 9 of the 12 were for worse, and 2 of the 8 that could be checked were confirmed. Most were short bursts.
- **[N] "Not fixed" means the problem comes back.** After a "not fixed", another request of the same type in the same neighborhood within 60 days is hardly more likely than after a "fixed": ratio 1.02, compared inside each type and neighborhood (95 % interval 1.00 to 1.04; pass mark: 1.15). In the 60 days before the request, the ratio is 0.98. The other mark, to do better than that, was met: 1.04 times (1.01 to 1.08). So there may be a very small effect, far too small to use. The file only holds requests that got a survey answer, so it can miss real returns.
- **Mixing AI answers with real ones.** Next to a few real answers, many answers from the AI that saw only the request are worth 1.2 % more real ones on the 240 people (95 % interval 0.0 to 6.3), and 8.0 % on the 400 of the first AI test (3.2 to 15.4). With past answers, the AI is worth 15.2 % (5.9 to 31.2). Pass mark: 20 %, and a lower bound above 5 %. With no AI, the past share of the type is worth 35.0 % (18.5 to 61.4). We also started the simple list from the AI's average for each type. With one real answer per type, this adds 0.09 to the AUC, but it may add nothing (-0.01 to 0.22; pass mark: 0.02, and an interval above zero). With 2, 3 or 5, it adds less.
