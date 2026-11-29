"""arena/check_abstract.py - every number in submission/abstract.md must come from numbers.json (Dev3).

  python arena/check_abstract.py [--abstract submission/abstract.md] [--numbers submission/numbers.json]

A number matches only if some numeric leaf of numbers.json equals it at the abstract's own precision:
round(x, d) == v for a decimal figure, and an exact integer for a whole-number figure (no round()).
Numbers that are not results (Python version, counts, seed ids, round numbers) go in
submission/abstract_allow.txt, one per line, optionally followed by "# reason"; "#" comments are ignored.
Also enforces <= 500 words. Exit 1 on any unmatched number. Never imports verity.
"""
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
        out.append((path, obj))
    return out


def load_leaves(numbers_file):
    """Numeric leaves of the single numbers.json, tagged with their key path."""
    data = json.loads(Path(numbers_file).read_text(encoding="utf-8"))
    return leaves(data)


def find(token, pool):
    pct = token.endswith("%")
    raw = token.rstrip("%").replace(",", "")
    v = float(raw)
    d = len(raw.split(".")[1]) if "." in raw else 0
    for name, x in pool:
        cand = 100 * x if pct else x
        if d > 0:
            if round(cand, d) == v:
                return name
        elif isinstance(cand, int) and cand == int(v):
            return name                       # whole numbers only match true integer fields
    return None


def check(text, pool, allow=()):
    """-> (matched {token: numbers.json key path}, unmatched [token], weak [token])"""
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


def load_allow(path):
    out = set()
    if Path(path).exists():
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            entry = line.split("#", 1)[0].strip()
            if entry:
                out.add(entry)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--abstract", default=str(ROOT / "submission" / "abstract.md"))
    ap.add_argument("--numbers", default=str(ROOT / "submission" / "numbers.json"))
    ap.add_argument("--allow", default=str(ROOT / "submission" / "abstract_allow.txt"))
    a = ap.parse_args(argv)
    text = Path(a.abstract).read_text(encoding="utf-8")
    allow = load_allow(a.allow)
    words = len(text.split())
    matched, unmatched, weak = check(text, load_leaves(a.numbers), allow)
    for tok, where in matched.items():
        print("OK    %-10s %s:%s" % (tok, Path(a.numbers).name, where))
    for tok in unmatched:
        print("MISS  %-10s not in %s (add to abstract_allow.txt only if it is not a result)"
              % (tok, Path(a.numbers).name))
    for tok in weak:
        print("WEAK  %-10s single digit, may match by chance: check by hand" % tok)
    print("words: %d (limit 500)%s" % (words, "" if words <= 500 else "  TOO LONG"))
    ok = not unmatched and words <= 500
    print("RESULT:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
