#!/usr/bin/env python3
"""Find British spellings in a codebase and suggest American ones.

Usage: scan.py [PATH] [--json] [--summary] [--include-identifiers-only]

Splits camelCase, PascalCase, snake_case and kebab-case, so `initialiseColour`
and `ANALYSE_TIMEOUT` are caught. Uses `git ls-files` inside a git repo (so
.gitignore is respected); otherwise walks the tree, skipping vendored and
build directories. Exit code: 0 if clean, 1 if anything was found.
"""
import json
import os
import re
import subprocess
import sys
from collections import Counter

# ---------------------------------------------------------------- dictionary
D = {}

def add(brit, amer):
    D[brit] = amer

# -ise / -isation verbs (stem without the final "ise")
ISE = """organ real recogn initial serial deserial normal optim custom priorit
author minim maxim summar visual synchron categor util final standard special
token parametr sanit memo local global capital emphas apolog critic character
material central general stabil random vector quant digit harmon modern
personal penal legal neutral equal reorgan unrecogn uninitial memor
familiar fertil steril hospital industrial jeopard legitim monopol
mobil polar popular rational scrutin symbol sympath theor trivial
urban vapor  western human item alphabet anonym
canonical fossil hypothes ideal immun magnet mechan miniatur
moistur motor natural pasteur patron proselyt
recapital revital satir scandal secular sensit
special subsid tantal terror vandal verbal victim vocal""".split()
for s in ISE:
    for bs, as_ in [("ise", "ize"), ("ises", "izes"), ("ised", "ized"),
                    ("ising", "izing"), ("iser", "izer"), ("isers", "izers"),
                    ("isation", "ization"), ("isations", "izations"),
                    ("isable", "izable")]:
        add(s + bs, s + as_)

# -yse verbs
for s in ["anal", "paral", "catal", "electrol", "hydrol"]:
    for bs, as_ in [("yse", "yze"), ("ysed", "yzed"), ("yses", "yzes"),
                    ("ysing", "yzing"), ("yser", "yzer"), ("ysers", "yzers")]:
        add(s + bs, s + as_)
D.pop("analyses", None)   # also the plural of "analysis"

# -our words
OUR = {"colour": ["", "s", "ed", "ing", "ful", "less", "ise", "ised", "isation", "map", "space", "way"],
       "favour": ["", "s", "ed", "ing", "able", "ite", "ites", "itism"],
       "behaviour": ["", "s", "al", "ally"],
       "honour": ["", "s", "ed", "ing", "able"],
       "labour": ["", "s", "ed", "ing", "er", "ers"],
       "neighbour": ["", "s", "hood", "hoods", "ing", "ly"],
       "flavour": ["", "s", "ed", "ing", "ful", "less"],
       "humour": ["", "s", "ed", "less"],
       "rumour": ["", "s", "ed"],
       "harbour": ["", "s", "ed", "ing"],
       "armour": ["", "ed", "y"],
       "vapour": ["", "s", "ware"],
       "savour": ["", "s", "ed", "ing", "y"],
       "endeavour": ["", "s", "ed", "ing"],
       "odour": ["", "s", "less"],
       "vigour": [""],
       "parlour": ["", "s"],
       "saviour": ["", "s"],
       "fervour": [""],
       "clamour": ["", "s", "ed", "ing"],
       "splendour": [""],
       "tumour": ["", "s"],
       "valour": [""],
       "rigour": [""]}
for w, sfx in OUR.items():
    a = w[:-3] + "or"
    for s in sfx:
        b = w + s
        am = a + s.replace("is", "iz") if s.startswith("is") else a + s
        add(b, am)

# -re words
for b, a in {"centre": "center", "theatre": "theater", "metre": "meter",
             "litre": "liter", "fibre": "fiber", "calibre": "caliber",
             "sombre": "somber", "spectre": "specter", "lustre": "luster",
             "meagre": "meager", "sabre": "saber", "kilometre": "kilometer",
             "centimetre": "centimeter", "millimetre": "millimeter",
             "manoeuvre": "maneuver", "sceptre": "scepter"}.items():
    add(b, a)
    add(b + "s", a + "s")
for b, a in [("centred", "centered"), ("centring", "centering"),
             ("manoeuvred", "maneuvered"), ("manoeuvring", "maneuvering"),
             ("manoeuvrable", "maneuverable")]:
    add(b, a)

