# Closed is not fixed

**A city says a request is closed. Is the problem fixed? In 25,104 real survey answers from Cincinnati, 76% of the requests were closed on time. But for 31% of all the requests, the resident said "not fixed".**

**[Open the page](https://stephane-boulanger.github.io/closed-is-not-fixed/)** and guess first. There is nothing to install, and the page sends nothing.

The requests are about litter, potholes, missed trash and more, from October 2015 to August 2021. This project shows the gap, then tests who can predict it: a simple rule, machine learning, or AI agents that play the residents. **The simple rule is hard to beat.**

I worked on customer surveys at AXA Banque and SNCF Connect. This is a personal project about one question behind such surveys: the case is closed, but is the problem fixed?

![Litter on private property: a visitor guesses that 60 of 100 requests were fixed, the residents say 29, and 31 squares flip. With a fictional file, one more guess ends on 100 squares: 32 were closed on time and are not fixed. Then its call list opens. Last, 240 AI residents answer the survey: 154 are right, against 174 for saying "fixed" every time](docs/demo.gif)

*First, you guess: how many of 100 requests did residents call fixed? The squares you got wrong flip. Then a fictional file: one more guess, then its call list. Last, the AI residents.*

## What it shows

- **"On time" and "fixed" are two different things.** Inside one type of request, they are 33 points apart on average, over 29 types. Either one can be higher. The page starts with two types chosen for contrast. Litter on private property: 94% on time, 29% fixed. Missing street signs: 29% on time, 84% fixed.
- **A call list from your own file.** Drop a CSV of closed requests, answered or not, and say how many you can call. You get your own lines back in order: the customers who said "not fixed" first, then those with no clear answer, worst types first. If the types do not clearly differ, you get only the first group. When an answer is unclear, such as "Mostly", the page asks what it means. The file stays in the browser.
- **AI residents sound right, and are often wrong.** Claude Sonnet 5.6 answered the survey in place of 240 real people. Knowing only the request, it was right 154 times; saying "fixed" every time is right 174 times. Four agents did this, for 60 people each. One AI wrote: "They closed it in three days, but I still see litter there." The real resident said it was fixed.
- **A forecast saved before the answers were opened.** The answers from October 2021 to September 2022 were kept aside: this is the sealed year. The real share of "not fixed" fell inside the forecast range for 25 of 27 types of request. The ranges are wide: about 14 points on each side.

## Results

| Question | Result | Target, set before |
|---|---|---|
| What share of each type will be "not fixed" in the sealed year? | Forecast off by **6.1 points** on average. One average for the whole city: 16.8 | At most half of 16.8, and 80% of the ranges right: **both met** |
| Which 547 of 5,404 residents should the city call first? | Unhappy residents found by machine learning: **384**. By a simple list, worst types first: **347** | 10% more: **just met** |
| Will this resident say "fixed"? (240 people, March to August 2021) | Right answers from AI: **154**. From AI that saw past answers: **177**. From a simple rule, the most common past answer: **193** | AI with past answers clearly beats the rule: **not met** |

**The simple list is still the safer choice.** Machine learning found 10.7% more unhappy residents, but almost all of that gain came from June to September. In earlier years, the same comparison ran from 4.5% fewer to 7.9% more.

<details><summary>One more test: how many real answers does the simple list need?</summary>

**With 1,000 real answers, a simple list beats an AI that saw none.** In a new test with 480 other people, the list ranked the unhappy residents better, whether the AI played the resident or gave the odds. The rule we wrote first said 50 answers, but there the lead comes from one type of request, bulky item pickup. After a review, we asked for a stricter test: 1,000 answers only just pass it, and 2,000 pass it clearly. An AI with the same answers was not tested. One city, one model, one test, done after the exam.

</details>

## How the test works

1. **Learn** from requests closed between October 2015 and August 2021.
2. **Save** the forecasts, the targets and the exam script in git: commit [`f7dc414`](../../commit/f7dc414).
3. **Open** the sealed year once, and report every result: commit [`9c6ed5c`](../../commit/9c6ed5c).

Only 64 seconds separate these two commits: the script was ready, so opening the year took one command. The times come from my computer. They show the order, but nobody else can confirm them.

[`PROTOCOL.md`](PROTOCOL.md) holds the rules, every change and every result, good or bad. [`explore/TRIED.md`](explore/TRIED.md) lists the ideas that did not help. In these two files, "rule 2" is the simple list, "the trees" are the machine learning model, and "the exam" is the sealed year.

<details><summary><b>How the AI agents were run</b></summary>

- **240 people, 8 agents.** Each agent read one sheet of 60 residents and gave one answer per resident, all 60 in one reply. Four agents saw the requests only. The other four saw the same requests with past answers.
- **480 other people, 16 agents.** Eight agents played the residents, as above. The other eight read the same sheets and gave the odds that each resident is unhappy.
- **What an agent received.** Its instructions and its sheet: type of request, month, app or website, days to close, days allowed. Never the real answer, a request number or an address. Each session also loaded general text, such as my working instructions, an index of my private notes and lists of tools. A search found no survey result in it.
- **The rules came first.** The rule and the instructions were saved before any answer: [`1456b8d`](../../commit/1456b8d) for the 240 people, [`8616edc`](../../commit/8616edc) and [`64a0442`](../../commit/64a0442) for the 480.
- **What you can check.** [`residents/`](residents) holds the instructions, the sheets of the 240 people, every answer, and one short record per agent. The full logs are private, so what each agent opened is my word only.

</details>

**Stack:** Python, pandas, scikit-learn, and two HTML pages with no library.

## Run it

To keep a copy of the page, download this repository (**Code**, then **Download ZIP**) and open `page/index.html`. To run the tests, you need Python 3.12 or newer, and Node (tested with Python 3.14 and Node 24):

```sh
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q test
node --test test/own.test.mjs
```

To rebuild the results and the two pages from the city's file (11.6 MB), and compare them with the saved ones:

```sh
sh src/download.sh
sh src/check.sh   # a few minutes, ends with "all identical"
```

The AI answers cannot be rebuilt: they are read from `residents/`. `page/template.html` is the source of the first page, and `page/how-template.html` of the second. They share `style.css` and `shared.js`; `own.js` holds the call list. After a change to one of these, run `python src/page.py` (it needs the city's file: `sh src/download.sh`).

<details><summary>What each script in <code>src/</code> does</summary>

| Script | What it does |
|---|---|
| `download.sh` | Gets the city's file and checks it |
| `prepare.py` | Cleans it, and puts the sealed year in its own file |
| `gap.py` | Compares "closed on time" with "fixed", type by type |
| `score.py` | Holds the methods to compare: simple rules and machine learning |
| `measure.py` | Counts the unhappy residents found by a call list |
| `rehearse.py` | Compares the methods on four practice periods |
| `forecast.py` | Forecasts the share of "not fixed" for each type, with a range |
| `exam.py` | Opens the sealed year once, or computes the result again |
| `after.py` | Looks at earlier years, to see if the gain of machine learning is steady |
| `personas.py` | Scores the first AI test, on 400 requests |
| `residents.py` | Writes the sheets of the 240 people and scores the AI answers |
| `odds.py` | Does the same for the 480 people, and computes the learning curve |
| `page.py` | Builds the two pages, `page/index.html` and `page/how.html` |
| `check.sh` | Rebuilds the saved results and the two pages, and compares them |

</details>

## Limits

- The city sends the survey only to people who left an e-mail address, and it only speaks for those who answered. Almost all of them used the website or the app.
- The call list was tested on people who answered the survey. On the closing day, the city cannot know who will answer.
- The list from your own file learns from the customers who answered; the others may be different, and a forecast of their answers failed its check, so the page gives none ([`PROTOCOL.md`](PROTOCOL.md)).
- "Not fixed" is the resident's view. On private property, for example, someone else may have to act.
- The 76% and the 31% stop in August 2021. In the sealed year, 62% of the requests were closed on time, and 32% were not fixed.
- The sealed year was only a separate file: nothing blocked access to it. No rule, model or forecast used it before the forecasts were saved, but its share of unhappy answers had been seen, quarter by quarter.
- Each AI test ran once, with one model. The first one, [4 agents on 400 other requests](residents/FIRST-TEST.md), also scored below the simple list. An AI resident was told to answer as one person, which makes a simple rule harder to beat.
- Between playing the resident and giving the odds, we found no clear difference, and both scored below the simple list. With only 10 answers to learn from, the simple list can be worse than chance.

## Background

AI agents wrote the code and the test protocol. A separate agent recomputed the sealed year from the raw file with its own code, which is not in this repository. It reached the same conclusions: machine learning found 10.3% more unhappy residents, against 10.7% here. I set the goal and the limits: real public data and no paid API call.

Data: City of Cincinnati, [Customer Service Requests (CSR) Survey Feedback Responses](https://data.cincinnati-oh.gov/d/umfh-cri7), public domain, downloaded on 22 December 2026. This is an independent project: the City took no part in it. Code: [MIT license](LICENSE).
