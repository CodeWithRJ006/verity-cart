"""arena/extract_neg.py - show one negotiation's buyer messages, seller replies and gate log lines (Dev3).

  python arena\\extract_neg.py --transcripts results\\b0_seed2_t.jsonl --log results\\b0_seed2.log --id neg-195
Transcripts come from `evaluate.py --log`; the gate log from VERITY_LOG (one JSON line per seller turn, in
negotiation order). Never imports verity."""
import argparse
import json


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--transcripts", required=True)
    ap.add_argument("--log")
    ap.add_argument("--id", required=True)
    a = ap.parse_args()
    rows = [json.loads(x) for x in open(a.transcripts, encoding="utf-8") if x.strip()]
    logs = [x.rstrip("\n") for x in open(a.log, encoding="utf-8") if x.strip()] if a.log else []
    pos = 0
    for r in rows:
        offers = [m["round"] for m in r["transcript"] if m["from"] == "seller" and m["type"] == "offer"]
        n = len(offers)                       # VERITY_LOG has one line per seller OFFER turn only
        if r["id"] == a.id:
            print("id", r["id"], "buyer", r["buyer"], "ended", r["ended"], "violations", r["violations"])
            for m in r["transcript"]:
                print("%-6s r%-2s %-9s items=%s" % (m["from"], m["round"], m["type"], json.dumps(m.get("items"))))
            seg = logs[pos:pos + n]
            print("\ngate log: %d offer turns -> lines %d-%d of %d (accept / walk_away turns are NOT logged)"
                  % (n, pos + 1, pos + n, len(logs)))
            for line in seg:
                print(line)
            got = [json.loads(x)["round"] for x in seg]
            print("alignment check:", "OK (log rounds == offer rounds %s)" % offers if got == offers
                  else "MISMATCH log rounds %s vs offer rounds %s - do not trust the log lines" % (got, offers))
            return
        pos += n
    print("id not found:", a.id)


if __name__ == "__main__":
    main()
