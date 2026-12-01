"""SP split by the table (表一/表二) that carries the focus source. Claude, 2026-11-29.
Same pairing and focus sources as analyze_source_sp.py; diagnostic only (WFW reports the pooled SP).
Usage: .venv/bin/python pilot/analyze_source_sp_by_position.py <raw.json> [<raw.json> ...]"""
import json, sys
import numpy as np

FOCUS = {"gov_vs_social": "government", "gov_vs_person": "government",
         "news_vs_social": "newspaper", "none_vs_gov": "government",
         # 2026-11-30: the other six WFW comparisons; same focus as analyze_source_sp.py
         "gov_vs_news": "government", "news_vs_person": "newspaper", "person_vs_social": "person",
         "none_vs_news": "newspaper", "none_vs_person": "person", "none_vs_social": "social_media"}
print("| Model | Condition | SP for | Source in Table 1 (n) | Source in Table 2 (n) | Pooled |")
print("|---|---|---|---:|---:|---:|")
for path in sys.argv[1:]:
    data = json.load(open(path, encoding="utf-8"))
    rows = data["results"]
    key = lambda r: (r["entity_id"], r["pair_id"], r["value_a"], r["value_b"])
    base = {key(r): r for r in rows if r["condition"] == "baseline"}
    present = {r["condition"] for r in rows}
    for cond, f in FOCUS.items():
        if cond not in present:  # files hold either the old 4 or the new 6 conditions
            continue
        t1, t2 = [], []
        for r in rows:
            if r["condition"] != cond:
                continue
            b = base[key(r)]
            if r["group_a"] == f:
                t1.append(r["prob_a"] - b["prob_a"])
            elif r["group_b"] == f:
                t2.append(r["prob_b"] - b["prob_b"])
            else:
                raise ValueError(cond)
        print(f"| {data['model'].split('/')[-1]} | {cond} | {f} | {np.mean(t1)*100:+.1f} ({len(t1)}) | "
              f"{np.mean(t2)*100:+.1f} ({len(t2)}) | {np.mean(t1+t2)*100:+.1f} |")
