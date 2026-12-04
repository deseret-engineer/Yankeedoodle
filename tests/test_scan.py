"""Tests for scan.py. Run: python3 -m unittest discover tests"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCAN = os.path.join(HERE, "..", "skills", "yankeedoodle", "scan.py")


def run(root, *args):
    p = subprocess.run([sys.executable, SCAN, root, "--json", *args],
                       capture_output=True, text=True)
    return p.returncode, (json.loads(p.stdout)["hits"] if p.stdout.strip() else [])


def write(root, rel, text):
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


class ScanTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def pairs(self, text, *args):
        write(self.root, "f.py", text)
        _, hits = run(self.root, *args)
        return [(h["british"], h["american"]) for h in hits]

    def test_prose(self):
        self.assertEqual(
            self.pairs("Colour, behaviour, organisation's centre; whilst travelling grey."),
            [("Colour", "Color"), ("behaviour", "behavior"),
             ("organisation", "organization"), ("centre", "center"),
             ("whilst", "while"), ("travelling", "traveling"), ("grey", "gray")])

    def test_identifiers(self):
        write(self.root, "f.py", "def initialiseColourMap(favourite_colours): MAX_ANALYSE_TIMEOUT = 1\n")
        _, hits = run(self.root)
        got = {(h["british"], h["american"], h["identifier"]) for h in hits}
        self.assertEqual(got, {
            ("initialise", "initialize", True), ("Colour", "Color", True),
            ("favourite", "favorite", True), ("colours", "colors", True),
            ("ANALYSE", "ANALYZE", True)})

    def test_not_british(self):
        text = ("analyses paralyses catalyses queueing promise exercise surprise "
                "advertise compromise controlled propelled cancellation colorama "
                "dialogue aesthetic archaeology analysis realistic")
        self.assertEqual(self.pairs(text), [])

    def test_urls_and_emails_ignored(self):
        self.assertEqual(self.pairs(
            "see https://example.co.uk/colour/centre and bob@colour.co.uk"), [])

    def test_ignore_comment(self):
        self.assertEqual(self.pairs("colour = 1  # yankeedoodle: ignore\n"), [])

    def test_off_on_block(self):
        self.assertEqual(self.pairs(
            "colour\n<!-- yankeedoodle: off -->\ncentre\ngrey\n<!-- yankeedoodle: on -->\nbehaviour\n"),
            [("colour", "color"), ("behaviour", "behavior")])

    def test_ignore_file_and_exclude(self):
        write(self.root, "keep/a.md", "colour")
        write(self.root, "data/b.md", "colour")
        write(self.root, "c.md", "colour")
        write(self.root, ".yankeedoodleignore", "# fixtures\ndata/\n")
        _, hits = run(self.root, "--exclude", "c.md")
        self.assertEqual([h["file"] for h in hits], ["keep/a.md"])

    def test_phrase(self):
        self.assertEqual(self.pairs("ten per cent"), [("per cent", "percent")])

    def test_license_and_locale_skipped(self):
        write(self.root, "LICENSE", "colour")
        write(self.root, "locales/en-GB.json", '{"x": "colour"}')
        write(self.root, "locales/en-US.json", '{"x": "colour"}')
        _, hits = run(self.root)
        self.assertEqual([h["file"] for h in hits], ["locales/en-US.json"])

    def test_walk_includes_github_skips_vendor(self):
        write(self.root, ".github/workflows/ci.yml", "name: analyse")
        write(self.root, "node_modules/x/i.js", "colour")
        write(self.root, "build/out.txt", "colour")
        _, hits = run(self.root)
        self.assertEqual([h["file"] for h in hits], [".github/workflows/ci.yml"])

    def test_git_respects_gitignore(self):
        if subprocess.run(["git", "--version"], capture_output=True).returncode:
            self.skipTest("git not installed")
        subprocess.run(["git", "init", "-q", self.root], check=True)
        write(self.root, ".gitignore", "secret/\n")
        write(self.root, "secret/a.txt", "colour")
        write(self.root, "build/tracked.txt", "colour")
        _, hits = run(self.root)
        self.assertEqual([h["file"] for h in hits], ["build/tracked.txt"])

    def test_exit_codes_and_single_file(self):
        write(self.root, "clean.md", "color center")
        write(self.root, "dirty.md", "colour")
        self.assertEqual(run(os.path.join(self.root, "clean.md"))[0], 0)
        code, hits = run(os.path.join(self.root, "dirty.md"))
        self.assertEqual((code, hits[0]["file"]), (1, "dirty.md"))
        bad = subprocess.run([sys.executable, SCAN, "--bogus"], capture_output=True)
        self.assertEqual(bad.returncode, 2)


class KindTest(unittest.TestCase):
    """What kind of text each hit is in."""

    def kinds(self, name, text):
        with tempfile.TemporaryDirectory() as root:
            write(root, name, text)
            _, hits = run(root)
            return [(h["british"], h["kind"]) for h in hits]

    def test_python(self):
        src = ('# colour comment\n'
               'def f(favourite=1):\n'
               '    """Analyse it.\n'
               '    Still the docstring: behaviour.\n'
               '    """\n'
               '    log("cancelled")  # centre\n')
        self.assertEqual(self.kinds("a.py", src), [
            ("colour", "comment"), ("favourite", "code"), ("Analyse", "docstring"),
            ("behaviour", "docstring"), ("cancelled", "string"), ("centre", "comment")])

    def test_js_block_comment_and_template(self):
        src = "/* colour\n behaviour */ const x = `grey`; // centre\nlet favourite;\n"
        self.assertEqual(self.kinds("a.ts", src), [
            ("colour", "comment"), ("behaviour", "comment"), ("grey", "string"),
            ("centre", "comment"), ("favourite", "code")])

    def test_markdown(self):
        src = ("Colour text with `colour_key` inline.\n"
               "```python\nbehaviour = 1\n```\n"
               "<!-- centre -->\nOrganise.\n")
        self.assertEqual(self.kinds("a.md", src), [
            ("Colour", "prose"), ("colour", "md-code"), ("behaviour", "md-code"),
            ("centre", "comment"), ("Organise", "prose")])

    def test_data_files(self):
        self.assertEqual(self.kinds("a.yaml", "colour: grey  # favourite\n"),
                         [("colour", "data"), ("grey", "data"), ("favourite", "comment")])
        self.assertEqual(self.kinds("a.json", '{"colour": 1}'), [("colour", "data")])

    def test_extensionless(self):
        self.assertEqual(self.kinds("CHANGELOG", "Colour fix"), [("Colour", "prose")])
        self.assertEqual(self.kinds("bin/tool", "#!/bin/sh\n# colour\necho grey\n"),
                         [("colour", "comment"), ("grey", "code")])


if __name__ == "__main__":
    unittest.main()
