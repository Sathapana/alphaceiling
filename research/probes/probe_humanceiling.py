import pandas as pd, numpy as np, json, time
import reliability_lab as rl

out = {}
t0 = time.time()

# ---------- A. MT-Bench human pairwise panel: unit = (question, model pair) ----------
mt = pd.read_parquet("mtbench_human.parquet")
mt["pair"] = mt.apply(lambda r: "|".join(sorted([r.model_a, r.model_b])), axis=1)
mt["unit"] = mt.question_id.astype(str) + "|" + mt.pair + "|t" + mt.turn.astype(str)
dup = mt.duplicated(["unit", "judge"]).sum()
print("duplicate (unit, coder) rows after turn split:", int(dup), "of", len(mt))
mt = mt.drop_duplicates(["unit", "judge"], keep="first")
# winner labels are positional (model_a/model_b): map to the contestant name so the same
# contestant keeps one label whatever order it was shown in
def label(r):
    if r.winner == "model_a":
        return r.model_a
    if r.winner == "model_b":
        return r.model_b
    return "tie"
mt["choice"] = mt.apply(label, axis=1)
vals = sorted(mt.choice.unique())
rf_mt = rl.RatingFrame.from_long(mt[["unit", "judge", "choice"]], unit="unit", rater="judge", value="choice")
s_mt = rl.ReliabilityStudy(rf_mt, measurement="nominal", values=vals,
                           coders=rl.CoderSpec(by="rater_id"), design="human_panel")
r_mt = s_mt.alpha()
out["mtbench"] = dict(summary=str(r_mt.summary()), n_values=len(vals), units=int(rf_mt.n_units))
print("=== MT-Bench human pairwise panel (nominal, contestants+tie) ===")
print(str(r_mt.summary())[:1400])
boot = r_mt.bootstrap(scheme="units", n_resamples=400, random_state=7)
print("\n", str(boot.summary())[:700])

# ---------- B. GoEmotions: pooled vs sliced ----------
df = pd.read_parquet("goemotions_raw.parquet")
EMO = [c for c in df.columns if c not in
       ("text", "id", "author", "subreddit", "link_id", "parent_id", "created_utc", "rater_id", "example_very_unclear")]
lab = df[EMO].to_numpy(dtype=np.int8)
n_lab = lab.sum(axis=1)
single = np.where(n_lab == 1, np.argmax(lab, axis=1), -1)
single = np.where(n_lab == 0, EMO.index("neutral"), single)
work = df.loc[single >= 0, ["id", "rater_id", "subreddit", "created_utc"]].copy()
work["value"] = [EMO[i] for i in single[single >= 0]]

def alpha_of(frame, values, label):
    rf = rl.RatingFrame.from_long(frame, unit="id", rater="rater_id", value="value")
    st = rl.ReliabilityStudy(rf, measurement="nominal", values=values,
                             coders=rl.CoderSpec(by="rater_id"), design="human_panel")
    res = st.alpha()
    e = res["as_missing"]
    return dict(alpha=round(float(e.alpha), 3), d_o=round(float(e.d_o), 3), d_e=round(float(e.d_e), 3),
                units=int(rf.n_units), coders=int(frame.rater_id.nunique()))

slices = {"pooled": work}
top = work.subreddit.value_counts().head(6).index.tolist()
for s in top:
    slices[s] = work[work.subreddit == s]
work["month"] = pd.to_datetime(work.created_utc, unit="s").dt.to_period("Q").astype(str)
quarters = sorted(work.month.unique())
for q in [quarters[0], quarters[len(quarters)//2], quarters[-1]]:
    slices[f"Q{q}"] = work[work.month == q]

out["goemotions_slices"] = {}
for name, fr in slices.items():
    out["goemotions_slices"][name] = alpha_of(fr, EMO, name)
    print(f"{name:22s}", out["goemotions_slices"][name])

print("\nruntime", round(time.time() - t0, 1), "s")
with open("probe_results_humanceiling.json", "w", encoding="utf-8") as f:
    json.dump(out, f, indent=1, ensure_ascii=False)
