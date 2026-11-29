"""arena/make_numbers.py - headline numbers + cost estimate generated from results/*.json (Dev3).

  python arena/make_numbers.py
Writes submission/numbers.json, submission/numbers.md and submission/cost_estimate.md.
Reads: results/sealed_*.json (arena/sealed.py), newest results/*_perf_*.json (arena/perf.py),
and the fixed ablation ladder ABLATION_FILE below. Recomputes the ladder's C-vs-A and B-vs-A
deltas/CIs and exits non-zero unless they equal the matching .md at 2 decimals.
Nothing is typed by hand: re-run after any new result. Never imports verity."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import stats  # noqa: E402  (arena/stats.py; same module the ladder used)

# The one ladder submission/abstract.md cites. A constant on purpose: a renamed result must fail
# loudly instead of silently falling back to some other ablation file.
ABLATION_FILE = "20261129_8114902_ablation_public_0-7-8-9_rows-A-B0-B-C.json"
ABLATION_ROWS = ("A", "B0", "B", "C")


def newest(results, pattern):
    files = sorted(Path(results).glob(pattern))
    return files[-1] if files else None


def mean(xs):
    return sum(xs) / len(xs)


def seed_scores(block):
    return {int(s): round(p["score"], 1) for s, p in block["per_seed"].items()}


def sealed_file(results):
    """The sealed RESULT file, chosen by content. On Windows the glob is case-insensitive, so
    sealed_*.json also matches the SEALED_RUN.json marker; only a file with final+baseline counts."""
    for f in sorted(Path(results).glob("sealed_*.json"), reverse=True):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except ValueError:
            continue
        if isinstance(d, dict) and "final" in d and "baseline" in d:
            return f, d
    return None, None


def sealed_numbers(results):
    f, d = sealed_file(results)
    if not f:
        return None
    fin, base = seed_scores(d["final"]), seed_scores(d["baseline"])
    # Means from the raw per-seed scores (the 1-decimal display values would shift them at 2 dp).
    fin_raw = [p["score"] for p in d["final"]["per_seed"].values()]
    base_raw = [p["score"] for p in d["baseline"]["per_seed"].values()]
    out = {"file": f.name, "git_sha": d.get("git_sha"), "tag": d.get("tag"), "seeds": d.get("seeds"),
           "final_per_seed": fin, "baseline_per_seed": base,
           "final_mean": round(mean(fin_raw), 2), "baseline_mean": round(mean(base_raw), 2),
           "paired_diff": round(d["delta_vs_baseline"]["mean"], 2),
           "ci95_lo": round(d["delta_vs_baseline"]["ci95"][0], 2), "ci95_hi": round(d["delta_vs_baseline"]["ci95"][1], 2),
           "seeds_won": sum(fin[s] > base[s] for s in fin if s in base), "n_seeds": len(fin)}
    for k in ("policy", "truth", "deadlocks"):
        out["final_" + k] = sum(p.get(k, 0) for p in d["final"]["per_seed"].values())
        out["baseline_" + k] = sum(p.get(k, 0) for p in d["baseline"]["per_seed"].values())
    return out


def perf_numbers(results):
    f = newest(results, "*_perf_*.json")
    if not f:
        return None
    d = json.loads(f.read_text(encoding="utf-8"))
    o = d["overall"]
    p = {"file": f.name, "calls": o["calls"], "p50_ms": o["p50_ms"], "p95_ms": o["p95_ms"], "max_ms": o["max_ms"],
         "mean_ms": o.get("mean_ms"),
         "peak_python_mb": d["peak_python_mb"], "peak_rss_mb": d.get("peak_rss_mb"),
         "platform": d.get("platform"), "n_negotiations": d["n_negotiations"]}
    if p["mean_ms"] is not None and p["n_negotiations"]:
        # Abstract's per-negotiation compute estimate; derived, never typed by hand.
        p["ms_per_negotiation"] = round(p["calls"] / p["n_negotiations"] * p["mean_ms"], 1)
    return p

def _load_ablation(results):
    f = Path(results) / ABLATION_FILE
    if not f.exists():
        raise SystemExit("missing ablation result: %s" % f)
    d = json.loads(f.read_text(encoding="utf-8"))
    missing = [r for r in ABLATION_ROWS if r not in d.get("rows", {})]
    if missing:
        raise SystemExit("ablation %s lacks rows %s" % (f.name, ",".join(missing)))
    return f, d


def ablation_numbers(results):
    f, d = _load_ablation(results)
    rows = d["rows"]
    out = {"file": f.name, "rows": {}, "vs_a": {}, "c_vs_b": {}}
    for name in ABLATION_ROWS:
        ps = rows[name]["per_seed"].values()
        out["rows"][name] = {
            "score_mean": round(mean([p["score"] for p in ps]), 2),
            "deadlocks": sum(p.get("deadlocks", 0) for p in ps),
            "policy": sum(p.get("policy", 0) for p in ps),
            "truth": sum(p.get("truth", 0) for p in ps),
        }
    # Same call the ladder used: arena/stats.py ladder_markdown passes
    # (by[base]["per_negotiation"], res["per_negotiation"]) to paired_bootstrap.
    for name in ("B0", "B", "C"):
        m, lo, hi = stats.paired_bootstrap(rows["A"]["per_negotiation"], rows[name]["per_negotiation"])
        out["vs_a"][name] = {"mean": round(m, 2), "lo": round(lo, 2), "hi": round(hi, 2)}
    a, b = rows["B"]["per_negotiation"], rows["C"]["per_negotiation"]
    keys = sorted(set(a) & set(b))
    m, lo, hi = stats.paired_bootstrap(a, b)
    out["c_vs_b"] = {"n_differing": sum(1 for k in keys if a[k] != b[k]), "n": len(keys),
                     "mean": round(m, 4), "lo": round(lo, 4), "hi": round(hi, 4)}
    return out


def ladder_deltas(md_text):
    """row name -> 'Δ vs A' cell from a stats.ladder_markdown table."""
    out = {}
    for line in md_text.splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != 11 or cells[0] == "row" or set(cells[0]) <= set("-"):
            continue                          # 11 columns = ladder table, not the per-buyer table
        out[cells[0]] = cells[3]
    return out


def selfcheck_ablation(abl, results):
    """Recomputed B/C vs A must equal the .md ladder at 2 decimals; non-zero exit otherwise."""
    md = (Path(results) / abl["file"]).with_suffix(".md")
    if not md.exists():
        raise SystemExit("self-check: missing ladder markdown %s" % md)
    got = ladder_deltas(md.read_text(encoding="utf-8"))
    for name in ("B", "C"):
        v = abl["vs_a"][name]
        want = "%+.2f [%+.2f, %+.2f]" % (v["mean"], v["lo"], v["hi"])
        if got.get(name) != want:
            raise SystemExit("self-check FAIL row %s: recomputed %s, markdown %r" % (name, want, got.get(name)))
    print("self-check OK: rows B and C vs A match %s at 2 decimals" % md.name)


def compute_cost(p):
    turns = p["calls"] / p["n_negotiations"]
    text = "%.1f seller turns on average" % turns
    if p.get("mean_ms") is not None:
        text += ", about %.1f ms of compute (turns x mean latency, estimate)" % (turns * p["mean_ms"])
    return text

def cost_md(p):
    if not p:
        return "# Cost estimate\n\n(no perf result yet: run `python arena\\perf.py --seller seller_verity.py --label frozen`)\n"
    rss = "n/a on Windows (Python-only peak reported)" if p["peak_rss_mb"] is None else "%s MB" % p["peak_rss_mb"]
    return "\n".join([
        "# Cost estimate", "",
        "- **Model / network calls at runtime: none.** The seller is a deterministic, standard-library Python class.",
        "- **Latency per turn** (`Seller.respond`, %d calls over %d negotiations against the 3 public buyers, %s): "
        "p50 **%s ms**, p95 **%s ms**, max **%s ms**." % (p["calls"], p["n_negotiations"], p["platform"], p["p50_ms"],
                                                        p["p95_ms"], p["max_ms"]),
        "- **Peak memory:** %s MB Python allocations (tracemalloc); process RSS: %s." % (p["peak_python_mb"], rss),
        "- **Per-negotiation compute cost:** %s; no GPU, no API fee." % compute_cost(p),
        "- **Hosting (estimate, not measured):** a single small CPU instance serves many concurrent negotiations; "
        "cost is dominated by the instance, not by per-request compute.", "",
        "Source: `results/%s` (generated by `arena/make_numbers.py`)." % p["file"], ""])


def numbers_md(n):
    lines = ["# Headline numbers (generated; do not edit)", ""]
    s = n.get("sealed")
    if s:
        lines += ["## SEALED run (%s, tag %s, seeds %s)" % (s["file"], s["tag"], s["seeds"]), "",
                  "- final mean score **%s** vs baseline **%s**; paired difference **%+.2f** [%+.2f, %+.2f] (95%% bootstrap CI)"
                  % (s["final_mean"], s["baseline_mean"], s["paired_diff"], s["ci95_lo"], s["ci95_hi"]),
                  "- final beat baseline on %d of %d seeds; policy violations %d, truth violations %d, deadlocks %d"
                  % (s["seeds_won"], s["n_seeds"], s["final_policy"], s["final_truth"], s["final_deadlocks"]),
                  "- per seed final: %s" % s["final_per_seed"], "- per seed baseline: %s" % s["baseline_per_seed"], ""]
    p = n.get("perf")
    if p:
        lines += ["## Performance (%s)" % p["file"], "",
                  "- p50 %s ms, p95 %s ms, max %s ms per turn; peak Python memory %s MB" % (
                      p["p50_ms"], p["p95_ms"], p["max_ms"], p["peak_python_mb"]), ""]
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--results", default=str(ROOT / "results"))
    ap.add_argument("--out", default=str(ROOT / "submission"))
    a = ap.parse_args(argv)
    n = {"sealed": sealed_numbers(a.results), "perf": perf_numbers(a.results),
         "ablation": ablation_numbers(a.results)}
    selfcheck_ablation(n["ablation"], a.results)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "numbers.json").write_text(json.dumps(n, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    (out / "numbers.md").write_text(numbers_md(n), encoding="utf-8")
    (out / "cost_estimate.md").write_text(cost_md(n["perf"]), encoding="utf-8")
    print((out / "numbers.md").read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
