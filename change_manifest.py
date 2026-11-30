#!/usr/bin/env python3
"""change_manifest.py — every machine/repo an agent touches gets a dated, honest change manifest.

"My memory says I fixed it" is not evidence. This tool appends each action to a dated
manifest file ON THE MACHINE (or beside it): what changed, where the backup is, and the
EXACT removal command. An operator can audit the trail without trusting the agent's recall.

Zero dependencies. Python 3.9+.

Usage:
    python change_manifest.py add --target BOX --action "what I did" \
        [--backup BACKUP_PATH] [--remove "exact rollback command"] [--dir DIR]
    python change_manifest.py show [--dir DIR] [--last 5]

The manifest file is named CHANGES_YYYY-MM-DD.md and is append-only by design.
"""
import argparse, datetime, pathlib, sys


def manifest_path(d: pathlib.Path) -> pathlib.Path:
    return d / f"CHANGES_{datetime.date.today().isoformat()}.md"


def cmd_add(args):
    d = pathlib.Path(args.dir or ".")
    d.mkdir(parents=True, exist_ok=True)
    mp = manifest_path(d)
    new = not mp.exists()
    ts = datetime.datetime.now().isoformat(timespec="seconds")
    with mp.open("a", encoding="utf-8") as f:
        if new:
            f.write(f"# Change manifest — {datetime.date.today().isoformat()}\n\n")
        f.write(f"## {ts} — {args.target}\n")
        f.write(f"- **action:** {args.action}\n")
        if args.backup:
            f.write(f"- **backup:** {args.backup}\n")
        if args.remove:
            f.write(f"- **removal:** `{args.remove}`\n")
        f.write("\n")
    print(f"recorded -> {mp}")


def cmd_show(args):
    d = pathlib.Path(args.dir or ".")
    files = sorted(d.glob("CHANGES_*.md"))[-args.last:]
    if not files:
        print("no manifests found here — that is itself a finding.")
        return 1
    for fpath in files:
        print(f"=== {fpath.name} ===")
        print(fpath.read_text(encoding="utf-8"))
    return 0


def main():
    ap = argparse.ArgumentParser(description="Append-only change manifests for machines agents touch.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add")
    a.add_argument("--target", required=True, help="machine / repo / service this change touched")
    a.add_argument("--action", required=True, help="plain words: what you actually did")
    a.add_argument("--backup", help="where the pre-change backup lives")
    a.add_argument("--remove", help="the EXACT command that undoes this change")
    a.add_argument("--dir", help="where to keep the manifest (default: cwd)")
    a.set_defaults(fn=cmd_add)
    s = sub.add_parser("show")
    s.add_argument("--dir", help="manifest directory (default: cwd)")
    s.add_argument("--last", type=int, default=5)
    s.set_defaults(fn=cmd_show)
    args = ap.parse_args()
    return args.fn(args) or 0


if __name__ == "__main__":
    sys.exit(main())
