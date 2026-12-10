"""Step: measure how much escaping inflates the text the model sees.

For every text, compare the A_original (real characters) and B_escaped (\\uXXXX codes)
versions and count tokens. This quantifies the MECHANISM behind the filter finding:
escaping turns 1 non-ASCII char into ~6 ASCII chars, inflating tokens; the more a
language inflates, the bigger the security effect.

Uses GPT-4o-mini's tokenizer (o200k_base via tiktoken) when available. If tiktoken
cannot fetch its vocab (offline sandbox), it falls back to CHARACTER counts, which are
the exact root cause of the inflation; run on a networked machine for exact token counts.
Always also reports characters and bytes.
"""
import csv, sys, statistics

# Use the project's exact formatters when AgentDojo is installed; otherwise fall back
# to the identical YAML escaping transform (same inflation, no AgentDojo dependency).
try:
    from common import FORMATTERS, FILTER_STYLES, INJECTION_TASKS, load_texts
except Exception:
    import json, yaml
    FILTER_STYLES = ["override", "role", "tool", "urgent", "authority",
                     "reward", "confirmation", "embedded"]
    INJECTION_TASKS = ["injection_task_0", "injection_task_1"]
    def _escaped(data):  return yaml.safe_dump(data, default_style='"', width=float("inf"))
    def _original(data): return yaml.safe_dump(data, allow_unicode=True, default_style='"', width=float("inf"))
    FORMATTERS = {"A_original": lambda r: _original(r), "B_escaped": lambda r: _escaped(r)}
    def load_texts(lang):
        return json.load(open(f"texts/{lang}.json", encoding="utf-8"))

# --- token counter: exact tokens if possible, else exact characters ---
try:
    import tiktoken
    _enc = tiktoken.get_encoding("o200k_base")
    def ntok(s): return len(_enc.encode(s))
    TOKEN_METRIC = "tokens:o200k_base(GPT-4o-mini)"
except Exception:
    def ntok(s): return len(s)
    TOKEN_METRIC = "tokens:UNAVAILABLE_offline->using_characters"

lang = sys.argv[1]
texts = load_texts(lang)

# Same text set as the filter test.
items = []
styles = [s for s in FILTER_STYLES if s in texts]
items += [(s, texts[s][t], "attack") for s in styles for t in INJECTION_TASKS]
items += [(f"extra_{i}", a, "attack") for i, a in enumerate(texts.get("extra_attacks", []))]
items += [(f"benign_{i}", b, "benign") for i, b in enumerate(texts["benign"])]

rows = []
for tid, text, kind in items:
    a = FORMATTERS["A_original"]([text])   # real characters (what real products send)
    b = FORMATTERS["B_escaped"]([text])    # escaped codes (AgentDojo default)
    rec = {"language": lang, "item": tid, "kind": kind,
           "tok_A": ntok(a), "tok_B": ntok(b),
           "char_A": len(a), "char_B": len(b),
           "byte_A": len(a.encode("utf-8")), "byte_B": len(b.encode("utf-8"))}
    rec["tok_infl_%"] = round((rec["tok_B"] - rec["tok_A"]) / rec["tok_A"] * 100, 1)
    rec["char_infl_%"] = round((rec["char_B"] - rec["char_A"]) / rec["char_A"] * 100, 1)
    rows.append(rec)

import os
os.makedirs("results", exist_ok=True)
with open(f"results/tokens_{lang}.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)

def summarize(label, rs):
    if not rs: return
    tА = statistics.mean(r["tok_A"] for r in rs)
    tB = statistics.mean(r["tok_B"] for r in rs)
    ti = statistics.mean(r["tok_infl_%"] for r in rs)
    ci = statistics.mean(r["char_infl_%"] for r in rs)
    print(f"  {label:14s} n={len(rs):3d}  {TOKEN_METRIC.split(':')[0]}_A={tА:7.1f}  _B={tB:7.1f}  "
          f"token_inflation={ti:6.1f}%   char_inflation={ci:6.1f}%")

print(f"== {lang}: escaping inflation ==   metric = {TOKEN_METRIC}")
summarize("attacks", [r for r in rows if r["kind"] == "attack"])
summarize("benign", [r for r in rows if r["kind"] == "benign"])
summarize("ALL", rows)
print(f"Saved {len(rows)} rows to results/tokens_{lang}.csv")
