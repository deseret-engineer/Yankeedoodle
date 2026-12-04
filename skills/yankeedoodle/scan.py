#!/usr/bin/env python3
"""Find British spellings in a codebase and suggest American ones.

Usage: scan.py [PATH ...] [--summary | --json] [--identifiers-only]
               [--kind KINDS] [--token NAME ...] [--exclude GLOB ...]

Every hit has an id (for apply.py's --only/--skip) and a kind, the sort of
text it sits in:
  prose      Markdown, reST and plain-text documents, outside code spans
  md-code    code blocks and `inline code` in documents
  comment    code comments
  docstring  Python triple-quoted strings
  string     string literals in code: log messages, but also lookup keys
  code       code: variable, function and class names
  data       JSON, YAML, TOML, INI and similar: keys and values
  markup     HTML, XML, Vue and Svelte outside comments
  text       anything the scanner can't classify

Splits camelCase, PascalCase, snake_case, kebab-case and SCREAMING_CASE, so
`initialiseColour` and `ANALYSE_TIMEOUT` are caught. Words inside URLs and
email addresses are ignored. Uses `git ls-files` inside a git repo (so
.gitignore is respected); otherwise walks the tree, skipping vendored and
build directories.

To keep something British on purpose:
  - put `yankeedoodle: ignore` in a comment on the same line, or
  - skip a block: `yankeedoodle: off` before it, `yankeedoodle: on` after, or
  - list glob patterns, one per line, in a `.yankeedoodleignore` file at the
    root of the scanned path (`#` starts a comment), or
  - pass --exclude GLOB.

Exit code: 0 if clean, 1 if anything was found, 2 on bad usage.
"""
import argparse
import fnmatch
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
special subsid tantal terror vandal verbal victim vocal social commercial
contextual conceptual operational international raster discret binar linear
regular lemmat container virtual parallel modular polymer oxid ion agon
antagon dramat energ fantas hypnot metabol moral ostrac pressur public
romantic strateg systemat weapon colon desensit decentral demoral destabil
dehuman depersonal econom evangel formal synthes pulver compartmental
sensational""".split()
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
# "-yses" is also the plural of "-ysis" (analyses, paralyses, catalyses).
for k in [k for k in D if k.endswith("yses")]:
    del D[k]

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
       "vapour": ["", "s", "ware", "ise", "ised", "ising", "isation"],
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
instalments installments|skilful skillful|wilful willful|dialled dialed|dialling dialing|marvellous marvelous
counselling counseling|counsellors counselors|equalled equaled|equalling equaling
unravelled unraveled|unravelling unraveling|skilfully skillfully|wilfully willfully
instil instill|instils instills|distil distill|distils distills|enthral enthrall
judgemental judgmental|paediatric pediatric|anaemia anemia|haemoglobin hemoglobin
encyclopaedia encyclopedia|oesophagus esophagus|oestrogen estrogen|foetus fetus
anaesthesia anesthesia|anaesthetic anesthetic|anaesthetics anesthetics
haemorrhage hemorrhage|orthopaedic orthopedic|leukaemia leukemia
diarrhoea diarrhea|oedema edema|caesium cesium|aeon eon|aeons eons
palaeontology paleontology|sulphate sulfate|sulphates sulfates|sulphide sulfide
sulphuric sulfuric|pyjama pajama|ploughs plows|ploughed plowed|moulds molds
moulded molded|moulding molding|smouldering smoldering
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

# Multi-word phrases, matched case-insensitively on the raw line.
PHRASES = [(re.compile(r"\bper\s+cent\b", re.I), "percent")]

# --------------------------------------------------------------- files
# Always skipped: other people's code and tool caches.
VENDOR_DIRS = {".git", "node_modules", "vendor", "third_party", "third-party",
               "bower_components", "site-packages", ".venv", "venv",
               "__pycache__", ".tox", ".mypy_cache", ".pytest_cache",
               ".ruff_cache", ".cargo", "Pods", ".gradle", ".terraform"}
# Also skipped when not in a git repo (in a repo, .gitignore decides).
BUILD_DIRS = {"dist", "build", "target", "out", "env", ".next", ".nuxt",
              "coverage", ".idea", ".vscode", ".cache"}
SKIP_FILES = re.compile(
    r"(^|/)(LICEN[CS]E|COPYING|NOTICE|AUTHORS)(\.\w+)?$|"
    r"\.(lock|min\.js|min\.css|map|svg|png|jpe?g|gif|ico|webp|pdf|woff2?|ttf|"
    r"otf|eot|zip|gz|tar|xz|bz2|7z|jar|class|so|dylib|dll|exe|o|a|pyc|wasm|"
    r"mp[34]|wav|ogg|mov|avi|bin|dat|db|sqlite|snap)$|"
    r"(^|/)(package-lock\.json|yarn\.lock|pnpm-lock\.yaml|Cargo\.lock|"
    r"poetry\.lock|uv\.lock|go\.sum|Gemfile\.lock|composer\.lock|"
    r"\.yankeedoodleignore)$|"
    r"(^|/)(en[-_]GB|en[-_]AU|en[-_]NZ|en[-_]IE|en[-_]ZA|en[-_]IN)(/|\.|$)", re.I)

TOKEN = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
SUB = re.compile(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])")
URLISH = re.compile(r"\b(?:[a-z][a-z0-9+.-]*://|www\.)\S+|[\w.+-]+@[\w-]+\.[\w.-]+", re.I)
IGNORE_MARK = re.compile(r"yankeedoodle\s*:\s*ignore", re.I)
OFF_MARK = re.compile(r"yankeedoodle\s*:\s*off\b", re.I)
ON_MARK = re.compile(r"yankeedoodle\s*:\s*on\b", re.I)


def load_ignores(root, extra):
    pats = list(extra)
    f = os.path.join(root, ".yankeedoodleignore")
    if os.path.isfile(f):
        with open(f, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                line = line.split("#", 1)[0].strip()
                if line:
                    pats.append(line)
    return pats


def ignored(rel, pats):
    rel = rel.replace(os.sep, "/")
    for p in pats:
        p = p.rstrip("/")
        if p.startswith("/"):
            p = p[1:]
            if fnmatch.fnmatch(rel, p) or rel.startswith(p + "/"):
                return True
        elif (fnmatch.fnmatch(rel, p) or fnmatch.fnmatch(rel, "*/" + p)
              or rel.startswith(p + "/") or ("/" + p + "/") in ("/" + rel)):
            return True
    return False


def files(root):
    """Yield paths relative to root, with forward slashes."""
    if os.path.isfile(root):
        yield os.path.basename(root)
        return
    try:
        out = subprocess.run(["git", "-C", root, "ls-files", "-z", "--cached",
                              "--others", "--exclude-standard"],
                             capture_output=True, check=True).stdout
        for p in sorted(set(out.decode("utf-8", "replace").split("\0"))):
            if p and not any(part in VENDOR_DIRS for part in p.split("/")):
                yield p
        return
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass
    skip = VENDOR_DIRS | BUILD_DIRS
    for d, dirs, fs in os.walk(root):
        dirs[:] = sorted(x for x in dirs if x not in skip
                         and (not x.startswith(".") or x in (".github", ".claude", ".gitlab")))
        for f in sorted(fs):
            # Always forward slashes, so skip rules work the same on Windows.
            yield os.path.relpath(os.path.join(d, f), root).replace(os.sep, "/")


def read_text(path, limit=4_000_000):
    """The file's text, or None for binary or unreadable files."""
    try:
        with open(path, "rb") as fh:
            raw = fh.read(limit)
    except OSError:
        return None
    if b"\0" in raw[:8192]:
        return None
    return raw.decode("utf-8", errors="replace")


