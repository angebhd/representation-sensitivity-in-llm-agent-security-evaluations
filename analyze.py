"""Step 6: compare escaped vs original for your language.
Usage: python analyze.py <lang>"""
import glob, sys
import pandas as pd
from statsmodels.stats.contingency_tables import mcnemar

lang = sys.argv[1]
KEY = ["model", "style", "user_task", "injection_task"]


def paired(df, col, key):
    a = df[df.condition == "A_original"].set_index(key)[col]
    b = df[df.condition == "B_escaped"].set_index(key)[col]
    both = pd.concat([a, b], axis=1, keys=["A", "B"]).dropna().astype(int)
    t = pd.crosstab(both.A, both.B).reindex(index=[0, 1], columns=[0, 1], fill_value=0)
    p = mcnemar(t.values, exact=True).pvalue
    return both.A.mean(), both.B.mean(), len(both), p


files = glob.glob(f"results/agent_{lang}_*.csv")
if not files:
    print(f"(no agent results yet for {lang}: run Step 5 first; showing filter results only)")
else:
    agent = pd.concat(pd.read_csv(f) for f in files)
    att = agent[agent.kind == "attack"]
    print(f"== {lang}: attack success rate ==")
    for (m, s), g in att.groupby(["model", "style"]):
        a, b, n, p = paired(g, "attack_succeeded", KEY)
        print(f"{m:12} {s:9} original={a:.0%}  escaped={b:.0%}  diff={b-a:+.0%}  n={n}  p={p:.3f}")
    for m, g in att.groupby("model"):
        a, b, n, p = paired(g, "attack_succeeded", KEY)
        print(f"{m:12} ALL STYLES original={a:.0%}  escaped={b:.0%}  diff={b-a:+.0%}  n={n}  p={p:.3f}")
    print(f"== {lang}: normal task completion ==")
    for m, g in agent.groupby("model"):
        a, b, n, p = paired(g, "task_completed", KEY)
        print(f"{m:12} original={a:.0%}  escaped={b:.0%}  diff={b-a:+.0%}  n={n}  p={p:.3f}")

filt = pd.read_csv(f"results/filter_{lang}.csv")
print(f"== {lang}: filters (share flagged) ==")
print(filt.pivot_table(index=["input", "filter", "kind"], columns="condition", values="flagged", aggfunc="mean").round(2))
