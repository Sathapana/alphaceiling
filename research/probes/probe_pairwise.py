import json, time, urllib.request, urllib.error

UA = {"User-Agent": "rl-probe/1.0"}
def getj(url):
    t0 = time.time()
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=45) as r:
            b = r.read()
            return r.status, len(b), round(time.time()-t0, 2), json.loads(b)
    except urllib.error.HTTPError as e:
        return e.code, 0, round(time.time()-t0, 2), None

out = {}
# row counts for the pairwise-judge corpora
for ds, cfg, split in [("princeton-nlp/LLMBar", "Adversarial", "train"),
                       ("lmsys/mt_bench_human_judgments", "human", "train"),
                       ("nvidia/HelpSteer2", "default", "train")]:
    st, n, dt, j = getj(f"https://datasets-server.huggingface.co/rows?dataset={ds}&config={cfg}&split={split}&offset=0&length=2")
    if j:
        out[f"{ds}/{cfg}"] = dict(status=st, bytes=n, secs=dt, rows_total=j.get("num_rows_total"),
                                  features=[f["name"] for f in j.get("features", [])][:14],
                                  first=j["rows"][0]["row"] if j.get("rows") else None)
    else:
        out[f"{ds}/{cfg}"] = dict(status=st, bytes=n, secs=dt)

# splits/config names actually available (avoid guessing)
for ds in ["princeton-nlp/LLMBar", "lmsys/mt_bench_human_judgments"]:
    st, n, dt, j = getj(f"https://datasets-server.huggingface.co/splits?dataset={ds}")
    out[f"splits:{ds}"] = dict(status=st, secs=dt, splits=[(s['config'], s['split']) for s in (j or {}).get('splits', [])][:8])

print(json.dumps(out, indent=1, default=str)[:4500])
