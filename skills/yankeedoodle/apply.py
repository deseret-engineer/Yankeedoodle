#!/usr/bin/env python3
"""Apply chosen hits from `scan.py --json` to the files.

Usage:
  scan.py REPO --json > hits.json
  apply.py hits.json [--only IDS] [--skip IDS] [--kind KINDS]
                     [--allow-identifiers] [--dry-run]

A rename of one internal name, after refs.py says it's safe:
  scan.py REPO --json --token old_name > t.json
  apply.py t.json --kind all --allow-identifiers

IDS are hit ids from the scan, like "3,7,12-40". By default only hits in
prose, comments and docstrings are applied, and never hits inside a
multi-part name (like initialiseColour): those are code changes, which need
refs.py and a decision first. --kind widens the kinds (e.g. --kind
prose,comment,docstring,string); --allow-identifiers lets identifier hits
through (one --only list per rename, after checking refs.py).

Each hit is checked before it is applied: if the word is no longer at that
line and column (the file changed since the scan), the hit is skipped and
reported; rescan and try again. Line endings and encoding are preserved.
Files that aren't valid UTF-8 are skipped.

Exit code: 0 if every selected hit was applied (or would be, with
--dry-run), 1 if any was skipped as stale, 2 on bad usage.
"""
import argparse
import difflib
import json
import os
import sys
from collections import defaultdict

SAFE_KINDS = {"prose", "comment", "docstring"}


def parse_ids(spec):
    ids = set()
    for part in (spec or "").replace(" ", "").split(","):
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            ids.update(range(int(a), int(b) + 1))
        else:
            ids.add(int(part))
    return ids


def main():
    ap = argparse.ArgumentParser(description="Apply chosen hits from scan.py --json.")
    ap.add_argument("hits", help="JSON file from scan.py --json, or - for stdin")
    ap.add_argument("--only", metavar="IDS", help="apply only these ids")
    ap.add_argument("--skip", metavar="IDS", help="never apply these ids")
    ap.add_argument("--kind", metavar="KINDS",
                    help="kinds allowed, or 'all' (default: prose,comment,docstring)")
    ap.add_argument("--allow-identifiers", action="store_true",
                    help="also apply hits inside multi-part names")
    ap.add_argument("--dry-run", action="store_true",
                    help="print the diff instead of writing files")
    a = ap.parse_args()

    try:
        fh = sys.stdin if a.hits == "-" else open(a.hits, encoding="utf-8")
        data = json.load(fh)
        root, hits = data["root"], data["hits"]
        only, skip = parse_ids(a.only), parse_ids(a.skip)
    except (OSError, ValueError, KeyError, TypeError) as e:
        ap.error(f"can't read hits: {e} (expected the output of scan.py --json)")
    kinds = {k.strip() for k in a.kind.split(",")} if a.kind else SAFE_KINDS
    if "all" in kinds:
        kinds = {h["kind"] for h in hits}

    chosen, refused_kind, refused_ident = [], [], []
    for h in hits:
        if (only and h["id"] not in only) or h["id"] in skip:
            continue
        if h["kind"] not in kinds:
            refused_kind.append(h)
        elif h["identifier"] and not a.allow_identifiers:
            refused_ident.append(h)
        else:
            chosen.append(h)

    by_file = defaultdict(list)
    for h in chosen:
        by_file[h["file"]].append(h)

    applied, stale, bad_files = 0, [], []
    for rel, hs in sorted(by_file.items()):
        path = os.path.join(root, rel)
        try:
            with open(path, "rb") as f:
                old = f.read().decode("utf-8")
        except (OSError, UnicodeDecodeError) as e:
            bad_files.append(f"{rel}: {e.__class__.__name__}")
            stale += hs
            continue
        lines = old.split("\n")
        for h in sorted(hs, key=lambda h: (h["line"], h["col"]), reverse=True):
            i, c = h["line"] - 1, h["col"] - 1
            if i >= len(lines) or lines[i][c:c + len(h["british"])] != h["british"]:
                stale.append(h)
                continue
            l = lines[i]
            lines[i] = l[:c] + h["american"] + l[c + len(h["british"]):]
            applied += 1
        new = "\n".join(lines)
        if new == old:
            continue
        if a.dry_run:
            sys.stdout.writelines(difflib.unified_diff(
                old.splitlines(True), new.splitlines(True), "a/" + rel, "b/" + rel))
        else:
            with open(path, "wb") as f:
                f.write(new.encode("utf-8"))

    verb = "Would apply" if a.dry_run else "Applied"
    print(f"{verb} {applied} of {len(chosen)} selected hits in "
          f"{len(by_file) - len(bad_files)} files.", file=sys.stderr)
    if refused_kind:
        ks = sorted({h["kind"] for h in refused_kind})
        print(f"Not applied: {len(refused_kind)} hits of kind {', '.join(ks)} "
              f"(add them with --kind after checking them).", file=sys.stderr)
    if refused_ident:
        print(f"Not applied: {len(refused_ident)} hits inside identifiers, e.g. "
              f"{refused_ident[0]['token']} (code renames: check with refs.py, "
              f"then use --allow-identifiers).", file=sys.stderr)
    for b in bad_files:
        print(f"Skipped file {b}.", file=sys.stderr)
    if stale:
        print(f"Skipped {len(stale)} stale hits (the file changed since the scan; "
              f"rescan): " + ", ".join(f"#{h['id']}" for h in stale[:20]), file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
