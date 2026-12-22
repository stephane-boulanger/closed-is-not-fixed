"""How much signal is left once the type is known? Look-alike pairs, hindsight, required strength, learning curve."""
from harness import *

rng = np.random.default_rng(311)
t = pd.DataFrame({"y": y, "type": kind, "team": x.group_desc, "timing": x.timing, "channel": x.channel, "place": x.neighborhood, "month": month,
                  "day": closed.dt.strftime("%Y-%m-%d"), "opened": made.dt.strftime("%Y-%m-%d"), "open": x.days_open.round(3), "plan": x.planned_days, "w": window})


def pairs(rows, keys):
    """Disagreement among all pairs of answers that share the keys, next to what the type share alone would give for the same pairs."""
    g = rows.groupby(keys, observed=True).y.agg(["sum", "size"])
    g = g[g["size"] > 1]
    n = g["size"] * (g["size"] - 1) / 2
    differ = g["sum"] * (g["size"] - g["sum"])
    k = rows.groupby("type").y.agg(["sum", "size"])
    k = k[k["size"] > 1]
    d_type = 2 * k["sum"] * (k["size"] - k["sum"]) / (k["size"] * (k["size"] - 1))
    expected = d_type.reindex(g.index.get_level_values("type")).to_numpy()
    # each group weighs its number of people, so that one huge group does not decide alone
    w = g["size"] / g["size"].sum()
    return {"groups": len(g), "people": int(g["size"].sum()), "pairs": int(n.sum()), "disagree": (w * differ / n).sum(), "same type, any": (w * expected).sum()}


def boot(rows, keys, draws=300):
    """95 % interval of disagreement(look-alikes) / disagreement(same type), resampling groups."""
    g = rows.groupby(keys, observed=True).y.agg(["sum", "size"])
    g = g[g["size"] > 1]
    k = rows.groupby("type").y.agg(["sum", "size"]).query("size > 1")
    e = (2 * k["sum"] * (k["size"] - k["sum"]) / (k["size"] * (k["size"] - 1))).reindex(g.index.get_level_values("type")).to_numpy()
    a = (2 * g["sum"] * (g["size"] - g["sum"]) / (g["size"] * (g["size"] - 1))).to_numpy()
    s, out = g["size"].to_numpy(), []
    for _ in range(draws):
        i = rng.integers(0, len(s), len(s))
        out.append((s[i] * a[i]).sum() / (s[i] * e[i]).sum())
    return np.percentile(out, [2.5, 97.5])


print("== 1. look-alike pairs, all learning years ==")
other = t[t.type != "METAL FURNITURE, SPEC COLLECTN"]
for label, rows in {"all": t, "without the biggest type (metal furniture)": other}.items():
    for keys in (["type", "team", "timing", "month"], ["type", "team", "timing", "channel", "month"], ["type", "team", "timing", "month", "place"],
                 ["type", "team", "day", "open", "plan"], ["type", "team", "day", "open", "plan", "place"]):
        p = pairs(rows, keys)
        lo, hi = boot(rows, keys)
        print(f"{label:42} {'+'.join(keys):40} people {p['people']:6} pairs {p['pairs']:7} disagree {p['disagree']:.3f} same type {p['same type, any']:.3f} ratio {p['disagree'] / p['same type, any']:.3f} [{lo:.3f}, {hi:.3f}]")

print("\n== 2. hindsight: rank with the true shares of the window itself (cheating, upper bound that also fits noise) ==")
for keys in (["type"], ["type", "timing"], ["type", "team", "timing", "month"]):
    share_now = t[test].groupby(["w"] + keys, observed=True).y.transform("mean")
    s = np.full(len(y), np.nan)
    s[test] = share_now
    # same thing on answers redrawn from rule 2: what the cheat gains when there is nothing to find
    r, fake = walk(by_type), []
    q = np.clip(r[test], 0.01, 0.99)
    for _ in range(40):
        yy = pd.Series(rng.binomial(1, q), t[test].index)
        ss = yy.groupby([t[test][c] for c in ["w"] + keys]).transform("mean").to_numpy()
        base = sum(yy[window[test] == k].to_numpy()[called(q[window[test] == k], month[test][window[test] == k])].sum() for k in range(4))
        got = sum(yy[window[test] == k].to_numpy()[called(ss[window[test] == k], month[test][window[test] == k])].sum() for k in range(4))
        fake.append(got / base - 1)
    f, b = found(s), found(r)
    print(f"{'+'.join(keys):28} found {f.sum()} vs rule {b.sum()} = {100 * (f.sum() / b.sum() - 1):+.1f} %; same cheat when only the type matters: {100 * np.mean(fake):+.1f} % (sd {100 * np.std(fake):.1f})")

print("\n== 3. strength needed: rule 2 plus a simulated clue of known strength inside the type ==")
r = walk(by_type)
lr = np.log(r / (1 - r))
for shift in (0, .1, .2, .3, .4, .5, .6, .7, .8, 1.0):
    got, auc = [], []
    for _ in range(30):
        clue = rng.normal(size=len(y)) + shift * y
        s = lr + shift * (clue - shift / 2)
        got.append(found(s).sum())
        auc.append(same_type(s))
    print(f"clue shift {shift:.1f}  AUC same type {np.mean(auc):.3f}  found {np.mean(got):.0f} (sd {np.std(got):.0f})  vs 690: {100 * (np.mean(got) / 690 - 1):+.1f} %")

print("\n== 4. best possible if every type were pure luck inside: precision by rank ==")
c = np.concatenate([np.flatnonzero(window == k)[called(r[window == k], month[window == k])] for k in range(4)])
print("called by rule:", len(c), "unhappy share", y[c].mean().round(3), "mean predicted", r[c].mean().round(3), "types called", pd.Series(kind[c]).nunique())
print(t.iloc[c].groupby("type").y.agg(["size", "mean"]).sort_values("size", ascending=False).head(10).round(2).to_string())
need = int(np.ceil(1.1 * 690))
print(f"needed for +10 %: {need} of {len(c)} calls = {need / len(c):.1%} unhappy, against {690 / len(c):.1%}")

print("\n== 5. learning curve: unchanged trees and rule with less past (random share of the past, 5 draws) ==")
for part in (.125, .25, .5, 1):
    res = []
    for k in range(5 if part < 1 else 1):
        keep = np.random.default_rng(k).random(len(y)) < part
        def cut(f):
            return lambda a, b, c: f(a[keep[a.index]], b[keep[a.index]], c)
        res.append([found(walk(cut(by_type))).sum(), found(walk(cut(trees))).sum()])
    print(f"past kept {part:.1%}: rule {np.mean(res, 0)[0]:.0f}, trees {np.mean(res, 0)[1]:.0f}")
