"""Prints the table of TRIED.md from the saved scores."""
import pickle
import re
from harness import *

runs = pickle.load(open(ROOT / "explore/scores/b.pkl", "rb"))
rule = {m: walk(by_type, m) for m in (False, True)}
trees_found = {m: found(runs["0 trees unchanged", m]).sum() for m in (False, True)}
print("| Idea | Refresh | Found | Fair rule | Gain | Per window (against the rule) | AUC same type | Kept |\n|---|---|---|---|---|---|---|---|")
for (n, m), s in sorted(runs.items(), key=lambda r: (int(re.match(r"\d+", r[0][0]).group()), r[0][0], r[0][1])):
    r = line(n, s, rule[m and not n.startswith("1 ")])
    keep = "reference" if n.startswith("0") else "yes" if r["wins"] >= 3 and r["found10"] > trees_found[m] else "no"
    print(f"| {n} | {'monthly' if m else 'static'} | {r['found10']} | {r['rule']} | {r['vs_rule_%']:+.1f} % | {r['per_window']} | {r['auc_same_type']:.3f} | {keep} |")
