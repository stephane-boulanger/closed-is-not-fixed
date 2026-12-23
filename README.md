# Closed is not fixed

**A city says a request is closed. Is the problem fixed? In 25,104 real survey answers from Cincinnati, 76% of the requests were closed on time. But for 31% of all the requests, the resident said "not fixed".**

The requests are about litter, potholes, missed trash and more, from October 2015 to August 2021. This project shows the gap, then tests who can predict it: a simple rule, machine learning, or AI agents that play the residents. **The simple rule is hard to beat.**

![Of 100 requests about litter on private property, 94 were closed on time. A visitor guesses that 60 were fixed. The residents say 29, so 31 squares flip. For missing street signs, 29 were closed on time and 84 were fixed. Then 240 AI residents answer the survey next to the real answers: 154 are right, against 174 for saying "fixed" every time. Then the real answers land inside the forecast range for 25 of 27 types of request. Last, a fictional file gives two call lists: 478 customers who said "not fixed", then the worst types among 3,800 with no clear answer](docs/demo.gif)

*First, you guess: how many of 100 requests did residents call fixed? The squares you got wrong flip. Then the AI residents, the forecast, and a call list from a fictional file.*

**Try it:** download this repository (**Code**, then **Download ZIP**), unzip it, and open `page/index.html` in a browser. There is nothing to install, and the page sends nothing.

## What it shows

- **"On time" and "fixed" are two different things.** They are 33 points apart on average, over 29 types of request. The page starts with two types chosen for contrast. Litter on private property: 94% on time, 29% fixed. Missing street signs: 29% on time, 84% fixed.
- **AI residents sound right, and are often wrong.** Claude Sonnet 5.6 answered the survey in place of 240 real people. Knowing only the request, it was right 154 times; saying "fixed" every time is right 174 times. One AI wrote: "They closed it in three days, but I still see litter there." The real resident said it was fixed.
- **With 1,000 real answers, a simple list beats an AI that saw none.** In a new test with 480 other people, the list ranked the unhappy residents better, whether the AI played the resident or gave the odds. With 50 answers, its lead comes from one type of request, bulky item pickup. An AI with the same answers was not tested. This is one city and one model, tested once, after the exam.
- **A forecast saved before the answers were opened.** The answers from October 2021 to September 2022 were kept aside: this is the sealed year. The real share of "not fixed" fell inside the forecast range for 25 of 27 types of request. The ranges are wide: about 14 points on each side.
- **A call list from your own file.** Drop a CSV of closed requests, answered or not. You get two lists made of your own lines: the customers who said "not fixed", then those with no clear answer, worst types first. If the types do not clearly differ, the page says so and gives no second list. The file stays in the browser.

## Results

| Question | Result | Target, set before |
|---|---|---|
| What share of each type will be "not fixed" in the sealed year? | Forecast off by **6.1 points** on average. One average for the whole city: 16.8 | At most half of 16.8, and 80% of the ranges right: **both met** |
| Which 547 of 5,404 residents should the city call first? | Unhappy residents found by machine learning: **384**. By a simple list, worst types first: **347** | 10% more: **just met** |
| Will this resident say "fixed"? (240 people, March to August 2021) | Right answers from AI: **154**. From AI that saw past answers: **177**. From a simple rule, the most common past answer: **193** | AI with past answers clearly beats the rule: **not met** |

**The simple list is still the safer choice.** Machine learning found 10.7% more unhappy residents, but almost all of that gain came from June to September. In earlier years, the same comparison ran from 4.5% fewer to 7.9% more.

## How the test works

1. **Learn** from requests closed between October 2015 and August 2021.
2. **Save** the forecasts and the targets in git.
3. **Open** the sealed year once, and report every result.

The AI residents had a separate test, on 240 requests closed from March to August 2021.

[`PROTOCOL.md`](PROTOCOL.md) holds the rules, every change and every result, good or bad. [`explore/TRIED.md`](explore/TRIED.md) lists the ideas that did not help. In these two files, "rule 2" is the simple list, "the trees" are the machine learning model, and "the exam" is the sealed year. For the 240 AI residents, [`residents/`](residents) holds the instructions, the 8 sheets the agents read, every answer, and a short record of each agent's run.

**Stack:** Python, pandas, scikit-learn, and one HTML page with no library.

## Run it

The page needs no install. To run the tests, you need Python 3.12 or newer, and Node (tested with Python 3.14 and Node 24). In the downloaded folder:

```sh
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q test
node --test test/own.test.mjs
```

To rebuild the results shown on the page, and the page itself, from the city's file (11.6 MB), and compare them with the saved ones:

```sh
sh src/download.sh
sh src/check.sh   # a few minutes, ends with "all identical"
```

The AI answers cannot be rebuilt: they are read from `residents/`. After a change to `page/template.html` or `page/own.js`, run `python src/page.py`.

## Limits

- The city sends the survey only to people who left an e-mail address, and it only speaks for those who answered. Almost all of them used the website or the app.
- The call list was tested on people who answered the survey. On the closing day, the city cannot know who will answer.
- The second list from your own file learns from the customers who answered. The others may be different. On Cincinnati's answers from before September 2021, when the page offered this list, calling the first tenth of it beat calling at random in more than 99% of the draws. How many times better? For that first tenth, the figure was steady only with 1,000 answers, so the page hides it below. For 100 calls, a smaller share, it was not steady, so the page always speaks of one request in ten.
- "Not fixed" is the resident's view. On private property, for example, someone else may have to act.
- The 76% and the 31% stop in August 2021. In the sealed year, 62% of the requests were closed on time, and 32% were not fixed.
- The sealed year was only a separate file: nothing blocked access to it. No rule, model or forecast used it before the forecasts were saved, but its share of unhappy answers had been seen, quarter by quarter.
- The 240 AI residents ran once, with one model. An [earlier test](residents/FIRST-TEST.md), on 400 other requests, also scored below the simple list. The AI was told to answer as one person, which makes a simple rule harder to beat. A third test, on 480 other requests, compared playing the resident with giving the odds: no clear difference, and both scored below the simple list (`PROMPT-ODDS.md` and the `odds-*.json` files in `residents/`). With only 10 answers to learn from, the simple list can be worse than chance.

## Background

AI agents wrote the code and the test protocol. A separate agent recomputed the sealed year from the raw file with its own code, which is not in this repository. It reached the same conclusions: machine learning found 10.3% more unhappy residents, against 10.7% here. I set the goal and the limits: real public data and no paid API call.

Data: City of Cincinnati, [Customer Service Requests (CSR) Survey Feedback Responses](https://data.cincinnati-oh.gov/d/umfh-cri7), public domain, downloaded on 22 December 2026. This is an independent project: the City took no part in it. Code: [MIT license](LICENSE).
