"""A small fictional survey with a trap: every answer changes on the day the past must stop."""
import runpy
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

SRC = Path(__file__).parents[1] / "src"
sys.path.insert(0, str(SRC))
import forecast
import gap
import residents
from score import facts
from test_measure import raw


@pytest.fixture
def city(tmp_path, monkeypatch):
    """Four requests a day, 2015 to 2022. Residents say yes until 29 January 2021, and no from then on."""
    day = pd.date_range("2015-10-01", "2022-09-30").repeat(4)
    before = day < "2021-01-30"
    d = pd.DataFrame([raw()]).loc[[0] * len(day)].assign(sr_number=[f"T{i}" for i in range(len(day))], sr_type_desc="POTHOLE, REPAIR", date_created=day.strftime("%Y-%m-%d"),
        date_closed=day.strftime("%Y-%m-%d"), planned_end_date=day.strftime("%Y-%m-%d"), csr_svy_rslvd=np.where(before, "Yes", "No"),
        csr_svy_ovall_satisfied=np.where(before, "Very Satisfied", "Very Unsatisfied"))
    d.iloc[:3, d.columns.get_loc("csr_svy_ovall_satisfied")] = ["Satisfied", "Unsatisfied", "Very Unsatisfied"]
    (tmp_path / "data/raw").mkdir(parents=True)
    d.to_csv(tmp_path / "data/raw/survey.csv", index=False)
    monkeypatch.chdir(tmp_path)
    runpy.run_path(str(SRC / "prepare.py"), run_name="__main__")
    return d


def test_learning_stops_a_month_before_the_sealed_year(city):
    learn, last = (pd.read_csv(f, dtype=str) for f in ("data/work/learn.csv", "data/sealed/exam.csv"))
    assert learn.date_closed.max() == "2021-08-31" and last.date_closed.min() == "2021-10-01"
    assert gap.load().closed.max() == pd.Timestamp("2021-08-31")


def test_closed_on_the_planned_day_is_on_time_and_yes_means_fixed(city):
    d = gap.load()
    assert d.on_time.all() and d[d.closed < "2021-01-30"].fixed.all() and not d[d.closed >= "2021-01-30"].fixed.any()


def test_a_forecast_never_reads_the_year_it_forecasts(city):
    assert forecast.shares(forecast.table(), "2021-02-28")["all past years"].item() == 0


def test_the_briefing_holds_no_answer_from_the_tested_months(city):
    d = residents.answers()
    yes, mood = residents.past(d)
    assert yes.yes.item() == 1 and mood["Very Unsatisfied"].item() < .001
    first = residents.first_ai_test(pd.read_csv("data/work/learn.csv", dtype=str)).sr_number
    who = residents.people(d)
    assert len(who) == 240 and not who.sr_number.isin(first).any()


def test_the_answer_never_changes_the_facts():
    rows = pd.DataFrame([raw(), raw(sr_number="2")])
    assert facts(rows.assign(unhappy=[0, 1])).equals(facts(rows.assign(unhappy=[1, 0])))


def test_a_90_percent_range_holds_9_times_in_10():
    rng, p, n = np.random.default_rng(1), .3, 200
    assert .87 < (abs(rng.binomial(n, p, 20000) / n - p) <= forecast.width(p, n, 0)).mean() < .93
