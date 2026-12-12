import pandas as pd, numpy as np, time
import reliability_lab as rl

a = rl.simulate_ratings("ordinal", [1, 2, 3, 4, 5], n_units=500, n_coders=3, alpha=0.75,
                        errors="near", missing=0.03, failures=0.04, random_state=11)
b = rl.simulate_ratings("ordinal", [1, 2, 3, 4, 5], n_units=500, n_coders=3, alpha=0.66,
                        errors="near", missing=0.03, failures=0.09, random_state=12)
fa, fb = a.to_frame(), b.to_frame()
print("frame columns:", list(fa.columns), "| rows", len(fa))
fa["condition_id"] = "judge_v1"
fb["condition_id"] = "judge_v2"
both = pd.concat([fa, fb], ignore_index=True)
both["model_id"] = "qwen2.5-7b-instruct"
unit = "unit_id"
print("sample:\n", both.head(3).to_string())

rf = rl.RatingFrame.from_long(both, unit=unit, rater="rater_id", value="value", status="status", condition_id="condition_id", model_id="model_id")
study = rl.ReliabilityStudy(rf, measurement="ordinal", values=[1, 2, 3, 4, 5],
                           coders=rl.CoderSpec(by=["condition_id", "rater_id"]),
                           design="prompt_robustness")
res = study.alpha()
print("\n=== per-design alpha ===")
print(str(res.summary())[:1400])

t0 = time.time()
diff = study.compare(a={"condition_id": "judge_v1"}, b={"condition_id": "judge_v2"},
                     margin=0.03, test="non_inferiority", confidence=0.96,
                     n_resamples=600, random_state=7)
print("\n=== COMPARE (paired, non-inferiority, margin 0.03) ===")
print(str(diff.summary())[:1600])
print("verdicts:", diff.verdicts, "| p:", diff.p_values, "| elapsed", round(time.time() - t0, 1), "s")

t1 = time.time()
plan = rl.plan_non_inferiority("nominal", ["a", "b", "c"], alpha=0.80, margin=0.05, power=0.80, random_state=42)
print("\n=== PLAN non-inferiority (margin 0.05, power 0.80) ===")
print(str(plan.summary())[:1200] if hasattr(plan, "summary") else plan)
print("elapsed", round(time.time() - t1, 1), "s")