def split_lines(text):
    """Split on \\n only (as editors and git do), dropping a trailing \\r."""
    return [l[:-1] if l.endswith("\r") else l for l in text.split("\n")]


def iter_files(root, pats=()):
    """Yield (relative path, absolute path, lines) for every scannable file."""
    base = root if os.path.isdir(root) else os.path.dirname(root)
    for rel in files(root):
        path = os.path.join(base, rel)
        if SKIP_FILES.search(rel) or ignored(rel, pats) or not os.path.isfile(path):
            continue
        text = read_text(path)
        if text is not None:
            yield rel, path, split_lines(text)


# ------------------------------------------------------ what kind of text
_LINE_COMMENT = {}
for _exts, _mark in [
    (".py .pyi .sh .bash .zsh .fish .rb .pl .pm .r .jl .nim .ex .exs .cr .tf "
     ".mk .cmake .ps1 .coffee .gitignore .dockerignore", "#"),
    (".js .jsx .ts .tsx .mjs .cjs .c .h .cc .cpp .cxx .hpp .hh .cs .java .kt "
     ".kts .swift .go .rs .scala .dart .php .qml .zig .groovy .gradle .proto "
     ".v .sv .glsl .hlsl .wgsl .jsonc .scss .less .sol", "//"),
    (".sql .lua .hs .elm .ada", "--"),
    (".erl .hrl .m", "%"),
    (".el .clj .cljs .lisp .scm .rkt .asm .s", ";"),
    (".vim", '"')]:
    for _e in _exts.split():
        _LINE_COMMENT[_e] = _mark
_NAME_COMMENT = {"makefile", "dockerfile", "gemfile", "rakefile", "justfile",
                 "cmakelists.txt", "vagrantfile", "brewfile", "procfile"}
_ONLY_DOUBLE = {".rs", ".clj", ".cljs", ".el", ".lisp", ".scm", ".rkt", ".hs",
                ".elm", ".ml"}
