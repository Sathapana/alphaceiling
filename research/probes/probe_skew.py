import json, math, urllib.request, urllib.error

UA = {"User-Agent": "rl-probe/1.0"}
def getj(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())

def entropy_stats(counts):
    """Normalised Shannon entropy + effective number of values, as reliability-lab's category_skew reports."""
    n = sum(counts)
    ps = [c / n for c in counts if c > 0]
    H = -sum(p * math.log(p) for p in ps)
    Hmax = math.log(len(ps)) if len(ps) > 1 else 1.0
    return dict(k=len(ps), n=n, H_norm=round(H / Hmax, 3), effective_N=round(math.exp(H), 2),
                top_share=round(max(ps), 3))

out = {}

# GoEmotions raw: 28 binary emotion columns over 211,225 rating rows -> label prevalence + item flags
st = getj("https://datasets-server.huggingface.co/statistics?dataset=google-research-datasets/go_emotions&config=raw&split=train")
emo = {}
flags = {}
n_rows = st["num_examples"]
for c in st["statistics"]:
    name, cs = c["column_name"], c["column_statistics"]
    if cs.get("mean") is not None and name not in ("text", "id", "author", "subreddit", "link_id", "parent_id", "created_utc", "rater_id"):
        if name == "example_very_unclear":
            flags[name] = round(cs["mean"], 4)
        else:
            emo[name] = round(cs["mean"] * n_rows)  # count of 1s
out["goemotions_raw"] = dict(rows=n_rows, emotion_counts=dict(sorted(emo.items(), key=lambda x: -x[1])),
                             very_unclear_share=flags.get("example_very_unclear"))

# per-rating dominance: for each rating row, is any label 1? how often exactly one?
# 'neutral' count tells us how dominant the neutral class is among positive labels
tot = sum(emo.values())
out["goemotions_raw"]["label_instances"] = tot
out["goemotions_raw"]["ratings_with_any_label"] = None  # needs row-level pass; skipped on purpose
prevs = [v / n_rows for v in emo.values() if v > 0]
out["goemotions_raw"]["prevalence_over_ratings"] = entropy_stats([v for v in emo.values() if v > 0])
out["goemotions_raw"]["rarest_emotion_share"] = round(min(prevs), 5)

# HelpSteer2: every 0-4 attribute -> skew per attribute
st2 = getj("https://datasets-server.huggingface.co/statistics?dataset=nvidia/HelpSteer2&config=default&split=train")
hs = {}
for c in st2["statistics"]:
    name, cs = c["column_name"], c["column_statistics"]
    if name in ("helpfulness", "correctness", "coherence", "complexity", "verbosity"):
        h = cs["histogram"]["hist"]; edges = cs["histogram"]["bin_edges"]
        # integer bins: value v occupies [v, v+1)
        hs[name] = dict(counts=h, skew=entropy_stats(h), mode_share=round(max(h) / sum(h), 3))
out["helpsteer2"] = dict(rows=st2["num_examples"], attributes=hs)

# MASSIVE: intent label skew in en + fr (the multilingual trap)
for loc in ("en", "fr-FR"):
    try:
        s = getj(f"https://datasets-server.huggingface.co/statistics?dataset=AmazonScience/massive&config={loc}&split=train")
        for c in s["statistics"]:
            if c["column_name"] == "intent":
                fr = c["column_statistics"].get("freq", {})
                out[f"massive_{loc}"] = dict(rows=s["num_examples"], n_intents=len(fr),
                                             skew=entropy_stats(list(fr.values())),
                                             top=[kv for kv in sorted(fr.items(), key=lambda x: -x[1])[:3]])
    except Exception as e:
        out[f"massive_{loc}"] = f"ERR {e}"

print(json.dumps(out, indent=1, default=str)[:5500])
