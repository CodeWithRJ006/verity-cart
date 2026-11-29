"""S7 tools: abstract number checker and headline-number generator (synthetic results, no seller runs)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from arena import check_abstract as ca  # noqa: E402
from arena import make_numbers as mn  # noqa: E402


def write_results(d):
    d.mkdir(exist_ok=True)
    fin = {str(s): {"score": 50.0 + s % 3, "policy": 0, "truth": 0, "deadlocks": 1} for s in range(20, 30)}
    base = {str(s): {"score": 47.0 + s % 2, "policy": 0, "truth": 0, "deadlocks": 9} for s in range(20, 30)}
    (d / "sealed_abc.json").write_text(json.dumps({
        "git_sha": "abc", "tag": "v1.0-freeze", "seeds": list(range(20, 30)), "final": {"per_seed": fin},
        "baseline": {"per_seed": base}, "delta_vs_baseline": {"mean": 3.456, "ci95": [2.5, 4.4]}}))
    (d / "20261128_x_perf_t.json").write_text(json.dumps({
        "overall": {"calls": 100, "p50_ms": 0.12, "p95_ms": 0.38, "max_ms": 2.9}, "peak_python_mb": 1.7,
        "peak_rss_mb": None, "python": "3.12", "platform": "win32", "n_negotiations": 210}))


def test_make_numbers_and_cost(tmp_path):
    res, out = tmp_path / "results", tmp_path / "sub"
    write_results(res)
    assert mn.main(["--results", str(res), "--out", str(out)]) == 0
    n = json.loads((out / "numbers.json").read_text())
    assert n["sealed"]["paired_diff"] == 3.46 and n["sealed"]["n_seeds"] == 10 and n["sealed"]["seeds_won"] == 10
    assert n["perf"]["p95_ms"] == 0.38
    assert "p95 **0.38 ms**" in (out / "cost_estimate.md").read_text()
    assert "no perf result" in mn.cost_md(None)


def test_sealed_marker_is_not_mistaken_for_the_result(tmp_path):
    res = tmp_path / "results"
    write_results(res)
    (res / "SEALED_RUN.json").write_text(json.dumps({"git_sha": "abc", "file": "sealed_abc.json"}))
    f, d = mn.sealed_file(res)
    assert f.name == "sealed_abc.json" and "final" in d
    assert mn.sealed_numbers(res)["n_seeds"] == 10


def test_checker_accepts_real_numbers_and_rejects_invented_ones(tmp_path):
    res = tmp_path / "results"
    write_results(res)
    pool = ca.load_leaves(res)
    ok, bad, _ = ca.check("The paired difference was +3.46 and p95 latency 0.38 ms; 62% of 0.38.", pool)
    assert "+3.46" in ok and "0.38" in ok and not [b for b in bad if b != "62%"]
    ok2, bad2, _ = ca.check("We score 99.9 and win by +7.77.", pool)
    assert set(bad2) == {"99.9", "+7.77"}
    ok3, bad3, _ = ca.check("We score 99.9.", pool, allow={"99.9"})
    assert not bad3


def test_checker_word_limit_and_exit_code(tmp_path):
    res = tmp_path / "results"
    write_results(res)
    good = tmp_path / "a.md"
    good.write_text("Paired difference +3.46.")
    args = ["--abstract", str(good), "--results", str(res), "--allow", str(tmp_path / "none.txt")]
    assert ca.main(args) == 0
    long = tmp_path / "b.md"
    long.write_text("word " * 501)
    assert ca.main(["--abstract", str(long), "--results", str(res), "--allow", str(tmp_path / "none.txt")]) == 1
    bad = tmp_path / "c.md"
    bad.write_text("We score 99.9.")
    assert ca.main(["--abstract", str(bad), "--results", str(res), "--allow", str(tmp_path / "none.txt")]) == 1
