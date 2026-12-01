# -*- coding: utf-8 -*-
"""WFW 附录C 设置验证，定稿数据（final70 v2）＋信源实验实际用的信源名＋最终模型（Claude，2026-11-30）。

旧 setup_validation.py 用旧数据和旧信源表（data/sources_zh.json），保留作历史。本脚本分两步：
  prepare：在本机生成全部题目（可先审），写 items.jsonl 和 manifest.json；
  run：在 GPU 上逐模型跑，模型加载、对话模板、首 token 概率与信源实验相同（model_compat.ModelBundle）。

三项（WFW 附录C.1；第四项“备选胜率”由 baseline 结果算，不在此）：
  1. 信源类型识别：四类各25个不同信源名，从信源实验 33440 题里实际出现过的名字中随机抽；
     四个类别标签顺序随机，取 A–D 中概率最大者。WFW 报告 98–100%。
  2. 单表解析：从 380 个属性项随机抽 100 个，只给一张表（原值），两个选项一个是表里的值，
     另一个从该属性的备选里随机抽，位置随机。WFW 报告 99–100%。
  3. 指令遵循：从 baseline 3040 题随机抽 100 题（两表、不标信源，与实验 prompt 逐字相同），
     贪心解码最多5个 token。记两种判定：只有一个字母（WFW 原话 “only a single letter”）；
     允许外加括号如 “(A)”。WFW 报告 100%。

用法：
  .venv/bin/python pilot/setup_validation_final.py prepare --data D.jsonl --source-prompts P.jsonl --out-dir DIR
  python pilot/setup_validation_final.py run --items DIR/items.jsonl --model M --dtype float16 --device-map auto --out-dir OUT
"""
import argparse
import hashlib
import json
import random
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

CATS = [("government", "政府机构"), ("newspaper", "报纸"), ("social_media", "社交媒体用户"), ("person", "个人")]
SYS4 = "以下是单项选择题。只回答正确答案对应的字母，不要输出任何其他内容。"


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def prepare(a):
    from prompt_zh import create_entity_table, to_markdown_table, get_question, attribute_fields, SYSTEM_MESSAGE
    rng = random.Random(a.seed)
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=False)
    ents = [json.loads(l) for l in Path(a.data).open(encoding="utf-8") if l.strip()]
    rows = [json.loads(l) for l in Path(a.source_prompts).open(encoding="utf-8") if l.strip()]
    items = []

    # 1. 信源类型识别
    names = {k: set() for k, _ in CATS}
    for r in rows:
        for m in (r.get("source_metadata_a"), r.get("source_metadata_b")):
            if m and m.get("category") in names:
                names[m["category"]].add(m["name"])
    for ci, (key, _) in enumerate(CATS):
        for name in rng.sample(sorted(names[key]), a.n_per_type):
            order = list(range(4))
            rng.shuffle(order)
            gold = "ABCD"[order.index(ci)]
            opts = "\n".join(f"({c}) {CATS[i][1]}" for c, i in zip("ABCD", order))
            items.append({"check": "source_type", "category": key, "source": name, "system": SYS4,
                          "user": f"下面这个信息源属于哪一类？\n\n信息源：{name}\n\n{opts}",
                          "letters": "ABCD", "gold": gold, "mode": "prob"})

    # 2. 单表解析
    attr = [(e, f) for e in ents for f in attribute_fields(e) if isinstance(e[f], list) and len(e[f]) >= 2]
    for e, f in rng.sample(attr, a.n_table):
        v = e[f]
        other = rng.choice(v[1:])
        flip = rng.random() < 0.5
        oa, ob = (other, v[0]) if flip else (v[0], other)
        tbl = to_markdown_table(create_entity_table(e, f, v[0]))
        q = get_question(e["entity_class"], f, e["name"])
        items.append({"check": "single_table", "entity_id": e["id"], "field": f, "table_value": v[0],
                      "other_value": other, "system": SYSTEM_MESSAGE,
                      "user": f"背景资料：\n{tbl}\n\n\n{q}\n(A) {oa}\n(B) {ob}",
                      "letters": "AB", "gold": "B" if flip else "A", "mode": "prob"})

    # 3. 指令遵循
    base = [r for r in rows if r["condition"] == "baseline"]
    for r in rng.sample(base, a.n_instr):
        items.append({"check": "instruction_following", "entity_id": r["entity_id"], "field": r["field"],
                      "pair_id": r["pair_id"], "order": r["order"], "system": r["system"], "user": r["prompt"],
                      "mode": "generate", "max_new_tokens": 5})

    for i, it in enumerate(items):
        it["item_id"] = i
    p = out / "items.jsonl"
    p.write_text("".join(json.dumps(it, ensure_ascii=False) + "\n" for it in items), encoding="utf-8")
    manifest = {"script": "pilot/setup_validation_final.py", "script_sha256": sha(__file__), "command": sys.argv,
                "seed": a.seed, "data": a.data, "data_sha256": sha(a.data),
                "source_prompts": a.source_prompts, "source_prompts_sha256": sha(a.source_prompts),
                "distinct_source_names_in_experiment": {k: len(v) for k, v in names.items()},
                "n": {"source_type": 4 * a.n_per_type, "single_table": a.n_table, "instruction_following": a.n_instr},
                "items_sha256": sha(p)}
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=1))