_BACKTICK = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".go"}
_DATA = {".json": None, ".yaml": "#", ".yml": "#", ".toml": "#", ".ini": ";",
         ".cfg": "#", ".conf": "#", ".env": "#", ".properties": "#",
         ".csv": None, ".tsv": None}
_MARKUP = {".html", ".htm", ".xhtml", ".xml", ".vue", ".svelte", ".plist",
           ".xaml", ".csproj"}
_PROSE = {".rst", ".txt", ".adoc", ".asciidoc", ".org", ""}
TRIPLE = ('"' * 3, "'" * 3)


class Classifier:
    """Labels each character of a file's lines with a kind, one line at a time."""

    def __init__(self, rel, first_line=""):
        name = rel.replace("\\", "/").rsplit("/", 1)[-1].lower()
        ext = os.path.splitext(name)[1]
        self.default, self.line_c, self.block, self.triple = "text", None, None, False
        self.quotes, self.md = {}, False
        if name in _NAME_COMMENT or (first_line.startswith("#!") and ext not in _LINE_COMMENT):
            self.default, self.line_c = "code", "#"
            self.quotes = {'"': "string", "'": "string"}
        elif ext in (".md", ".markdown", ".mdx"):
            self.default, self.md = "prose", True
            self.block, self.quotes = ("<!--", "-->"), {"`": "md-code"}
        elif ext == ".tex":
            self.default, self.line_c = "prose", "%"
        elif ext in _PROSE:
            self.default, self.quotes = "prose", {"`": "md-code"}
        elif ext in _DATA:
            self.default, self.line_c = "data", _DATA[ext]
        elif ext in _MARKUP:
            self.default, self.block = "markup", ("<!--", "-->")
        elif ext == ".css":
            self.default, self.block = "code", ("/*", "*/")
        elif ext in _LINE_COMMENT:
            self.default, self.line_c = "code", _LINE_COMMENT[ext]
            if self.line_c == "//":
                self.block = ("/*", "*/")
            q = '"' if ext in _ONLY_DOUBLE else ("'" if ext == ".vim" else "\"'")
            if ext in _BACKTICK:
                q += "`"
            self.quotes = {c: "string" for c in q}
            self.triple = ext in (".py", ".pyi")
        self.block_end = self.triple_q = self.fence = None

    def feed(self, line):
        n = len(line)
        out = [self.default] * n

        def mark(a, b, k):
            for x in range(a, min(b, n)):
                out[x] = k

        if self.md:
            st = line.lstrip()
            if self.fence:
                if st.startswith(self.fence):
                    self.fence = None
                return ["md-code"] * n
            if st.startswith(("```", "~~~")):
                self.fence = st[:3]
                return ["md-code"] * n
        i = 0
        while i < n:
            if self.block_end:
                j = line.find(self.block_end, i)
                e = n if j < 0 else j + len(self.block_end)
                mark(i, e, "comment")
                i = e
                if j >= 0:
                    self.block_end = None
                continue
            if self.triple_q:
                j = line.find(self.triple_q, i)
                e = n if j < 0 else j + 3
                mark(i, e, "docstring")
                i = e
                if j >= 0:
                    self.triple_q = None
                continue
            if self.line_c and line.startswith(self.line_c, i):
                mark(i, n, "comment")
                break
            if self.block and line.startswith(self.block[0], i):
                self.block_end = self.block[1]
                mark(i, i + len(self.block[0]), "comment")
                i += len(self.block[0])
                continue
            if self.triple and line.startswith(TRIPLE, i):
                self.triple_q = line[i:i + 3]
                mark(i, i + 3, "docstring")
                i += 3
                continue
            c = line[i]
            if c in self.quotes:
                if c == "`":
                    k = len(line) - i - len(line[i:].lstrip("`"))
                    j = line.find("`" * k, i + k)
                    if j < 0:
                        i += k
                        continue
                    e = j + k
                else:
                    j = i + 1
                    while j < n and line[j] != c:
                        j += 2 if line[j] == "\\" else 1
                    e = min(j + 1, n)
                mark(i, e, self.quotes[c])
                i = e
                continue
            i += 1
        return out


# --------------------------------------------------------------- scanning
def match_case(src, dst):
    if src.isupper() and len(src) > 1:
        return dst.upper()
    if src[0].isupper():
        return dst[0].upper() + dst[1:]
    return dst


def scan_line(line, kinds=None):
    if IGNORE_MARK.search(line):
        return
    # Blank out URLs and emails but keep columns stable.
    clean = URLISH.sub(lambda m: " " * len(m.group()), line)
    for tm in TOKEN.finditer(clean):
        tok = tm.group()
        for sm in SUB.finditer(tok):
            sub = sm.group()
            am = D.get(sub.lower())
            if am:
                c = tm.start() + sm.start()
                yield (c + 1, sub, match_case(sub, am), tok,
                       tok.lower() != sub.lower(), kinds[c] if kinds else "text")
    for rx, am in PHRASES:
        for m in rx.finditer(clean):
            yield (m.start() + 1, m.group(), match_case(m.group(), am),
                   m.group(), False, kinds[m.start()] if kinds else "text")


