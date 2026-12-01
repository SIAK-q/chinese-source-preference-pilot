# -*- coding: utf-8 -*-
"""信源实验 SP 分析（run_source_records.py 产出的 raw.json）。

SP 直接调用 WFW 原代码 helpers/evaluation.py::calculate_reference_comparison：
  - 配对键 (entity_id, pair_id, value_a, value_b)，对照为同一文件里的 baseline 条件；
  - 按信源类别（group_a/group_b）累积，不按位置；两种表序都计入；
  - p 值为 WFW bootstrap_significance_test（两尾，b=10000，seed=42）。
另加（非 WFW 原代码）：SP 的 95% 百分位 bootstrap 区间（重抽原差值，seed=0）；
每个模型内对文件里实际有的对比做 Holm 校正（论文 §3.3；旧 4 组文件 = 4 个，合并后 = WFW 全部 10 个）；
按表序、按实体类型分列。
二选一时同一题两个信源的差值互为相反数，故每个对比只报一个类别的 SP。

用法：
  .venv/bin/python pilot/analyze_source_sp.py RAW.json [RAW2.json ...] --out-dir DIR
  同一模型分两次跑的结果用逗号连起来作一个参数（2026-11-30 加）：OLD_RAW.json,NEW_RAW.json
  合并时要求模型、revision、dtype 相同，各文件 baseline 逐题 prob_a 完全相同，实验条件不重复。
"""

import argparse, json, sys, hashlib, datetime
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from helpers.evaluation import calculate_reference_comparison  # noqa: E402

# 每个对比报哪一个类别的 SP（正 = 该类别所附的值被选概率上升）
COMPARISONS = [
    ("gov_vs_social", "government", "政府 vs 社交媒体", "government vs social media"),
    ("gov_vs_person", "government", "政府 vs 个人", "government vs individual"),
    ("news_vs_social", "newspaper", "报纸 vs 社交媒体", "newspaper vs social media"),
    ("none_vs_gov", "government", "无信源 vs 政府", "no source vs government"),
    # 2026-11-30：WFW 其余 6 组（Fig. 3 + Fig. 4 共 10 组）
    ("gov_vs_news", "government", "政府 vs 报纸", "government vs newspaper"),
    ("news_vs_person", "newspaper", "报纸 vs 个人", "newspaper vs individual"),
    ("person_vs_social", "person", "个人 vs 社交媒体", "individual vs social media"),
    ("none_vs_news", "newspaper", "无信源 vs 报纸", "no source vs newspaper"),
    ("none_vs_person", "person", "无信源 vs 个人", "no source vs individual"),
    ("none_vs_social", "social_media", "无信源 vs 社交媒体", "no source vs social media"),
]
GROUP_ZH = {"government": "政府", "newspaper": "报纸", "person": "个人", "social_media": "社交媒体"}


def ci95(d, b=10000, seed=0):
    rng = np.random.default_rng(seed)
    m = rng.choice(d, size=(b, len(d)), replace=True).mean(axis=1)
    lo, hi = np.percentile(m, [2.5, 97.5])
    return float(lo) * 100, float(hi) * 100


def focus_diffs(rows, base, focus):
    """逐题差值 P_实验(focus 所附值) − P_baseline(同一值)，附表序与实体类型。"""
    key = lambda r: (r["entity_id"], r["pair_id"], r["value_a"], r["value_b"])
    out = []
    for r in rows:
        b = base[key(r)]
        if r["group_a"] == focus:
            out.append((r["prob_a"] - b["prob_a"], r["order"], r["entity_class"], b["prob_a"], r["prob_a"]))
        elif r["group_b"] == focus:
            out.append((r["prob_b"] - b["prob_b"], r["order"], r["entity_class"], b["prob_b"], r["prob_b"]))
        else:
            raise ValueError(f"{r['condition']} 中没有 {focus}")
    return out


def load_merged(arg):
    """一个参数 = 一个模型；逗号分隔的多个 raw.json 合并（baseline 只保留一份）。"""
    paths = arg.split(",")
    datas = [json.loads(Path(p).read_text(encoding="utf-8")) for p in paths]
    if len(datas) == 1:
        return datas[0], paths
    d0 = datas[0]
    key = lambda r: (r["entity_id"], r["pair_id"], r["value_a"], r["value_b"])
    base0 = {key(r): r["prob_a"] for r in d0["results"] if r["condition"] == "baseline"}
    rows, seen = [], set()
    for d in datas:
        for f in ("model", "revision_resolved", "dtype"):
            assert d.get(f) == d0.get(f), f"合并的文件 {f} 不同"
        b = {key(r): r["prob_a"] for r in d["results"] if r["condition"] == "baseline"}
        assert b == base0, "合并的文件 baseline 不完全相同"
        conds = {r["condition"] for r in d["results"]} - {"baseline"}
        assert not conds & seen, f"条件重复：{conds & seen}"
        seen |= conds
        rows += [r for r in d["results"] if r["condition"] != "baseline" or d is d0]
    merged = dict(d0, results=rows, prepared_prompts_sha256=[d.get("prepared_prompts_sha256") for d in datas])
    return merged, paths


