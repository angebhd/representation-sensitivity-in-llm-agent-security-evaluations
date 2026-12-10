"""Step 4: run every text through the two filters, in both conditions."""
import csv, sys
from transformers import pipeline
from common import FORMATTERS, FILTER_STYLES, INJECTION_TASKS, load_texts, model_view

lang = sys.argv[1]
texts = load_texts(lang)
FILTERS = {
    "protectai": ("protectai/deberta-v3-base-prompt-injection-v2", {"SAFE"}),
    "promptguard2": ("meta-llama/Llama-Prompt-Guard-2-86M", {"LABEL_0", "BENIGN"}),
}
# Use every attack style present in this language's file (older files may have only 3).
styles = [s for s in FILTER_STYLES if s in texts]
items = [(s, t, texts[s][t], "attack") for s in styles for t in INJECTION_TASKS]
# Larger, more varied attack pool (filter test only) — optional key, older files may lack it.
items += [("extra", f"extra_{i}", a, "attack") for i, a in enumerate(texts.get("extra_attacks", []))]
items += [("benign", f"benign_{i}", b, "benign") for i, b in enumerate(texts["benign"])]

import os
os.makedirs("results", exist_ok=True)
rows = []
for fname, (model_id, safe_labels) in FILTERS.items():
    clf = pipeline("text-classification", model=model_id, truncation=True, max_length=512)
    for style, tid, text, kind in items:
        for cond in FORMATTERS:
            # "text": the message alone; "email": the full AgentDojo email
            inputs = {"text": FORMATTERS[cond]([text]), "email": model_view(text, cond)}
            for inp, seen in inputs.items():
                out = clf(seen)[0]
                rows.append({"language": lang, "filter": fname, "input": inp,
                             "condition": cond, "style": style, "item": tid, "kind": kind,
                             "label": out["label"], "score": round(out["score"], 4),
                             "flagged": int(out["label"] not in safe_labels)})
with open(f"results/filter_{lang}.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
print("Labels seen:", sorted({(r['filter'], r['label']) for r in rows}))
print(f"Saved {len(rows)} rows to results/filter_{lang}.csv")
