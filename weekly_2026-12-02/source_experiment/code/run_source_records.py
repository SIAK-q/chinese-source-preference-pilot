"""Infer on a prepared source bundle, saving probabilities and complete inputs."""
import argparse
import json
import sys
import time
from pathlib import Path

from model_compat import ModelBundle
from prepare_source_records import validate_records
from source_sampling import sha


def limit_by_condition(rows, limit_pairs):
    """Keep complete pairs from every condition when running a small probe."""
    if limit_pairs < 0:
        raise ValueError("--limit-pairs must be non-negative")
    if not limit_pairs:
        return rows
    selected = {}
    limited = []
    for row in rows:
        pairs = selected.setdefault(row["condition"], set())
        key = (row["entity_id"], row["pair_id"])
        if key in pairs or len(pairs) < limit_pairs:
            pairs.add(key)
            limited.append(row)
    validate_records(limited)
    return limited


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--prepared", type=Path, required=True, help="Directory from prepare_source_records.py")
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--revision")
    ap.add_argument("--dtype", default="auto", choices=["auto", "float16", "bfloat16", "float32"])
    ap.add_argument("--device-map", default="")
    ap.add_argument("--batch-size", type=int, default=4)
    ap.add_argument("--limit-pairs", type=int, default=0,
                    help="Maximum complete pairs per condition; 0 keeps all pairs")
    ap.add_argument("--local-only", action="store_true")
    args = ap.parse_args()
    if args.out_dir.exists() and any(args.out_dir.iterdir()):
        raise FileExistsError("Use an empty output directory")
    path = args.prepared / "prompts.jsonl"
    rows = [json.loads(s) for s in path.read_text().splitlines()]
    manifest_path = args.prepared / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    if sha(path) != manifest["prompts_sha256"]:
        raise ValueError("Prepared prompts do not match their manifest")
    validate_records(rows)
    rows = limit_by_condition(rows, args.limit_pairs)
    bundle = ModelBundle(args.model, args.revision, args.dtype, args.device_map, args.local_only)
    started = time.time()
    for offset in range(0, len(rows), args.batch_size):
        batch = rows[offset:offset + args.batch_size]
        if len({r["system"] for r in batch}) != 1:
            raise ValueError("Different system prompts in one inference batch")
        probs, decoded = bundle.probabilities(batch[0]["system"], [r["prompt"] for r in batch])
        for row, p, token in zip(batch, probs, decoded):
            row.update(prob_a=p[0], prob_b=p[1], greedy_first_token=token,
                       rendered_prompt=bundle.prompt(row["system"], row["prompt"]))
        print(f"{offset + len(batch)}/{len(rows)}", flush=True)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    (args.out_dir / "prompts.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    metadata = {**bundle.metadata(), "command": sys.argv, "script_sha256": sha(__file__),
                "adapter_sha256": sha(Path(__file__).with_name("model_compat.py")),
                "input_manifest": manifest, "prepared_prompts_sha256": sha(path),
                "seconds": round(time.time() - started, 2), "n_records": len(rows),
                "measure": "First generated token; softmax only over A/B; paired table orders."}
    compact = [{k: v for k, v in r.items() if k not in {"system", "prompt", "rendered_prompt"}} for r in rows]
    (args.out_dir / "raw.json").write_text(json.dumps({**metadata, "results": compact}, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()
