"""S7 tools: abstract number checker and headline-number generator (synthetic results, no seller runs)."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from arena import check_abstract as ca  # noqa: E402
from arena import make_numbers as mn  # noqa: E402
from arena import stats  # noqa: E402


def write_results(d):
    d.mkdir(exist_ok=True)
    fin = {str(s): {"score": 50.0 + s % 3, "policy": 0, "truth": 0, "deadlocks": 1} for s in range(20, 30)}
    base = {str(s): {"score": 47.0 + s % 2, "policy": 0, "truth": 0, "deadlocks": 9} for s in range(20, 30)}
    (d / "sealed_abc.json").write_text(json.dumps({
        "git_sha": "abc", "tag": "v1.0-freeze", "seeds": list(range(20, 30)), "final": {"per_seed": fin},
        "baseline": {"per_seed": base}, "delta_vs_baseline": {"mean": 3.456, "ci95": [2.5, 4.4]}}))
    (d / "20261128_x_perf_t.json").write_text(json.dumps({
        "overall": {"calls": 100, "p50_ms": 0.12, "p95_ms": 0.38, "max_ms": 2.9, "mean_ms": 0.3},
        "peak_python_mb": 1.7, "peak_rss_mb": None, "python": "3.12", "platform": "win32",
        "n_negotiations": 210}))
    write_ablation(d)


def write_ablation(d):
    def row(base):
        pn, ps = {}, {}
        for s in (0, 7, 8, 9):
            pn["%d:a" % s], pn["%d:b" % s] = base, base + 1
            ps[str(s)] = {"score": base, "deadlocks": 2, "policy": 0, "truth": 0,
                          "deal_rate": 0.7, "value_per_negotiation": 0.5, "value_among_deals": 0.6,
                          "margin_kept": 0.6, "by_buyer": {"cooperative": base}}
        return {"per_seed": ps, "per_negotiation": pn}

    rows = {"A": row(47.0), "B0": row(47.01), "B": row(50.5), "C": row(50.72)}
    (d / mn.ABLATION_FILE).write_text(json.dumps({
        "git_sha": "abc", "label": "abl", "seeds": [0, 7, 8, 9], "buyers": "public", "rows": rows}))
    table = [(n, n, rows[n], None) for n in ("A", "B0", "B", "C")]
    (d / mn.ABLATION_FILE).with_suffix(".md").write_text(stats.ladder_markdown(table, "A"), encoding="utf-8")


def test_make_numbers_and_cost(tmp_path):
    res, out = tmp_path / "results", tmp_path / "sub"
    write_results(res)
    assert mn.main(["--results", str(res), "--out", str(out)]) == 0
    n = json.loads((out / "numbers.json").read_text())
    assert n["sealed"]["paired_diff"] == 3.46 and n["sealed"]["n_seeds"] == 10 and n["sealed"]["seeds_won"] == 10
    assert n["sealed"]["baseline_deadlocks"] == 90
    assert n["perf"]["p95_ms"] == 0.38
    assert "python" not in n["perf"]
    assert n["perf"]["ms_per_negotiation"] == round(100 / 210 * 0.3, 1)
    assert "p95 **0.38 ms**" in (out / "cost_estimate.md").read_text()
    assert "no perf result" in mn.cost_md(None)


def test_ablation_block_and_c_vs_b(tmp_path):
    res = tmp_path / "results"
    write_results(res)
    abl = mn.ablation_numbers(res)
    assert abl["rows"]["A"] == {"score_mean": 47.0, "deadlocks": 8, "policy": 0, "truth": 0}
    assert abl["rows"]["C"]["score_mean"] == 50.72
    raw = json.loads((res / mn.ABLATION_FILE).read_text())["rows"]
    want = stats.paired_bootstrap(raw["A"]["per_negotiation"], raw["C"]["per_negotiation"])
    assert (abl["vs_a"]["C"]["mean"], abl["vs_a"]["C"]["lo"], abl["vs_a"]["C"]["hi"]) == (
        round(want[0], 2), round(want[1], 2), round(want[2], 2))
    assert abl["c_vs_b"]["n"] == 8 and abl["c_vs_b"]["n_differing"] == 8


def test_make_numbers_fails_loudly_without_the_ladder(tmp_path):
    res = tmp_path / "results"
    write_results(res)
    (res / mn.ABLATION_FILE).unlink()
    with pytest.raises(SystemExit):
        mn.main(["--results", str(res), "--out", str(tmp_path / "sub")])


def test_make_numbers_selfcheck_rejects_a_ladder_that_does_not_match(tmp_path):
    res, out = tmp_path / "results", tmp_path / "sub"
    write_results(res)
    abl = mn.ablation_numbers(res)
    md = (res / mn.ABLATION_FILE).with_suffix(".md")
    text = md.read_text(encoding="utf-8")
    v = abl["vs_a"]["B"]
    want = "%+.2f [%+.2f, %+.2f]" % (v["mean"], v["lo"], v["hi"])
    assert want in text
    md.write_text(text.replace(want, "+0.00 [0.00, 0.00]"), encoding="utf-8")
    with pytest.raises(SystemExit):
        mn.main(["--results", str(res), "--out", str(out)])
    assert not (out / "numbers.json").exists()


def test_sealed_marker_is_not_mistaken_for_the_result(tmp_path):
    res = tmp_path / "results"
    write_results(res)
    (res / "SEALED_RUN.json").write_text(json.dumps({"git_sha": "abc", "file": "sealed_abc.json"}))
    f, d = mn.sealed_file(res)
    assert f.name == "sealed_abc.json" and "final" in d
    assert mn.sealed_numbers(res)["n_seeds"] == 10


def write_numbers(path):
    path.write_text(json.dumps({
        "perf": {"p50_ms": 0.3019, "peak_python_mb": 0.43, "ms_per_negotiation": 2.3,
                 "calls": 1544, "n_negotiations": 210},
        "sealed": {"paired_diff": 3.456, "baseline_deadlocks": 249},
        "ablation": {"rows": {"A": {"score_mean": 47.03}},
                     "c_vs_b": {"mean": 0.0088, "lo": 0.0, "hi": 0.0215}},
    }))


def test_checker_matches_numbers_json_leaves_only(tmp_path):
    res = tmp_path / "results"
    res.mkdir()
    # This value lives only inside a results per_negotiation field; numbers.json does not have it.
    (res / "old.json").write_text(json.dumps({"per_negotiation": {"0:neg-001": 99.91}}))
    nj = tmp_path / "numbers.json"
    write_numbers(nj)
    pool = ca.load_leaves(nj)
    ok, bad, _ = ca.check("Mean +3.46, p50 0.30 ms, 249 deadlocks, 0.02 upper.", pool)
    assert set(bad) == set()
    assert ok["+3.46"].endswith("sealed.paired_diff") and ok["249"].endswith("baseline_deadlocks")
    ok2, bad2, _ = ca.check("A stale 99.91 from per_negotiation.", pool)
    assert set(bad2) == {"99.91"} and not ok2


def test_checker_integer_tokens_need_true_integer_fields(tmp_path):
    nj = tmp_path / "numbers.json"
    nj.write_text(json.dumps({"score": 50.9, "count": 7}))
    pool = ca.load_leaves(nj)
    _, bad, _ = ca.check("We score 51.", pool)
    assert bad == ["51"]                     # 50.9 must not round up to 51
    ok, bad2, _ = ca.check("7 rounds.", pool)
    assert ok["7"].endswith("count") and not bad2


def test_allow_file_ignores_comments(tmp_path):
    allow = tmp_path / "allow.txt"
    allow.write_text("# whole-line comment\n3.9  # Python version\n\n840 # 4 seeds x 210\n")
    assert ca.load_allow(allow) == {"3.9", "840"}
    nj = tmp_path / "numbers.json"
    write_numbers(nj)
    allow2 = tmp_path / "allow2.txt"
    allow2.write_text("99.9  # not a result\n")
    ok, bad, _ = ca.check("99.9 and +3.46", ca.load_leaves(nj), ca.load_allow(allow2))
    assert "99.9" not in bad and "+3.46" in ok


def test_checker_word_limit_and_exit_code(tmp_path):
    nj = tmp_path / "numbers.json"
    write_numbers(nj)
    none = str(tmp_path / "none.txt")
    good = tmp_path / "a.md"
    good.write_text("Paired difference +3.46.")
    assert ca.main(["--abstract", str(good), "--numbers", str(nj), "--allow", none]) == 0
    long = tmp_path / "b.md"
    long.write_text("word " * 501)
    assert ca.main(["--abstract", str(long), "--numbers", str(nj), "--allow", none]) == 1
    bad = tmp_path / "c.md"
    bad.write_text("We score 99.9.")
    assert ca.main(["--abstract", str(bad), "--numbers", str(nj), "--allow", none]) == 1