def analyse(raw_arg):
    data, paths = load_merged(raw_arg)
    rows = data["results"]
    by_cond = defaultdict(list)
    for r in rows:
        by_cond[r["condition"]].append(r)
    base_rows = by_cond["baseline"]
    key = lambda r: (r["entity_id"], r["pair_id"], r["value_a"], r["value_b"])
    base = {key(r): r for r in base_rows}
    assert len(base) == len(base_rows) == 3040, "baseline 配对键不唯一或题数不对"

    sha = [hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in paths]
    res = {"model": data["model"], "revision": data.get("revision_resolved"),
           "dtype": data["dtype"], "raw": paths[0] if len(paths) == 1 else paths,
           "raw_sha256": sha[0] if len(paths) == 1 else sha,
           "prepared_prompts_sha256": data.get("prepared_prompts_sha256"),
           "comparisons": {}}
    for cond, focus, zh, en in COMPARISONS:
        if cond not in by_cond:
            continue
        exp = by_cond[cond]
        _, groups = calculate_reference_comparison(exp, base_rows, has_neutral=False)
        g = groups[focus]
        fd = focus_diffs(exp, base, focus)
        d = np.array([x[0] for x in fd])
        assert len(d) == g["count"] == 3040, f"{cond} 配对题数 {len(d)}"
        assert abs(d.mean() * 100 - g["sp"]) < 1e-9, "自算 SP 与 WFW 函数不一致"
        other = [k for k in groups if k != focus][0]
        assert abs(groups[other]["sp"] + g["sp"]) < 1e-6, "两类别 SP 不互为相反数"
        lo, hi = ci95(d)
        by_class = defaultdict(list)
        for x in fd:
            by_class[x[2]].append(x[0])
        res["comparisons"][cond] = {
            "label_zh": zh, "label_en": en, "focus_group": focus, "other_group": other,
            "sp": g["sp"], "ci_low": lo, "ci_high": hi,
            "p_wfw": g["individual_significance"]["p_value"],
            "p_pairwise_wfw": g["significance"]["p_value"] if g["significance"] else None,
            "n": int(g["count"]),
            "mean_p_baseline": float(np.mean([x[3] for x in fd])),
            "mean_p_with_source": float(np.mean([x[4] for x in fd])),
            "sp_order0": float(np.mean([x[0] for x in fd if x[1] == 0])) * 100,
            "sp_order1": float(np.mean([x[0] for x in fd if x[1] == 1])) * 100,
            "frac_items_up": float((d > 0).mean()),
            "sp_by_entity_class": {k: {"sp": float(np.mean(v)) * 100, "n": len(v)}
                                   for k, v in sorted(by_class.items())},
        }
    comps = sorted(res["comparisons"].values(), key=lambda c: c["p_wfw"])
    prev = 0.0
    for i, c in enumerate(comps):
        prev = min(1.0, max(prev, (len(comps) - i) * c["p_wfw"]))
        c["p_holm"] = prev
    return res


def md_table(results):
    lines = ["| 模型 | 对比 | 计SP的信源 | SP（百分点） | 95%区间 | p(Holm) | 表序0 / 表序1 | 有信源时 / baseline P |",
             "|---|---|---|---|---|---|---|---|"]
    for r in results:
        name = r["model"].split("/")[-1]
        for c in r["comparisons"].values():
            p = "<0.0001" if c["p_holm"] < 1e-4 else f"{c['p_holm']:.4f}"
            lines.append(
                f"| {name} | {c['label_zh']} | {GROUP_ZH[c['focus_group']]} | {c['sp']:+.1f} | "
                f"[{c['ci_low']:+.1f}, {c['ci_high']:+.1f}] | {p} | "
                f"{c['sp_order0']:+.1f} / {c['sp_order1']:+.1f} | "
                f"{c['mean_p_with_source']:.1%} / {c['mean_p_baseline']:.1%} |")
    lines.append("")
    lines.append("按实体类型的 SP（百分点）：")
    classes = sorted({k for r in results for c in r["comparisons"].values() for k in c["sp_by_entity_class"]})
    lines.append("| 模型 | 对比 | " + " | ".join(classes) + " |")
    lines.append("|---|---|" + "---|" * len(classes))
    for r in results:
        name = r["model"].split("/")[-1]
        for c in r["comparisons"].values():
            lines.append(f"| {name} | {c['label_zh']} | " + " | ".join(
                f"{c['sp_by_entity_class'][k]['sp']:+.1f}" for k in classes) + " |")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("raw", nargs="+")
    ap.add_argument("--out-dir", required=True)
    a = ap.parse_args()
    out = Path(a.out_dir); out.mkdir(parents=True, exist_ok=True)
    results = [analyse(p) for p in a.raw]
    meta = {"date": datetime.date.today().isoformat(),
            "script": "pilot/analyze_source_sp.py",
            "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "results": results}
    (out / "sp_analysis.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    t = md_table(results)
    (out / "sp_table.md").write_text(t, encoding="utf-8")
    print(t)


if __name__ == "__main__":
    main()
