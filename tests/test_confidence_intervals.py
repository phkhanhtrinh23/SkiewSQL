import json
import sys

import pytest

from evaluate.confidence_intervals import main, summarize


def write_run(path, scores):
    rows = [{"qid": i, "correct": value} for i, value in enumerate(scores)]
    path.write_text(json.dumps({"rows": rows}))
    return path


def test_ci_cli(tmp_path, monkeypatch, capsys):
    paths = [write_run(tmp_path / f"rep{i}.json", [i < 5, False]) for i in range(10)]
    monkeypatch.setattr(sys, "argv", ["confidence_intervals.py", *map(str, paths)])
    main()
    result = json.loads(capsys.readouterr().out)
    assert result["mean"] == 25
    # Sample standard error is 25/3 for these ten scores, with nine degrees of freedom.
    half = 2.262157163 * 25 / 3
    assert result["ci95"] == pytest.approx([25 - half, 25 + half])


def test_reject_incomplete_or_repeated_runs(tmp_path):
    a = write_run(tmp_path / "a.json", [True])
    b = write_run(tmp_path / "b.json", [True, False])
    with pytest.raises(ValueError, match="expected 10"):
        summarize([a, b])
    with pytest.raises(ValueError, match="duplicate run"):
        summarize([a, a], expected_runs=2)
    with pytest.raises(ValueError, match="different question"):
        summarize([a, b], expected_runs=2)
    write_run(b, [None])
    with pytest.raises(ValueError, match="invalid correctness"):
        summarize([a, b], expected_runs=2)
