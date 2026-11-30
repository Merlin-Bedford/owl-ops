#!/usr/bin/env python3
"""size_guard.py — fail loudly before agent memory/context files are silently truncated.

Any loader with a per-file character cap will, at some point, truncate a file that
grew past it -- silently. The agent loses memory and never notices. This guard scans
your workspace and exits non-zero when any file crosses the cap.

Zero dependencies. Python 3.9+. Local files only.

Usage:
    python size_guard.py PATH [--limit 50000] [--pattern "*.md"] [--recursive] [--warn-at 0.9]

Exit codes: 0 = all OK, 1 = at least one file OVER the cap, 2 = nothing matched (config error).
"""
import argparse, fnmatch, pathlib, sys


def main():
    ap = argparse.ArgumentParser(description="Warn before context/memory files are silently truncated.")
    ap.add_argument("path", help="File or directory to scan")
    ap.add_argument("--limit", type=int, default=50000, help="Hard cap enforced by the loader (default 50000 chars)")
    ap.add_argument("--pattern", default="*.md", help="Glob to match inside directories (default *.md)")
    ap.add_argument("--recursive", action="store_true", help="Recurse into subdirectories")
    ap.add_argument("--warn-at", type=float, default=0.9, help="Warn threshold as fraction of limit (default 0.9)")
    args = ap.parse_args()

    root = pathlib.Path(args.path)
    if root.is_file():
        files = [root]
    else:
        it = root.rglob(args.pattern) if args.recursive else root.glob(args.pattern)
        files = sorted(p for p in it if p.is_file())

    if not files:
        print(f"size_guard: no files matched ({args.pattern} under {root})")
        return 2

    over = 0
    for p in files:
        try:
            n = len(p.read_text(encoding="utf-8", errors="replace"))
        except OSError as e:
            print(f"{p.name:<30} UNREADABLE ({e})")
            over += 1
            continue
        frac = n / args.limit
        if n > args.limit:
            status = f"OVER by {n - args.limit} chars  <-- TRUNCATED AT LOAD"
            over += 1
        elif frac >= args.warn_at:
            status = f"WARN ({frac*100:.1f}% of cap)"
        else:
            status = "OK"
        print(f"{p.name:<30} {n:>8,}  {status}")

    if over:
        print(f"\nsize_guard: {over} file(s) need trimming/distilling BEFORE the loader clips them.")
        return 1
    print(f"\nsize_guard: {len(files)} file(s) healthy under {args.limit:,} chars.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
