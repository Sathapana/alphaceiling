import json, time, urllib.request, urllib.error, sys

UA = {"User-Agent": "rl-probe/1.0 (open-data grounding)"}

def get(url, timeout=30):
    t0 = time.time()
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read()
            return r.status, len(body), round(time.time() - t0, 2), body
    except urllib.error.HTTPError as e:
        return e.code, len(e.read()), round(time.time() - t0, 2), b""
    except Exception as e:
        return "ERR", 0, round(time.time() - t0, 2), str(e).encode()[:200]

def jget(url):
    st, n, dt, body = get(url)
    try:
        return st, n, dt, json.loads(body)
    except Exception:
        return st, n, dt, None

out = {}

# --- dataset cards: licence, lastModified, sha
for ds in ["google-research-datasets/go_emotions", "nvidia/HelpSteer2", "AmazonScience/massive"]:
    st, n, dt, j = jget(f"https://huggingface.co/api/datasets/{ds}")
    if j:
        out[f"ds:{ds}"] = dict(status=st, bytes=n, secs=dt, license=(j.get("cardData") or {}).get("license"),
                               lastModified=j.get("lastModified"), sha=(j.get("sha") or "")[:12],
                               downloads=j.get("downloads"), siblings=len(j.get("siblings") or []))
    else:
        out[f"ds:{ds}"] = dict(status=st, bytes=n, secs=dt)

# --- rows endpoint: is the data actually served
st, n, dt, j = jget("https://datasets-server.huggingface.co/rows?dataset=google-research-datasets/go_emotions&config=raw&split=train&offset=0&length=3")
if j:
    feats = [f["name"] for f in j.get("features", [])]
    out["goemotions_rows"] = dict(status=st, bytes=n, secs=dt, features=feats, rows=j.get("rows"),
                                  num_rows_total=j.get("num_rows_total"))
else:
    out["goemotions_rows"] = dict(status=st, bytes=n, secs=dt)

# --- statistics: label prevalence -> quantifies category skew
for ds, cfg, split in [("google-research-datasets/go_emotions", "simplified", "train"),
                       ("nvidia/HelpSteer2", "default", "train")]:
    st, n, dt, j = jget(f"https://datasets-server.huggingface.co/statistics?dataset={ds}&config={cfg}&split={split}")
    if j:
        cols = {}
        for c in j.get("statistics", []):
            name = c.get("column_name")
            if name in ("labels", "helpfulness", "correctness", "coherence", "complexity", "verbosity", "text", "id", "prompt", "response"):
                freq = c.get("column_statistics", {}).get("freq") if isinstance(c.get("column_statistics"), dict) else None
                cols[name] = c.get("column_statistics")
        out[f"stats:{ds}"] = dict(status=st, bytes=n, secs=dt, num_examples=j.get("num_examples"), cols=cols)
    else:
        out[f"stats:{ds}"] = dict(status=st, bytes=n, secs=dt)

# --- model metadata: licence + sha + revision cadence
for m in ["Qwen/Qwen2.5-7B-Instruct", "meta-llama/Llama-3.1-8B-Instruct"]:
    st, n, dt, j = jget(f"https://huggingface.co/api/models/{m}")
    if j:
        out[f"model:{m}"] = dict(status=st, bytes=n, secs=dt, license=(j.get("cardData") or {}).get("license"),
                                 gated=j.get("gated"), lastModified=j.get("lastModified"), sha=(j.get("sha") or "")[:12],
                                 downloads=j.get("downloads"))
    else:
        out[f"model:{m}"] = dict(status=st, bytes=n, secs=dt)

print(json.dumps(out, indent=1, default=str)[:6000])