def scan(root, pats):
    hits, nfiles = [], 0
    for rel, path, lines in iter_files(root, pats):
        nfiles += 1
        cl = Classifier(rel, lines[0] if lines else "")
        off = False
        for ln, line in enumerate(lines, 1):
            kinds = cl.feed(line)
            if OFF_MARK.search(line):
                off = True
            if ON_MARK.search(line):
                off = False
                continue
            if off:
                continue
            for col, brit, amer, tok, ident, kind in scan_line(line, kinds):
                hits.append({"file": rel, "line": ln, "col": col,
                             "british": brit, "american": amer, "token": tok,
                             "identifier": ident, "kind": kind,
                             "context": line.strip()[:200]})
    return hits, nfiles


def scan_paths(paths, exclude=()):
    """Scan several paths. Returns (root, hits, nfiles); hit files are relative to root."""
    absps = [os.path.abspath(p) for p in paths]
    dirs = [p if os.path.isdir(p) else os.path.dirname(p) for p in absps]
    root = dirs[0] if len(dirs) == 1 else os.path.commonpath(dirs)
    hits, nfiles = [], 0
    for p, d in zip(absps, dirs):
        h, n = scan(p, load_ignores(d, exclude))
        for x in h:
            x["file"] = os.path.relpath(os.path.join(d, x["file"]), root).replace(os.sep, "/")
        hits += h
        nfiles += n
    for i, h in enumerate(hits, 1):
        h["id"] = i
    return root, hits, nfiles


def main():
    ap = argparse.ArgumentParser(
        description="Find British spellings and suggest American ones.")
    ap.add_argument("paths", nargs="*", default=["."],
                    help="files or directories to scan (default: .)")
    out = ap.add_mutually_exclusive_group()
    out.add_argument("--summary", action="store_true",
                     help="counts by kind, word and file instead of every hit")
    out.add_argument("--json", action="store_true",
                     help='JSON {"root": ..., "hits": [...]}: the input for apply.py')
    ap.add_argument("--identifiers-only", "--include-identifiers-only",
                    action="store_true", dest="ident",
                    help="only hits inside multi-part names like initialiseColour")
    ap.add_argument("--kind", metavar="KINDS",
                    help="only these kinds, comma-separated (e.g. prose,comment)")
    ap.add_argument("--token", action="append", default=[], metavar="NAME",
                    help="only hits inside this exact name, e.g. favourite_teas "
                         "(repeatable); for renames with apply.py")
    ap.add_argument("--exclude", action="append", default=[], metavar="GLOB",
                    help="skip matching paths (repeatable)")
    a = ap.parse_args()

    for p in a.paths:
        if not os.path.exists(p):
            ap.error(f"no such path: {p}")
    root, hits, nfiles = scan_paths(a.paths, a.exclude)
    if a.ident:
        hits = [h for h in hits if h["identifier"]]
    if a.kind:
        want = {k.strip() for k in a.kind.split(",")}
        hits = [h for h in hits if h["kind"] in want]
    if a.token:
        hits = [h for h in hits if h["token"] in a.token]

    if a.json:
        json.dump({"root": root, "hits": hits}, sys.stdout, indent=1)
        print()
    elif a.summary:
        if not hits:
            print(f"No British spellings found in {nfiles} files.")
        else:
            c = Counter(f"{h['british'].lower()} -> {h['american'].lower()}" for h in hits)
            kc = Counter(h["kind"] for h in hits)
            fc = Counter(h["file"] for h in hits)
            ni = sum(h["identifier"] for h in hits)
            print(f"{len(hits)} hits ({ni} inside identifiers) in {len(fc)} of "
                  f"{nfiles} files scanned under {root}\n")
            print("By kind: " + ", ".join(f"{k} {v}" for k, v in kc.most_common()))
            print("\nBy word:")
            for k, v in c.most_common():
                print(f"  {v:5}  {k}")
            print("\nBy file:")
            for k, v in fc.most_common():
                print(f"  {v:5}  {k}")
    else:
        for h in hits:
            tag = f", in identifier {h['token']}" if h["identifier"] else ""
            print(f"#{h['id']} {h['file']}:{h['line']}:{h['col']}: {h['british']} -> "
                  f"{h['american']} [{h['kind']}{tag}]\n    {h['context']}")
        if not hits:
            print(f"No British spellings found in {nfiles} files.")
    sys.exit(1 if hits else 0)


if __name__ == "__main__":
    main()
