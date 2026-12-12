import pandas as pd, numpy as np, json, time
import reliability_lab as rl

t0 = time.time()
df = pd.read_parquet("goemotions_raw.parquet")
print("raw rows:", len(df), "columns:", list(df.columns)[:12], "...")

EMO = [c for c in df.columns if c not in
       ("text", "id", "author", "subreddit", "link_id", "parent_id", "created_utc", "rater_id", "example_very_unclear")]
print("emotion columns:", len(EMO))
lab = df[EMO].to_numpy(dtype=np.int8)
n_lab = lab.sum(axis=1)
print("ratings with 0 labels:", int((n_lab == 0).sum()), "| 1 label:", int((n_lab == 1).sum()),
      "| 2+ labels:", int((n_lab >= 2).sum()))
print("share 'example_very_unclear':", round(float(df["example_very_unclear"].mean()), 4))
print("distinct raters:", df["rater_id"].nunique(), "| distinct items:", df["id"].nunique())
print("ratings per item: mean", round(len(df) / df["id"].nunique(), 2))

# single-label codings: neutral where none, the label where exactly one, dropped where ambiguous
single = np.where(n_lab == 1, np.argmax(lab, axis=1), -1)
single = np.where(n_lab == 0, EMO.index("neutral"), single)
work = df.loc[single >= 0, ["id", "rater_id"]].copy()
work["value"] = [EMO[i] for i in single[single >= 0]]
print("codings kept for the nominal probe:", len(work), "of", len(df))

vals = [e for e in EMO]
rf = rl.RatingFrame.from_long(work, unit="id", rater="rater_id", value="value")
study = rl.ReliabilityStudy(rf, measurement="nominal", values=vals,
                            coders=rl.CoderSpec(by="rater_id"), design="human_panel")
res = study.alpha()
print("\n=== ALPHA (human panel, nominal, 28 categories) ===")
print(res.summary())

print("\n--- diagnostics keys:", list(getattr(res, "diagnostics", {}).keys()))
cs = getattr(res, "diagnostics", {}).get("category_skew")
print("--- category_skew:", cs)
print("--- to_dict keys:", list(res.to_dict().keys())[:20])

t1 = time.time()
boot = res.bootstrap(scheme="units", n_resamples=400, random_state=7)
print("\n=== UNITS BOOTSTRAP ===")
print(str(boot.summary())[:1500])
jk = res.coder_jackknife()
print("\n=== CODER JACKKNIFE (head) ===")
print(str(jk.summary())[:1500])
print("\nelapsed", round(time.time() - t1, 1), "s for intervals;", round(t1 - t0, 1), "s total")
