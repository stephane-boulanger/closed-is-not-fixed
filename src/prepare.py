"""Clean the survey file and split it by time. The exam year goes to its own sealed file."""
import sys
import pandas as pd

LEARN_END, EXAM_START, EXAM_END = "2021-09-01", "2021-10-01", "2022-10-01"
FACTS = ["sr_number", "user_id", "sr_type_desc", "group_desc", "dept_name", "neighborhood", "date_created",
         "time_received", "date_closed", "planned_hours_tostart_response", "planned_end_date", "planned_completion_days"]


def clean(raw):
    answer = raw.csr_svy_ovall_satisfied.str.strip().str.lower()
    d = raw[FACTS].assign(unhappy=answer.map({"very satisfied": 0, "satisfied": 0, "unsatisfied": 1, "very unsatisfied": 1}))
    d = d.dropna(subset=["unhappy"]).astype({"unhappy": int})
    d = d[d.groupby("sr_number").unhappy.transform("nunique") == 1].drop_duplicates("sr_number")
    return d[(d.date_closed >= "2015-10-01") & (d.date_closed < EXAM_END)].sort_values(["date_closed", "sr_number"])


if __name__ == "__main__":
    d = clean(pd.read_csv("data/raw/survey.csv", dtype=str))
    learn, exam = d[d.date_closed < LEARN_END], d[d.date_closed >= EXAM_START]
    learn.to_csv("data/work/learn.csv", index=False)
    exam.to_csv("data/sealed/exam.csv", index=False)
    print(f"learn {len(learn)}  gap {len(d) - len(learn) - len(exam)}  exam {len(exam)}", file=sys.stderr)
