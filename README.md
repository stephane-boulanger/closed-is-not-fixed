# Closed is not fixed

**A city closed 76% of these requests on time. For 31% of them, the resident said the problem was not fixed.** This page shows the gap, then tests who can predict it: a simple rule, machine learning, or AI agents that play the residents.

It uses 25,104 real survey answers about requests such as litter, potholes and missed trash, published by the City of Cincinnati.

![100 requests closed on time turn orange one by one when the residents answer. Then 240 AI residents answer the survey next to the real answers, and score lower than saying "fixed" every time. Last, real answers land inside the forecast ranges for 25 of 27 types of request](docs/demo.gif)

To try it, open `page/index.html` in a browser. There is nothing to install, and the page sends nothing.

## What it shows

- **On time does not mean fixed.** For litter on private property, the city closed 94% of the requests on time. 71% of the residents said "not fixed".
- **AI residents sound right, and are often wrong.** Claude Sonnet 5.6 answered the survey in place of 240 real people. One AI wrote: "They closed it in three days, but I still see litter there." The real resident said it was fixed.
- **A forecast that could fail.** The forecasts and the pass marks were saved first. Then the last year was opened, once.
- **Your own file.** Drop a CSV with three columns and get the same view for your customers. The file stays in the browser.

## Results

| Test | Result | Pass mark | |
|---|---|---|---|
| Forecast the share of "not fixed" for 27 types of request, for the year ahead | Off by **6.1 points** on average; **25 of 27** ranges held | At most half the error of the city average (16.8 points), and 80% of the ranges | Passed |
| Choose which 547 residents to call back first | Machine learning reached **384** unhappy residents, a simple list by request type **347** | 10% more than the simple list | Passed, but not steady |
| Say "fixed" or "not fixed" for each of 240 residents | AI with past answers: **177** right. AI with the request only: **154** | Better than a simple rule: **193** | Failed |

**The simple list is still the safer choice.** Machine learning found 10.7% more unhappy residents, but almost all of that gain came from June to September. In earlier years, the same comparison ran from 4.5% fewer to 7.9% more.

## How the test works

```mermaid
flowchart LR
  A[Survey file] --> B["October 2015 to August 2021<br/>learn"]
  A --> C["October 2021 to September 2022<br/>sealed"]
  B --> D["Rules, models,<br/>forecasts"]
  D --> E["Forecasts and pass marks<br/>committed"]
  E --> F{"Sealed year<br/>opened once"}
  C --> F
  F --> G[Page]
```

[`PROTOCOL.md`](PROTOCOL.md) holds the rules, every change and every result, good or bad. [`explore/TRIED.md`](explore/TRIED.md) lists the ideas that did not help. The exact instructions given to the AI residents are in [`residents/PROMPT.md`](residents/PROMPT.md).

**Stack:** Python, pandas, scikit-learn, and one HTML page with no library.

## Run it

Python 3.14 and Node 24 were used.

```sh
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q test
node --test test/own.test.mjs
```

To rebuild everything from the city's file (11.6 MB):

```sh
sh src/download.sh
python src/prepare.py      # clean the file and split it by time
python src/exam.py check   # compute the sealed year again and compare
python src/page.py         # build the page
```

## Limits

- The survey only speaks for people who answered it, and almost all of them used the website or the app.
- "Not fixed" is the resident's view. On private property, for example, someone else may have to act.
- The sealed year was a separate file, not a lock. The code never used it before the forecasts were saved, but its overall share of unhappy answers had been seen.
- The AI residents ran once, with one model. They were told to answer as one person, which makes a simple rule harder to beat.

## Background

AI agents wrote the code and the test protocol. A separate agent recomputed the sealed year from the raw file with its own code and found the same results. I set the goal and the limits: real public data, everything local, no paid API call.

Data: [City of Cincinnati, Customer Service Requests survey](https://data.cincinnati-oh.gov/d/umfh-cri7), public domain. Code: [MIT license](LICENSE).
