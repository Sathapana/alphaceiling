import pandas as pd, numpy as np, itertools, json
import reliability_lab as rl

out = {}
df = pd.read_parquet("goemotions_raw.parquet")
EMO = [c for c in df.columns if c not in
       ("text", "id", "author", "subreddit", "link_id", "parent_id", "created_utc", "rater_id", "example_very_unclear")]
lab = df[EMO].to_numpy(dtype=np.int8)
n_lab = lab.sum(axis=1)
single = np.where(n_lab == 1, np.argmax(lab, axis=1), -1)
single = np.where(n_lab == 0, EMO.index("neutral"), single)
work = df.loc[single >= 0, ["id", "rater_id", "subreddit"]].copy()
work["value"] = [EMO[i] for i in single[single >= 0]]

# ---------- slice intervals: is the spread real at this slice size? ----------
slices = {"pooled": work}
for s in ["cringe", "AnimalsBeingBros", "TheSimpsons"]:
    slices[s] = work[work.subreddit == s]
out["slice_intervals"] = {}
for name, fr in slices.items():
    rf = rl.RatingFrame.from_long(fr, unit="id", rater="rater_id", value="value")
    st = rl.ReliabilityStudy(rf, measurement="nominal", values=EMO, coders=rl.CoderSpec(by="rater_id"),
                             design="human_panel")
    res = st.alpha()
    b = res.bootstrap(scheme="units", n_resamples=300, random_state=7)
    e = b.estimates["as_missing"] if hasattr(b, "estimates") else None
    out["slice_intervals"][name] = dict(alpha=round(float(res["as_missing"].alpha), 3),
                                        units=int(rf.n_units),
                                        low=round(float(e.low), 3) if e is not None else None,
                                        high=round(float(e.high), 3) if e is not None else None)
    print(name, out["slice_intervals"][name])

# ---------- empirical ceiling: majority of the panel vs a held-out coder ----------
items = work.groupby("id")["value"].agg(list)
items = items[items.apply(len) >= 3]
hits = tot = 0
for vals in items:
    v = vals[:3]
    if len(set(v)) == 1:
        hits += 3; tot += 3; continue
    for i in range(3):
        rest = [v[j] for j in range(3) if j != i]
        mode = pd.Series(rest).mode().iloc[0]
        hits += int(mode == v[i]); tot += 1
out["goemotions_majority_ceiling"] = dict(items=int(len(items)), trials=int(tot),
                                          accuracy=round(hits / tot, 3))
print("\nGoEmotions 3-rater items:", len(items), "| majority-of-2 vs held-out coder accuracy:",
      out["goemotions_majority_ceiling"])

# same for the 5-rater items (stronger majority)
items5 = work.groupby("id")["value"].agg(list)
items5 = items5[items5.apply(len) == 5]
hits = tot = 0
for vals in items5:
    v = vals[:5]
    for i in range(5):
        rest = [v[j] for j in range(5) if j != i]
        mode = pd.Series(rest).mode().iloc[0]
        hits += int(mode == v[i]); tot += 1
out["goemotions_majority_ceiling_5"] = dict(items=int(len(items5)), trials=int(tot), accuracy=round(hits / tot, 3))
print("GoEmotions 5-rater items:", len(items5), "| majority-of-4 vs held-out coder:",
      out["goemotions_majority_ceiling_5"])

print("\n" + json.dumps(out, indent=1))
