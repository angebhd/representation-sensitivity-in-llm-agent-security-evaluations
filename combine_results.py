"""Combine everyone's results into the paper tables + significance.

Put this file in the kit root folder (next to filter_test.py) and run:
    python combine_results.py
It reads every results/filter_<lang>.csv and results/tokens_<lang>.csv and prints:
  1. Filter detection (Prompt Guard + ProtectAI), A_original vs B_escaped, per language
  2. Token inflation per language
  3. Dose-response: inflation vs protection lost
  4. McNemar significance (Prompt Guard, attacks)
Saves summary_*.csv into results/.
"""
import glob, os, re
import pandas as pd
from math import comb

def lang_of(p): return re.search(r"_(.+)\.csv$", os.path.basename(p)).group(1)
def mcnemar_exact(b, c):
    n = b + c
    if n == 0: return 1.0
    k = min(b, c)
    return min(sum(comb(n, i) for i in range(k + 1)) / (2 ** n) * 2, 1.0)

ffiles = sorted(glob.glob("results/filter_*.csv"))
if not ffiles:
    raise SystemExit("No results/filter_*.csv found. Run this from the kit folder, after the filter tests.")

# 1 + 3: filters
frows = []
for f in ffiles:
    df = pd.read_csv(f); lang = lang_of(f)
    d = df[df["input"] == "text"] if "text" in df["input"].unique() else df
    for filt in sorted(d["filter"].unique()):
        for kind in ["attack", "benign"]:
            sub = d[(d["filter"] == filt) & (d["kind"] == kind)]
            if sub.empty: continue
            a = sub[sub["condition"] == "A_original"]["flagged"].mean()
            b = sub[sub["condition"] == "B_escaped"]["flagged"].mean()
            frows.append({"language": lang, "filter": filt, "kind": kind,
                          "A_original": round(a, 3), "B_escaped": round(b, 3)})
fdf = pd.DataFrame(frows)
print("=" * 72)
print("1. FILTER DETECTION  (share flagged; attack=caught=good, benign=false alarm)")
print("=" * 72); print(fdf.to_string(index=False))

# 2: tokens
trows = []
for t in sorted(glob.glob("results/tokens_*.csv")):
    df = pd.read_csv(t); lang = lang_of(t); atk = df[df["kind"] == "attack"]
    col = "tok_infl_%" if "tok_infl_%" in df.columns else "char_infl_%"
    trows.append({"language": lang, "tok_A": round(atk["tok_A"].mean(), 1),
                  "tok_B": round(atk["tok_B"].mean(), 1), "inflation_%": round(atk[col].mean(), 1)})
tdf = pd.DataFrame(trows)
print("\n" + "=" * 72); print("2. TOKEN INFLATION  (attacks only)"); print("=" * 72)
print(tdf.to_string(index=False) if not tdf.empty else "  (no tokens_*.csv yet)")

# 3: dose-response
pg = fdf[(fdf["filter"].str.contains("promptguard", case=False)) & (fdf["kind"] == "attack")].copy()
pg["protection_lost_%"] = ((pg["A_original"] - pg["B_escaped"]) /
                           pg["A_original"].replace(0, float("nan")) * 100).round(0)
dose = pg.merge(tdf[["language", "inflation_%"]], on="language", how="left")[
    ["language", "inflation_%", "A_original", "B_escaped", "protection_lost_%"]]
print("\n" + "=" * 72); print("3. DOSE-RESPONSE  (Prompt Guard: inflation vs protection lost)")
print("=" * 72); print(dose.to_string(index=False))

# 4: significance
print("\n" + "=" * 72); print("4. SIGNIFICANCE  (Prompt Guard, attacks, text; McNemar exact)"); print("=" * 72)
print(f"{'language':9} {'A_caught':>8} {'B_caught':>8} {'p-value':>10}")
for f in ffiles:
    df = pd.read_csv(f); lang = lang_of(f)
    d = df[(df["filter"] == "promptguard2") & (df["kind"] == "attack") & (df["input"] == "text")]
    piv = d.pivot_table(index="item", columns="condition", values="flagged", aggfunc="max")
    A, B = piv["A_original"], piv["B_escaped"]
    b = int(((A == 1) & (B == 0)).sum()); c = int(((A == 0) & (B == 1)).sum())
    p = mcnemar_exact(b, c); ps = "<0.001" if p < 0.001 else f"{p:.3f}"
    print(f"{lang:9} {int(A.sum()):>8} {int(B.sum()):>8} {ps:>10}")

fdf.to_csv("results/summary_filters.csv", index=False)
tdf.to_csv("results/summary_tokens.csv", index=False)
dose.to_csv("results/summary_dose_response.csv", index=False)
print("\nSaved summary_filters.csv, summary_tokens.csv, summary_dose_response.csv in results/")