# -ence, -ogue, doubled/single L, ae/oe, misc
MISC = """defence defense|defences defenses|offence offense|offences offenses
licence license|licences licenses|licenced licensed|pretence pretense
catalogue catalog|catalogues catalogs|catalogued cataloged|cataloguing cataloging
analogue analog|analogues analogs|travelled traveled|travelling traveling
traveller traveler|travellers travelers|cancelled canceled|cancelling canceling
labelled labeled|labelling labeling|modelled modeled|modelling modeling
modeller modeler|levelled leveled|levelling leveling|signalled signaled
signalling signaling|fuelled fueled|fuelling fueling|marshalled marshaled
marshalling marshaling|tunnelled tunneled|channelled channeled|channelling channeling
totalled totaled|totalling totaling|counsellor counselor|jewellery jewelry
woollen woolen|enrol enroll|enrols enrolls|enrolment enrollment|enrolments enrollments
fulfil fulfill|fulfils fulfills|fulfilment fulfillment|instalment installment
instalments installments|skilful skillful|wilful willful|dialled dialed|dialling dialing
queueing queuing|paediatric pediatric|anaemia anemia|haemoglobin hemoglobin
encyclopaedia encyclopedia|oesophagus esophagus|oestrogen estrogen|foetus fetus
grey gray|greys grays|greyed grayed|greyscale grayscale|greyish grayish
programme program|programmes programs|tyre tire|tyres tires|cheque check|cheques checks
aluminium aluminum|plough plow|mould mold|mouldy moldy|smoulder smolder
sceptic skeptic|sceptical skeptical|scepticism skepticism|kerb curb|draught draft
draughts drafts|storey story|storeys stories|pyjamas pajamas|cosy cozy|moustache mustache
judgement judgment|judgements judgments|ageing aging|acknowledgement acknowledgment
acknowledgements acknowledgments|artefact artifact|artefacts artifacts
whilst while|amongst among|learnt learned|spelt spelled|towards toward
practise practice|practised practiced|practising practicing|sulphur sulfur
speciality specialty|specialities specialties|maths math|aeroplane airplane
aeroplanes airplanes|orientated oriented|disorientated disoriented
cosiness coziness|gaol jail|annexe annex|connexion connection|inflexion inflection
storeys stories|focussed focused|focussing focusing
benefitted benefited|benefitting benefiting|pedlar peddler"""
for pair in MISC.replace("\n", "|").split("|"):
    b, a = pair.split()
    if b != a:
        add(b, a)

# --------------------------------------------------------------- scanning
SKIP_DIRS = {".git", "node_modules", "vendor", "third_party", "third-party",
             "dist", "build", "target", "out", ".venv", "venv", "env",
             "__pycache__", ".tox", ".mypy_cache", ".pytest_cache", ".next",
             ".nuxt", "coverage", "site-packages", ".cargo", "Pods", ".gradle"}
SKIP_FILES = re.compile(
    r"(^|/)(LICEN[CS]E|COPYING|NOTICE|AUTHORS)(\.\w+)?$|"
    r"\.(lock|min\.js|min\.css|map|svg|png|jpe?g|gif|ico|webp|pdf|woff2?|ttf|"
    r"otf|eot|zip|gz|tar|xz|bz2|7z|jar|class|so|dylib|dll|exe|o|a|pyc|wasm|"
    r"mp[34]|wav|ogg|mov|avi|bin|dat|db|sqlite)$|"
    r"(^|/)(package-lock\.json|yarn\.lock|pnpm-lock\.yaml|Cargo\.lock|"
    r"poetry\.lock|go\.sum|Gemfile\.lock|composer\.lock)$|"
    r"(^|/)(en[-_]GB|en[-_]AU|en[-_]NZ|en[-_]IE)(/|\.|$)", re.I)

TOKEN = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
SUB = re.compile(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])")


def files(root):
    try:
        out = subprocess.run(["git", "-C", root, "ls-files", "-z", "--cached",
                              "--others", "--exclude-standard"],
                             capture_output=True, check=True).stdout
        paths = [p for p in out.decode().split("\0") if p]
        for p in paths:
            if not any(part in SKIP_DIRS for part in p.split("/")):
                yield os.path.join(root, p)
        return
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass
    for d, dirs, fs in os.walk(root):
        dirs[:] = [x for x in dirs if x not in SKIP_DIRS and not x.startswith(".")]
        for f in fs:
            yield os.path.join(d, f)


def match_case(src, dst):
    if src.isupper():
        return dst.upper()
    if src[0].isupper():
        return dst[0].upper() + dst[1:]
    return dst


def scan(root):
    hits = []
    for path in files(root):
        rel = os.path.relpath(path, root)
        if SKIP_FILES.search(rel) or not os.path.isfile(path):
            continue
        try:
            with open(path, "rb") as fh:
                raw = fh.read(4_000_000)
            if b"\0" in raw[:8192]:
                continue
            text = raw.decode("utf-8", errors="replace")
        except OSError:
            continue
        for ln, line in enumerate(text.splitlines(), 1):
            for tm in TOKEN.finditer(line):
                tok = tm.group()
                for sm in SUB.finditer(tok):
                    sub = sm.group()
                    am = D.get(sub.lower())
                    if am:
                        hits.append({
                            "file": rel, "line": ln,
                            "col": tm.start() + sm.start() + 1,
                            "british": sub, "american": match_case(sub, am),
                            "token": tok,
                            "identifier": tok != sub,
                            "context": line.strip()[:200],
                        })
    return hits


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    flags = {a for a in sys.argv[1:] if a.startswith("--")}
    root = os.path.abspath(args[0] if args else ".")
    hits = scan(root)
    if "--include-identifiers-only" in flags:
        hits = [h for h in hits if h["identifier"]]
    if "--json" in flags:
        json.dump(hits, sys.stdout, indent=1)
        print()
    elif "--summary" in flags:
        c = Counter(f"{h['british'].lower()} -> {h['american'].lower()}" for h in hits)
        fc = Counter(h["file"] for h in hits)
        print(f"{len(hits)} hits in {len(fc)} files under {root}\n")
        print("By word:")
        for k, v in c.most_common():
            print(f"  {v:5}  {k}")
        print("\nBy file:")
        for k, v in fc.most_common():
            print(f"  {v:5}  {k}")
    else:
        for h in hits:
            tag = f" (in identifier {h['token']})" if h["identifier"] else ""
            print(f"{h['file']}:{h['line']}:{h['col']}: {h['british']} -> "
                  f"{h['american']}{tag}\n    {h['context']}")
    sys.exit(1 if hits else 0)


if __name__ == "__main__":
    main()
