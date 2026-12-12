import pandas as pd, numpy as np, json
import reliability_lab as rl

df = pd.read_parquet("goemotions_raw.parquet")
print("example_very_unclear dtype:", df["example_very_unclear"].dtype,
      "| value_counts:", df["example_very_unclear"].astype(str).value_counts().head(3).to_dict())

EMO = [c for c in df.columns if c not in
       ("text", "id", "author", "subreddit", "link_id", "parent_id", "created_utc", "rater_id", "example_very_unclear")]
lab = df[EMO].to_numpy(dtype=np.int8)
n_lab = lab.sum(axis=1)

POS = {"admiration","amusement","approval","caring","desire","excitement","gratitude","joy","love","optimism","pride","relief"}
NEG = {"anger","annoyance","disappointment","disapproval","disgust","embarrassment","fear","grief","nervousness","remorse","sadness"}
AMB = {"confusion","curiosity","realization","surprise"}

def collapse(names):
    g = []
    for e in EMO:
        g.append("neutral" if e == "neutral" else ("positive" if e in POS else "negative" if e in NEG else "ambiguous"))
    g = np.array(g)
    out = []
    for row_idx in range(lab.shape[0]):
        on = np.flatnonzero(lab[row_idx])
        if len(on) == 0:
            out.append("neutral")
        elif len(on) == 1:
            out.append(g[on[0]])
        else:
            s = set(g[on])
            out.append("mixed" if len(s) > 1 else s.pop())
    return np.array(out)

coll = collapse(EMO)
work = df.loc[:, ["id", "rater_id"]].copy()
work["v3"] = coll
print("3-way coding mix:", pd.Series(coll).value_counts(normalize=True).round(3).to_dict())

rf = rl.RatingFrame.from_long(work, unit="id", rater="rater_id", value="v3")
s3 = rl.ReliabilityStudy(rf, measurement="nominal", values=["neutral", "positive", "negative", "ambiguous", "mixed"],
                         coders=rl.CoderSpec(by="rater_id"), design="human_panel")
r3 = s3.alpha()
print("\n=== 5-way collapsed (all ratings kept) ===")
print(str(r3.summary())[:1200])

# --- does the nominal single-label reduction drop precisely the disputed items?
single_mask = n_lab <= 1
item_drop = work.groupby("id").apply(lambda g: 0.0, include_groups=False)  # placeholder
per_item = pd.DataFrame({"id": df["id"], "single": single_mask})
drop_rate = per_item.groupby("id")["single"].mean()
print("\nitems with >=1 dropped coding:", round(float((drop_rate < 1).mean()), 4),
      "| mean drop rate among those:", round(float(1 - drop_rate[drop_rate < 1].mean()), 4))

# --- compare() + non-inferiority, on simulated judges (proves the workflow runs on 0.7.0)
sim = rl.simulate_ratings("ordinal", [1, 2, 3, 4, 5], n_units=400, n_coders=4, alpha=0.72,
                          errors="near", missing=0.05, failures=0.05, random_state=7)
print("\nsimulate_ratings ->", type(sim), [k for k in dir(sim) if not k.startswith("_")][:12])
