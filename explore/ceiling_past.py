"""Ceiling a model could use: look-alikes closed at least 30 days apart, one request per burst, turned into people found with the simulated clue table."""
import warnings
from harness import *
warnings.filterwarnings("ignore")

clock = pd.to_datetime(d.time_received, format="%I:%M %p", errors="coerce")
minute = made + (clock.dt.hour.fillna(12) * 60 + clock.dt.minute.fillna(0)).astype(int) * pd.Timedelta(minutes=1)
t = pd.DataFrame({"y": y, "type": kind, "team": x.group_desc, "timing": x.timing, "channel": x.channel, "place": x.neighborhood, "month": month,
                  "open": pd.qcut(x.days_open, 5, labels=False, duplicates="drop"), "plan": pd.qcut(x.planned_days, 4, labels=False, duplicates="drop"),
                  "day": closed.to_numpy().astype("datetime64[D]").astype(int), "min": minute.to_numpy().astype("datetime64[m]").astype(np.int64)})
t = t.sort_values(["type", "place", "min"], kind="stable")
same = (t.type == t.type.shift()) & (t.place == t.place.shift())
t = t[~(same & (t["min"].diff() <= 60))].reset_index(drop=True)
rng = np.random.default_rng(311)


def cells(rows, keys, far):
    """Per cell: people, disagreement of its pairs, disagreement of the pairs of the same type, both with the same limit on days apart."""
    out = []
    for key, i in rows.groupby(keys, observed=True).indices.items():
        r = rows.iloc[i].sort_values("day")
        yy, dd = r.y.to_numpy(), r.day.to_numpy()
        k = np.searchsorted(dd, dd - far, side="right") if far else np.arange(len(r))
        cum = np.r_[0, np.cumsum(yy)]
        n = k.sum()
        if n:
            ones = cum[k]
            out.append((key[0] if isinstance(key, tuple) else key, len(r), (np.where(yy == 1, k - ones, ones)).sum() / n))
    return pd.DataFrame(out, columns=["type", "people", "differ"])


for label, rows in {"all types": t, "types the rule calls (past share over 50 %)": t[t.type.map(share(t.type, t.y, t.y.mean())) > 0.5]}.items():
    base = cells(rows, ["type"], 30).set_index("type").differ
    print(f"\n{label}: {len(rows)} requests, one per burst")
    for far, keys in [(0, ["type", "team", "timing", "month"]), (0, ["type", "team", "timing", "channel", "month"]), (30, ["type", "team", "timing"]), (30, ["type", "team", "timing", "channel"]),
                      (30, ["type", "team", "channel", "open", "plan"]), (30, ["type", "place"]), (30, ["type", "team", "timing", "channel", "place"])]:
        c = cells(rows, keys, far)
        c["base"] = c.type.map(base)
        c = c.dropna()
        w, a, b = c.people.to_numpy(), c.differ.to_numpy(), c.base.to_numpy()
        ratio = (w * a).sum() / (w * b).sum()
        boots = [(w[i] * a[i]).sum() / (w[i] * b[i]).sum() for i in (rng.integers(0, len(w), len(w)) for _ in range(500))]
        lo, hi = np.percentile(boots, [2.5, 97.5])
        explained, spread = max(0, 1 - ratio), (w * b).sum() / w.sum() / 2
        shift = np.sqrt(explained / max(1 - explained, 1e-9) / spread)
        print(f"{'30+ days apart' if far else 'any day in month':17} {'+'.join(keys):36} people {w.sum():6} disagree {(w * a).sum() / w.sum():.3f} same type {(w * b).sum() / w.sum():.3f} ratio {ratio:.3f} [{lo:.3f}, {hi:.3f}] -> equivalent clue shift {shift:.2f}")
