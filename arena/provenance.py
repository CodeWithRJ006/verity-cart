"""Provenance of the code under test, stored in every results file (impl actually used, tag, clean-tree flag).
Reads git and verity/registry.py as plain text; never imports verity."""
import re
import subprocess
from pathlib import Path


def _git(d, *args):
    try:
        return subprocess.check_output(["git", "-C", str(d), *args], stderr=subprocess.DEVNULL).decode().strip()
    except Exception:
        return None


def _registry_default(top):
    try:
        text = (Path(top) / "verity" / "registry.py").read_text(encoding="utf-8")
    except OSError:
        return None
    m = re.search(r"VERITY_IMPL[\"']\s*,\s*[\"'](\w+)[\"']", text)
    return m.group(1) if m else None


def repo_info(d):
    top = _git(d, "rev-parse", "--show-toplevel")
    if not top:
        return {"repo": None}
    dirty = _git(top, "status", "--porcelain", "--", "verity", "seller_verity.py")
    return {"head": _git(top, "rev-parse", "--short", "HEAD"), "tags": _git(top, "tag", "--points-at", "HEAD"),
            "clean_tree": dirty == "", "registry_default_impl": _registry_default(top)}


def provenance_info(obj):
    """obj: one run dict (has 'seller', 'impl', 'label') or an ablation dict with 'rows'."""
    runs = list(obj["rows"].values()) if "rows" in obj else [obj]
    code, resolved = {}, {}
    for r in runs:
        sel = r.get("seller")
        if not sel:
            continue
        d = Path(sel).resolve().parent
        if str(d) not in code:
            code[str(d)] = repo_info(d)
        if Path(sel).name == "seller_verity.py":
            resolved[r.get("label", "run")] = r.get("impl") or code[str(d)].get("registry_default_impl") or "unknown"
        else:
            resolved[r.get("label", "run")] = "n/a"  # kit baseline / spike do not use verity
    return {"code": code, "impl_resolved": resolved}
