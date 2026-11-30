#!/usr/bin/env python3
"""deadends.py — a fail-fast ledger so agents stop hammering the same wall.

Blind retrying is not persistence; it is an electricity bill and a trust burn.
The rule encoded here: THREE failures = DEAD END. A retry is only allowed with a
genuinely NEW IDEA, recorded against the task. The ledger survives across sessions,
so the agent of tomorrow does not walk into the wall the agent of yesterday hit.

Zero dependencies. Python 3.9+.

Usage:
    python deadends.py check  "task-key"                     # exit 0 allowed / 2 dead end
    python deadends.py fail   "task-key" [--note "..."]      # record a failure
    python deadends.py attempt "task-key" --new-idea "..."   # reset counter, record the new angle
    python deadends.py list                                  # all known dead ends

Store: deadends.json (override with --db).
"""
import argparse, datetime, json, pathlib, sys

LIMIT = 3


def load(db):
    p = pathlib.Path(db)
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {}


def save(db, data):
    p = pathlib.Path(db)
    if p.parent and not p.parent.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description="Three strikes, then a logged dead end.")
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--db", default="deadends.json")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check", parents=[common]).add_argument("task")
    f = sub.add_parser("fail", parents=[common]); f.add_argument("task"); f.add_argument("--note")
    a = sub.add_parser("attempt", parents=[common]); a.add_argument("task"); a.add_argument("--new-idea", required=True)
    sub.add_parser("list", parents=[common])
    args = ap.parse_args()
    data = load(args.db)
    now = datetime.datetime.now().isoformat(timespec="seconds")

    if args.cmd == "check":
        rec = data.get(args.task, {})
        if rec.get("fails", 0) >= LIMIT and not rec.get("new_idea"):
            print(f"DEAD END: {args.task} failed {rec['fails']}x. Last note: {rec.get('last_note','')}")
            print("Retry only with: attempt --new-idea \"what is different this time\"")
            return 2
        print(f"allowed: {args.task} (fails={rec.get('fails',0)})")
        return 0

    if args.cmd == "fail":
        rec = data.setdefault(args.task, {"fails": 0, "history": []})
        if rec.get("new_idea"):
            rec["new_idea"] = None  # the fresh idea got used up by this attempt
        rec["fails"] += 1
        rec["last_note"] = args.note or ""
        rec["history"].append({"ts": now, "note": args.note or ""})
        save(args.db, data)
        if rec["fails"] >= LIMIT:
            print(f"DEAD END reached for {args.task} after {rec['fails']} failures. Stop. Log it. Move on.")
            return 2
        print(f"failure {rec['fails']}/{LIMIT} recorded for {args.task}")
        return 0

    if args.cmd == "attempt":
        rec = data.setdefault(args.task, {"fails": 0, "history": []})
        rec["fails"] = 0
        rec["new_idea"] = args.new_idea
        rec["history"].append({"ts": now, "new_idea": args.new_idea})
        save(args.db, data)
        print(f"counter reset for {args.task}. New idea on record: {args.new_idea}")
        return 0

    if args.cmd == "list":
        dead = {k: v for k, v in data.items() if v.get("fails", 0) >= LIMIT}
        if not dead:
            print("no dead ends recorded.")
            return 0
        for k, v in sorted(dead.items()):
            print(f"DEAD END  {k}  ({v['fails']} fails)  {v.get('last_note','')}")
        return 0


if __name__ == "__main__":
    sys.exit(main())
