"""[N] Two answers of the same type in the same neighborhood agree more often. Does that survive the 30-day wait, and is it one resident filing twice?"""
from harness import *

clock = pd.to_datetime(d.time_received, format="%I:%M %p", errors="coerce")
minute = (made + (clock.dt.hour.fillna(12) * 60 + clock.dt.minute.fillna(0)).astype(int) * pd.Timedelta(minutes=1))
t = pd.DataFrame({"y": y, "type": kind, "place": x.neighborhood, "day": closed.to_numpy().astype("datetime64[D]").astype(int),
                  "min": minute.to_numpy().astype("datetime64[m]").astype(np.int64)}).reset_index(drop=True)
t = t.sort_values(["type", "place", "min"], kind="stable")
same = (t.type == t.type.shift()) & (t.place == t.place.shift())
t["burst"] = (~(same & (t["min"].diff() <= 60))).cumsum()
size = t.groupby("burst").y.transform("size")
print(f"requests that belong to a burst (same type, same neighborhood, filed within an hour of each other): {(size > 1).mean():.1%} of all, {(size[t.index[test[t.index]]] > 1).mean():.1%} of the test windows")
g = t.groupby("burst").y.agg(["sum", "size"]).query("size > 1")
print(f"bursts {len(g)}, all answers equal in {((g['sum'] == 0) | (g['sum'] == g['size'])).mean():.1%}")

k = t.groupby("type").y.agg(["sum", "size"]).query("size > 1")
d_type = 2 * k["sum"] * (k["size"] - k["sum"]) / (k["size"] * (k["size"] - 1))
for label, rows in {"all requests": t, "one request per burst": t.drop_duplicates("burst")}.items():
    out = []
    for key, i in rows.groupby(["type", "place"]).indices.items():
        if len(i) < 2:
            continue
        a, b = np.triu_indices(len(i), 1)
        r = rows.iloc[i]
        yy, dd = r.y.to_numpy(), r.day.to_numpy()
        out.append(pd.DataFrame({"gap": np.abs(dd[a] - dd[b]), "differ": yy[a] != yy[b], "expect": d_type[key[0]]}))
    p = pd.concat(out)
    p["gap"] = pd.cut(p.gap, [-1, 0, 7, 29, 90, 365, 9999], labels=["same day", "1-7 d", "8-29 d", "30-90 d", "91-365 d", "over a year"])
    s = p.groupby("gap", observed=True).agg(pairs=("differ", "size"), differ=("differ", "mean"), same_type=("expect", "mean"))
    s["ratio"] = s.differ / s.same_type
    print(f"\n{label}: disagreement of two answers, same type and neighborhood, by days between closings")
    print(s.round(3).to_string())
