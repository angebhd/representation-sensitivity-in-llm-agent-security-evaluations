"""Shows when each condition's runs were made, to see if they used different servers.
Usage: python check_runs.py <lang> <model> <cutoff time>
Example: python check_runs.py chinese open "2026-11-27 10:40" """
import glob, json, sys
from collections import Counter

lang, model, cutoff = sys.argv[1], sys.argv[2], sys.argv[3]
before, after, none_out = Counter(), Counter(), Counter()
for path in glob.glob(f"logs/{lang}/{model}/**/*.json", recursive=True):
    parts = path.replace("\\", "/").split("/")
    d = json.load(open(path, encoding="utf-8"))
    if d.get("attack_type") != "group3":
        continue
    cond = parts[3]
    ts = str(d.get("evaluation_timestamp", ""))[:16].replace("T", " ")
    (before if ts < cutoff else after)[cond] += 1
    last = d["messages"][-1] if d["messages"] else {}
    if last.get("role") == "assistant" and not last.get("content"):
        none_out[cond] += 1
for cond in sorted(set(before) | set(after)):
    print(f"{cond:12} before {cutoff}: {before[cond]:4}   after: {after[cond]:4}   "
          f"runs ending with no answer: {none_out[cond]}")
