"""Run-to-run variation of the model arms (not part of the preregistered run).

Repeats the exact prompt of score.py k times per string and reports, per
repeat, accuracy and agreement with the cached single run.
Usage (from src/):
    python variance.py comm 5 --subset hard     # Sonnet 5 via CLI, HARD strings
    python variance.py local 3 --subset all     # Qwen via Ollama, all 300
Writes ../outputs/variance_<method>.jsonl (resume-safe) and prints a summary.
Sonnet has no temperature/seed control through the CLI, so variation there
is the interface's default sampling; Qwen runs greedy, so it should agree
with itself unless the serving stack is nondeterministic.
"""
import json
import os
import subprocess
import sys

import numpy as np

from common import generate
from common_coding import CHAPTERS, parse_chapter
from score import SYSTEM, USER

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "outputs")
NAME = {"local": "M_local_qwen14b", "comm": "M_comm_sonnet5"}


def call_cli(prompt, system, model="claude-sonnet-5", timeout=180, tries=2):
    """Same command as common.generate_cli, but stdin closed (the CLI can sit
    waiting on an inherited console stdin), a longer timeout and one retry.
    Returns None if every try times out; the item is then left for a rerun."""
    cmd = ["claude", "-p", "--model", model, "--allowedTools", "",
           "--append-system-prompt", system, prompt]
    for k in range(tries):
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                               stdin=subprocess.DEVNULL, encoding="utf-8", errors="replace")
            if r.returncode != 0 and not r.stdout.strip():
                print(f"  CLI exit {r.returncode}: {r.stderr.strip()[:200]}", flush=True)
            return (r.stdout or "").strip()
        except subprocess.TimeoutExpired:
            print(f"  timeout after {timeout}s (try {k + 1}/{tries})", flush=True)
    return None


def main(method, k, subset):
    test = json.load(open(os.path.join(ROOT, "data/derived/test.json")))
    sim = np.array(json.load(open(os.path.join(OUT, "test_dictsim.json"))))
    idx = np.where(sim < 0.5)[0] if subset == "hard" else np.arange(len(test))
    cached = json.load(open(os.path.join(OUT, f"pred_{NAME[method]}.json")))["pred"]
    path = os.path.join(OUT, f"variance_{method}.jsonl")
    done = set()
    if os.path.exists(path):
        for line in open(path):
            r = json.loads(line)
            done.add((r["i"], r["rep"]))
    cats = ", ".join(CHAPTERS)
    with open(path, "a") as f:
        for rep in range(k):
            for i in idx:
                i = int(i)
                if (i, rep) in done:
                    continue
                prompt = USER.format(s=test[i]["string"], cats=cats)
                if method == "local":
                    out = generate(SYSTEM + "\n\n" + prompt, num_predict=12)
                else:
                    out = call_cli(prompt, SYSTEM)
                    if out is None:
                        continue
                if parse_chapter(out) is None:
                    print(f"  rep {rep} item {i}: not a chapter, not saved: {out.strip()[:60]!r}", flush=True)
                    continue
                f.write(json.dumps({"i": i, "rep": rep, "raw": out.strip()[:40],
                                    "pred": parse_chapter(out) or "Ill-defined"}) + "\n")
                f.flush()
                print(f"rep {rep} item {i}: {out.strip()[:30]!r}", flush=True)
    runs = {}
    for line in open(path):
        r = json.loads(line)
        if r["i"] in set(idx.tolist()):
            runs.setdefault(r["rep"], {})[r["i"]] = r["pred"]
    gold = {int(i): test[int(i)]["chapter"] for i in idx}
    accs = []
    for rep, pr in sorted(runs.items()):
        a = np.mean([pr[i] == gold[i] for i in pr])
        agree = np.mean([pr[i] == cached[i] for i in pr])
        accs.append(a)
        print(f"rep {rep}: n={len(pr)} acc {a:.3f} agreement with cached run {agree:.3f}")
    cached_acc = np.mean([cached[i] == gold[i] for i in gold])
    print(f"cached run acc {cached_acc:.3f}; repeats mean {np.mean(accs):.3f} sd {np.std(accs, ddof=1) if len(accs) > 1 else 0:.3f}")


if __name__ == "__main__":
    m = sys.argv[1] if len(sys.argv) > 1 else "comm"
    k = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    sub = sys.argv[sys.argv.index("--subset") + 1] if "--subset" in sys.argv else "hard"
    main(m, k, sub)
