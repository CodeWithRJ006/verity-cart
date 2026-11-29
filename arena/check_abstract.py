"""arena/check_abstract.py - every number in submission/abstract.md must come from a results file (Dev3).

  python arena/check_abstract.py [--abstract submission/abstract.md] [--results results]

A number matches if some numeric leaf of any results/*.json equals it at the abstract's own precision
(round(x, d) == v; or x*100 for a '%' figure). Numbers that are not results (limits, counts, seed ids) go in
submission/abstract_allow.txt, one per line. Also enforces <= 500 words. Exit 1 on any unmatched number.
Never imports verity."""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NUM = re.compile(r"(?<![\w.])[-+]?\d[\d,]*(?:\.\d+)?%?")


def leaves(obj, path="", out=None):
    out = [] if out is None else out
    if isinstance(obj, dict):
        for k, v in obj.items():
            leaves(v, "%s.%s" % (path, k) if path else str(k), out)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            leaves(v, "%s[%d]" % (path, i), out)
    elif isinstance(obj, (int, float)) and not isinstance(obj, bool):
        out.append((path, float(obj)))
    return out


def load_leaves(results_dir, extra=()):
    allv = []
    for f in sorted(list(Path(results_dir).glob("*.json")) + [Path(x) for x in extra if Path(x).exists()]):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except ValueError:
            continue
        allv += [(f.name + ":" + p, x) for p, x in leaves(data)]
    return allv


def find(token, pool):
    pct = token.endswith("%")
    raw = token.rstrip("%").replace(",", "")
    v = float(raw)
    d = len(raw.split(".")[1]) if "." in raw else 0
    for name, x in pool:
        if round(x, d) == v or (pct and round(100 * x, d) == v) or (not pct and d == 0 and round(x) == v):
            return name
    return None


def check(text, pool, allow=()):
    """-> (matched {token: where}, unmatched [token], weak [token])"""
    matched, unmatched, weak = {}, [], []
    for tok in dict.fromkeys(NUM.findall(text)):
        if tok.replace(",", "") in allow or tok in allow:
            continue
        where = find(tok, pool)
        if where is None:
            unmatched.append(tok)
        else:
            matched[tok] = where
            if "." not in tok and len(tok.strip("+-%")) <= 1:
                weak.append(tok)                         # single digit: could match by chance
    return matched, unmatched, weak


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--abstract", default=str(ROOT / "submission" / "abstract.md"))
    ap.add_argument("--results", default=str(ROOT / "results"))
    ap.add_argument("--allow", default=str(ROOT / "submission" / "abstract_allow.txt"))
    a = ap.parse_args(argv)
    text = Path(a.abstract).read_text(encoding="utf-8")
    allow = set()
    if Path(a.allow).exists():
        allow = {x.strip() for x in Path(a.allow).read_text(encoding="utf-8").splitlines() if x.strip()}
    words = len(text.split())
    matched, unmatched, weak = check(text, load_leaves(a.results, [ROOT / "submission" / "numbers.json"]), allow)
    for tok, where in matched.items():
        print("OK    %-10s %s" % (tok, where))
    for tok in unmatched:
        print("MISS  %-10s not found in any results/*.json (add to abstract_allow.txt only if it is not a result)" % tok)
    for tok in weak:
        print("WEAK  %-10s single digit, may match by chance: check by hand" % tok)
    print("words: %d (limit 500)%s" % (words, "" if words <= 500 else "  TOO LONG"))
    ok = not unmatched and words <= 500
    print("RESULT:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
