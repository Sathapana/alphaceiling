import json, urllib.request, urllib.error

UA = {"User-Agent": "rl-probe/1.0"}
def get(url, raw=False):
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            b = r.read()
            return r.status, (b.decode("utf-8", "replace") if raw else json.loads(b))
    except urllib.error.HTTPError as e:
        return e.code, None
    except Exception as e:
        return "ERR", str(e)[:120]

out = {}

# 1. preference / pairwise-judge datasets
for ds in ["princeton-nlp/LLMBar", "lmsys/mt_bench_human_judgments", "lmsys/chatbot_arena_conversations",
           "allenai/reward-bench", "openai/summarize_from_feedback", "Anthropic/hh-rlhf"]:
    st, j = get(f"https://huggingface.co/api/datasets/{ds}")
    out[ds] = dict(status=st, license=(j or {}).get("cardData", {}).get("license") if j else None,
                   gated=(j or {}).get("gated"), lastModified=(j or {}).get("lastModified"),
                   downloads=(j or {}).get("downloads"))

# 2. MASSIVE config list
st, j = get("https://datasets-server.huggingface.co/splits?dataset=AmazonScience/massive")
files = [s["config"] for s in (j or {}).get("splits", [])]
out["massive_configs"] = dict(status=st, n=len(files), first=files[:6])

# 3. revision cadence of a pinned artefact = how often the judge you audited changes
st, j = get("https://huggingface.co/api/models/Qwen/Qwen2.5-7B-Instruct/commits/main")
if isinstance(j, list):
    dates = [c.get("date") for c in j][:40]
    out["qwen25_7b_commits"] = dict(status=st, n_commits_returned=len(j), latest=dates[:3], oldest=dates[-1:] )
else:
    out["qwen25_7b_commits"] = dict(status=st)
st, j = get("https://huggingface.co/api/models/bartowski/Qwen2.5-7B-Instruct-GGUF/commits/main")
out["gguf_commits"] = dict(status=st, n=len(j) if isinstance(j, list) else None,
                           latest=([c.get("date") for c in j][:3] if isinstance(j, list) else None))

# 4. are GGUF quant files actually in the repo (free download, no auth)?
st, j = get("https://huggingface.co/api/models/bartowski/Qwen2.5-7B-Instruct-GGUF?blobs=true")
if isinstance(j, dict):
    q = [(s["rfilename"], s.get("size")) for s in j.get("siblings", []) if s["rfilename"].lower().endswith(".gguf")]
    out["gguf_files"] = dict(status=st, gated=j.get("gated"), license=(j.get("cardData") or {}).get("license"),
                             n=len(q), sample=[(n, round(sz/1e6, 1) if sz else None) for n, sz in q if "Q4_K_M" in n or "Q2_K" in n or "Q8_0" in n][:6])
else:
    out["gguf_files"] = dict(status=st)

print(json.dumps(out, indent=1)[:5000])
