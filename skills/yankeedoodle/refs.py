#!/usr/bin/env python3
"""Show where names are used, and what could make renaming them risky.

Usage: refs.py REPO NAME [NAME ...] [--json]

For each NAME (a variable, function, class, key, ...) it lists every
whole-name use in the repo with the kind of text it's in (code, string,
comment, docs, data, ...), then the risk signals it found and a verdict:

  EXTERNAL  used in code but not defined in this repo: probably the language,
            its standard library or a dependency (e.g. CancelledError).
            Leave it.
  INTERNAL  defined here and used only in code, comments and tests, with no
            risk signals. Safe to rename everywhere at once.
  REVIEW    something outside plain code may depend on the name: it's
            exported, documented, in a manifest, built at runtime, or used as
            a string or data key (config keys usually have no definition, so
            they land here too). Read the signals before deciding.
  NOT FOUND the name doesn't appear in the repo (check the spelling).

The signals are heuristics: they find likely trouble, not proof. A clean
INTERNAL can still be wrong (e.g. a name built at runtime in a way this
tool can't see), so run the tests after renaming.
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scan as S  # noqa: E402

MANIFESTS = {"pyproject.toml", "setup.cfg", "setup.py", "package.json",
             "cargo.toml", "go.mod", "composer.json", "pom.xml",
             "build.gradle", "build.gradle.kts", "mix.exs", "pubspec.yaml"}
TEST_PATH = re.compile(r"(^|/)(tests?|spec|specs|__tests__|testing)(/|$)|"
                       r"(^|/)test_[^/]*$|_test\.\w+$|\.(test|spec)\.\w+$", re.I)
DOCS_PATH = re.compile(r"(^|/)(docs?|documentation|site)(/|$)", re.I)
DB_PATH = re.compile(r"(^|/)(migrations?|alembic|db|schema)(/|$)|\.sql$|"
                     r"(^|/)schema\.\w+$", re.I)
DYNAMIC = re.compile(r"""^\s*(?:\{|\$\{|%\(?|\+|['"]\s*\+|['"]\s*\.\.|\.format)""")


def defn_patterns(name):
    n = re.escape(name)
    return [
        re.compile(rf"\b(?:def|defp|defmodule|class|function|func|fn|const|let|var|val|"
                   rf"type|interface|struct|enum|trait|module|macro|sub|typedef|"
                   rf"alias|record|object|protocol|extension)\s+(?:[\w.]+\.)?{n}\b"),
        re.compile(rf"#\s*define\s+{n}\b"),
        re.compile(rf"\bfunc\s+\([^)]*\)\s*{n}\b"),                  # Go methods
        re.compile(rf"^\s*(?:export\s+)?(?:(?:pub|public|private|protected|static|"
                   rf"final|readonly|async|override)\s+)*(?:self\.|this\.)?{n}\s*"
                   rf"(?::[^=\n]*)?=(?!=)"),                           # assignment
        re.compile(rf"^\s*(?:(?:public|private|protected|static|async|get|set)\s+)*"
                   rf"{n}\s*\([^)]*\)\s*(?::[^{{]*)?\{{"),              # JS/TS methods
        re.compile(rf"^\s*[\w<>\[\]*&:, ]+\s[*&]?{n}\s*\([^;]*\)\s*\{{?\s*$"),  # C-like
        re.compile(rf"^\s*{n}\s*[:=]"),                               # keys/fields
    ]


def export_patterns(name):
    n = re.escape(name)
    return [
        ("Python __all__", re.compile(rf"__all__\s*[+]?=.*['\"]{n}['\"]")),
        ("JS/TS export", re.compile(rf"\bexport\s+(?:default\s+)?(?:async\s+)?"
                                    rf"(?:function\*?|class|const|let|var|interface|type|enum)\s+{n}\b")),
        ("JS/TS export", re.compile(rf"\bexport\s*\{{[^}}]*\b{n}\b")),
        ("CommonJS export", re.compile(rf"\b(?:module\.)?exports\.{n}\b|module\.exports\s*=.*\b{n}\b")),
        ("Rust pub", re.compile(rf"\bpub(?:\([^)]*\))?\s+(?:async\s+)?(?:fn|struct|enum|trait|const|"
                                rf"static|type|mod|union)\s+{n}\b")),
        ("public", re.compile(rf"\bpublic\s+(?:[\w<>\[\],]+\s+)*{n}\b")),
    ]


def published(root):
    """Name of the published package, if the repo looks like one."""
    def read(p):
        t = S.read_text(os.path.join(root, p))
        return t or ""
    t = read("pyproject.toml")
    m = re.search(r"(?ms)^\[project\].*?^name\s*=\s*['\"]([^'\"]+)", t) or \
        re.search(r"(?ms)^\[tool\.poetry\].*?^name\s*=\s*['\"]([^'\"]+)", t)
    if m and "Private :: Do Not Upload" not in t:
        return f"{m.group(1)} (pyproject.toml)"
    t = read("package.json")
    if t:
        try:
            j = json.loads(t)
            if j.get("name") and not j.get("private"):
                return f"{j['name']} (package.json)"
        except ValueError:
            pass
    t = read("Cargo.toml")
    m = re.search(r"(?ms)^\[package\].*?^name\s*=\s*['\"]([^'\"]+)", t)
    if m and not re.search(r"(?m)^publish\s*=\s*false", t):
        return f"{m.group(1)} (Cargo.toml)"
    if os.path.exists(os.path.join(root, "setup.py")):
        return "setup.py"
    return None


def prefixes(name):
    """Leading parts of a name a program might build it from, e.g.
    serialise_order -> ["serialise_"], onColourChange -> ["onColour"]."""
    out = []
    for m in re.finditer(r"[_\-]|(?<=[a-z0-9])(?=[A-Z])", name):
        p = name[:m.end()] if m.group() else name[:m.start()]
        if len(p.strip("_-")) >= 4 and p != name:
            out.append(p)
    return out


def analyze(root, names):
    pub = published(root)
    found = {n: {"uses": [], "defs": [], "exports": [], "dynamic": []} for n in names}
    whole = {n: re.compile(rf"(?<![A-Za-z0-9_]){re.escape(n)}(?![A-Za-z0-9_])") for n in names}
    defs = {n: defn_patterns(n) for n in names}
    exps = {n: export_patterns(n) for n in names}
    pres = {n: prefixes(n) for n in names}
    for rel, path, lines in S.iter_files(root):
        cl = S.Classifier(rel, lines[0] if lines else "")
        low = rel.lower()
        base = low.rsplit("/", 1)[-1]
        for ln, line in enumerate(lines, 1):
            kinds = cl.feed(line)
            for n in names:
                if n not in line and not any(p in line for p in pres[n]):
                    continue
                where = f"{rel}:{ln}"
                for m in whole[n].finditer(line):
                    kind = kinds[m.start()] if kinds else "text"
                    if TEST_PATH.search(low):
                        area = "tests"
                    elif base in MANIFESTS:
                        area = "manifest"
                    elif DB_PATH.search(low):
                        area = "database"
                    elif DOCS_PATH.search(low) or kind in ("prose", "md-code"):
                        area = "docs"
                    else:
                        area = "source"
                    found[n]["uses"].append({"where": where, "kind": kind, "area": area,
                                             "line": line.strip()[:160]})
                if kinds and n in line and kinds[line.index(n)] == "code":
                    if any(p.search(line) for p in defs[n]):
                        found[n]["defs"].append(where)
                for label, p in exps[n]:
                    if p.search(line):
                        found[n]["exports"].append(f"{label} at {where}")
                        found[n].setdefault("export_lines", set()).add(where)
                for p in pres[n]:
                    for m in re.finditer(re.escape(p), line):
                        if line.startswith(n, m.start()):
                            continue
                        if DYNAMIC.match(line[m.end():]) or (
                                kinds and kinds[m.start()] in ("string", "data", "markup")):
                            found[n]["dynamic"].append(f"{where}: {line.strip()[:120]}")
    report = []
    for n in names:
        f = found[n]
        risks = []
        if f["exports"]:
            risks.append("exported: " + "; ".join(sorted(set(f["exports"]))[:5]))
        for area, why in [("manifest", "named in a package manifest (entry point, script, export?)"),
                          ("database", "appears in database/migration files"),
                          ("docs", "mentioned in the docs (documented API or setting?)")]:
            w = [u["where"] for u in f["uses"] if u["area"] == area]
            if w:
                risks.append(f"{why}: {', '.join(w[:5])}")
        w = [u["where"] for u in f["uses"] if u["kind"] in ("string", "data", "markup")
             and u["area"] not in ("manifest", "database", "docs")
             and u["where"] not in f.get("export_lines", ())]
        if w:
            risks.append("used as a string or data key (looked up by name, stored, "
                         f"or sent somewhere?): {', '.join(w[:5])}")
        if f["dynamic"]:
            risks.append("part of the name is built at runtime: "
                         + " | ".join(f["dynamic"][:3]))
        if pub and f["defs"] and not n.startswith("_") and not all(
                TEST_PATH.search(d.lower()) for d in f["defs"]):
            risks.append(f"published package {pub}, and the name has no leading "
                         "underscore: outside code may import it")
        if not f["uses"]:
            verdict = "NOT FOUND"
        elif not f["defs"] and not risks:
            verdict = "EXTERNAL"
        elif risks:
            verdict = "REVIEW"
        else:
            verdict = "INTERNAL"
        report.append({"name": n, "verdict": verdict, "defined": f["defs"],
                       "risks": risks, "uses": f["uses"]})
    return report


def main():
    ap = argparse.ArgumentParser(description="Where are these names used, and is renaming them risky?")
    ap.add_argument("repo")
    ap.add_argument("names", nargs="+")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if not os.path.isdir(a.repo):
        ap.error(f"not a directory: {a.repo}")
    report = analyze(os.path.abspath(a.repo), a.names)
    if a.json:
        json.dump(report, sys.stdout, indent=1)
        print()
        return
    notes = {"EXTERNAL": "no definition in this repo; probably the language, "
                         "standard library or a dependency. Leave it.",
             "INTERNAL": "defined here, used only in code, comments and tests. "
                         "Safe to rename everywhere at once.",
             "REVIEW": "something may depend on this name. Check:",
             "NOT FOUND": "doesn't appear in the repo."}
    for r in report:
        print(f"{r['name']}: {r['verdict']} - {notes[r['verdict']]}")
        for x in r["risks"]:
            print(f"  ! {x}")
        if r["defined"]:
            print(f"  defined at {', '.join(r['defined'][:5])}")
        elif r["uses"]:
            print("  no definition found in this repo")
        if not r["uses"]:
            print()
            continue
        print(f"  {len(r['uses'])} use{'s' if len(r['uses']) != 1 else ''}:")
        for u in r["uses"][:40]:
            print(f"    {u['where']} [{u['area']}, {u['kind']}] {u['line']}")
        if len(r["uses"]) > 40:
            print(f"    ... {len(r['uses']) - 40} more (use --json)")
        print()


if __name__ == "__main__":
    main()
