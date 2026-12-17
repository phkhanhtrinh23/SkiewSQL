"""Two-sided 95% Student t intervals over independent runs of one configuration."""
import argparse
import json
import math
from pathlib import Path
from statistics import mean, stdev

from scipy.stats import t


def run_score(path, metric):
    data = json.loads(path.read_text(encoding="utf-8"))
    rows = data.get("rows") if isinstance(data, dict) else None
    if not isinstance(rows, list) or not rows:
        raise ValueError(f"{path} needs a nonempty rows array")
    values = {}
    for i, row in enumerate(rows):
        if not isinstance(row, dict):
            raise ValueError(f"{path} invalid row {i}")
        qid = row.get("qid", row.get("instance_id"))
        key = (row.get("db_id", row.get("db")), qid)
        if qid in (None, "") or key in values:
            raise ValueError(f"{path} missing or duplicate question at row {i}")
        value = row.get(metric)
        if metric == "correct":
            if value not in (True, False):
                raise ValueError(f"{path} missing or invalid correctness at row {i}")
            value = 100 * int(value)
        elif type(value) not in (int, float) or not math.isfinite(value) or value < 0:
            raise ValueError(f"{path} missing or invalid {metric} at row {i}")
        values[key] = value
    return set(values), mean(values.values())


def summarize(paths, metric="correct", expected_runs=10):
    n = len(paths)
    if n < 2 or n != expected_runs:
        raise ValueError(f"expected {expected_runs} runs, got {n}. At least two runs are required")
    if len({p.resolve() for p in paths}) != n:
        raise ValueError("duplicate run path")
    questions = None
    scores = {}
    for path in paths:
        ids, score = run_score(path, metric)
        if questions is not None and ids != questions:
            raise ValueError(f"{path} has a different question set")
        questions = ids
        scores[str(path)] = score
    avg = mean(scores.values())
    sd = stdev(scores.values())
    half = float(t.ppf(0.975, n - 1)) * sd / math.sqrt(n)
    return {"metric": "EX_percent" if metric == "correct" else metric,
            "runs": n, "questions_per_run": len(questions), "run_means": scores,
            "mean": avg, "sample_sd": sd, "half_width": half, "ci95": [avg - half, avg + half]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument("--metric", choices=["correct", "tokens", "secs"], default="correct")
    parser.add_argument("--expected-runs", type=int, default=10)
    args = parser.parse_args()
    try:
        print(json.dumps(summarize(args.files, args.metric, args.expected_runs), indent=2))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