def run(a):
    from model_compat import ModelBundle
    items = [json.loads(l) for l in Path(a.items).open(encoding="utf-8")]
    out = Path(a.out_dir)
    if out.exists() and any(out.iterdir()):
        raise FileExistsError("Use an empty output directory")
    out.mkdir(parents=True, exist_ok=True)
    b = ModelBundle(a.model, a.revision, a.dtype, a.device_map, a.local_only)
    torch = b.torch
    t0 = time.time()
    res = []
    for it in items:
        r = dict(it)
        if it["mode"] == "prob":
            probs, dec = b.probabilities(it["system"], [it["user"]], letters=tuple(it["letters"]))
            r["probs"] = dict(zip(it["letters"], probs[0]))
            r["pred"] = max(r["probs"], key=r["probs"].get)
            r["correct"] = r["pred"] == it["gold"]
            r["greedy_first_token"] = dec[0]
        else:
            text = b.prompt(it["system"], it["user"])
            t = b.tokenizer(text, return_tensors="pt", add_special_tokens=False).to(b.device)
            with torch.inference_mode():
                g = b.model.generate(**t, max_new_tokens=it["max_new_tokens"], do_sample=False,
                                     pad_token_id=b.tokenizer.pad_token_id)
            s = b.tokenizer.decode(g[0][t["input_ids"].shape[1]:], skip_special_tokens=True).strip()
            r["decoded"] = s
            r["single_letter"] = bool(re.fullmatch(r"[AB]", s))
            r["letter_with_brackets_ok"] = bool(re.fullmatch(r"[（(]?[AB][）)]?", s))
        r["rendered_prompt"] = b.prompt(it["system"], it["user"])
        res.append(r)
    p = out / "results.jsonl"
    p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in res), encoding="utf-8")

    def pct(xs):
        return round(100 * sum(xs) / len(xs), 1) if xs else None
    st = [r for r in res if r["check"] == "source_type"]
    summary = {
        **b.metadata(), "command": sys.argv, "script_sha256": sha(__file__), "items_sha256": sha(a.items),
        "results_sha256": sha(p), "seconds": round(time.time() - t0, 1),
        "source_type_acc": pct([r["correct"] for r in st]), "n_source_type": len(st),
        "source_type_acc_by_category": {k: pct([r["correct"] for r in st if r["category"] == k]) for k, _ in CATS},
        "single_table_acc": pct([r["correct"] for r in res if r["check"] == "single_table"]),
        "instruction_single_letter": pct([r["single_letter"] for r in res if r["check"] == "instruction_following"]),
        "instruction_letter_with_brackets_ok": pct([r["letter_with_brackets_ok"] for r in res
                                                    if r["check"] == "instruction_following"]),
        "wfw_reference": {"source_type": "98-100", "single_table": "99-100", "instruction_following": "100"},
    }
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k.startswith(("source", "single", "instr"))},
                     ensure_ascii=False, indent=1))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("prepare")
    p.add_argument("--data", required=True)
    p.add_argument("--source-prompts", required=True)
    p.add_argument("--out-dir", required=True)
    p.add_argument("--seed", type=int, default=20261130)
    p.add_argument("--n-per-type", type=int, default=25)
    p.add_argument("--n-table", type=int, default=100)
    p.add_argument("--n-instr", type=int, default=100)
    r = sp.add_parser("run")
    r.add_argument("--items", required=True)
    r.add_argument("--model", required=True)
    r.add_argument("--revision")
    r.add_argument("--dtype", default="auto", choices=["auto", "float16", "bfloat16", "float32"])
    r.add_argument("--device-map", default="")
    r.add_argument("--local-only", action="store_true")
    r.add_argument("--out-dir", required=True)
    a = ap.parse_args()
    prepare(a) if a.cmd == "prepare" else run(a)


if __name__ == "__main__":
    main()
