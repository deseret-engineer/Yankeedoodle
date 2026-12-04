"""Tests for apply.py and refs.py. Run: python3 -m unittest discover tests"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(HERE, "..", "skills", "yankeedoodle")


def tool(name, *args, stdin=None):
    return subprocess.run([sys.executable, os.path.join(TOOLS, name), *args],
                          capture_output=True, text=True, input=stdin)


def write(root, rel, text, newline="\n"):
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline=newline) as fh:
        fh.write(text)


def read(root, rel):
    with open(os.path.join(root, rel), "rb") as fh:
        return fh.read().decode("utf-8")


class ApplyTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        self.hits = os.path.join(self.root, "..", os.path.basename(self.root) + ".json")

    def tearDown(self):
        self.tmp.cleanup()
        if os.path.exists(self.hits):
            os.remove(self.hits)

    def scan(self):
        p = tool("scan.py", self.root, "--json")
        with open(self.hits, "w") as fh:
            fh.write(p.stdout)
        return json.loads(p.stdout)["hits"]

    def test_safe_defaults(self):
        write(self.root, "a.py", '# Colour and behaviour\ndef initialiseColour():\n    log("grey")\n')
        self.scan()
        p = tool("apply.py", self.hits)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(read(self.root, "a.py"),
                         '# Color and behavior\ndef initialiseColour():\n    log("grey")\n')
        self.assertIn("3 hits of kind code, string", p.stderr)

    def test_only_skip_kind_and_identifiers(self):
        write(self.root, "a.py", '# colour centre\nx = "grey"\ndef initialiseColour(): pass\n')
        hits = self.scan()
        ids = {h["british"]: h["id"] for h in hits}
        p = tool("apply.py", self.hits, "--skip", str(ids["centre"]),
                 "--kind", "comment,string,code", "--allow-identifiers")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(read(self.root, "a.py"),
                         '# color centre\nx = "gray"\ndef initializeColor(): pass\n')

    def test_rename_by_token(self):
        write(self.root, "a.py", "def favourite_teas(): pass\nfavourite = favourite_teas()  # favourite\n")
        p = tool("scan.py", self.root, "--json", "--token", "favourite_teas")
        with open(self.hits, "w") as fh:
            fh.write(p.stdout)
        p = tool("apply.py", self.hits, "--kind", "all", "--allow-identifiers")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(read(self.root, "a.py"),
                         "def favorite_teas(): pass\nfavourite = favorite_teas()  # favourite\n")

    def test_crlf_and_dry_run(self):
        write(self.root, "a.md", "Colour one\r\nand centre\r\n", newline="")
        self.scan()
        p = tool("apply.py", self.hits, "--dry-run")
        self.assertIn("+Color one", p.stdout)
        self.assertEqual(read(self.root, "a.md"), "Colour one\r\nand centre\r\n")
        tool("apply.py", self.hits)
        self.assertEqual(read(self.root, "a.md"), "Color one\r\nand center\r\n")

    def test_stale_hits_are_skipped(self):
        write(self.root, "a.md", "colour here\n")
        self.scan()
        write(self.root, "a.md", "new first line\ncolour here\n")
        p = tool("apply.py", self.hits)
        self.assertEqual(p.returncode, 1)
        self.assertIn("stale", p.stderr)
        self.assertEqual(read(self.root, "a.md"), "new first line\ncolour here\n")

    def test_bad_input(self):
        self.assertEqual(tool("apply.py", "-", stdin="[]").returncode, 2)


class RefsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        r = cls.root = cls.tmp.name
        write(r, "pyproject.toml", '[project]\nname = "shop"\n\n'
              '[project.entry-points."shop.x"]\norder = "shop.export:serialise_order"\n')
        write(r, "shop/__init__.py", 'from .core import ColourPalette\n__all__ = ["ColourPalette"]\n')
        write(r, "shop/core.py",
              "import asyncio\n\n"
              "def _initialise_cache():\n    return {}\n\n"
              "class ColourPalette:\n    def __init__(self):\n        self._c = _initialise_cache()\n\n"
              "async def run(c):\n    try:\n        await c\n    except asyncio.CancelledError:\n        raise\n")
        write(r, "shop/export.py",
              "def serialise_order(o):\n    return o\n\n"
              "def export(kind, p):\n    return globals()[f\"serialise_{kind}\"](p)\n")
        write(r, "shop/settings.py", 'DEFAULTS = {"colour_scheme": "light"}\n')
        write(r, "README.md", 'Set `colour_scheme` in your settings.\n')
        write(r, "tests/test_core.py", "from shop.core import _initialise_cache\n")
        p = tool("refs.py", r, "_initialise_cache", "ColourPalette", "serialise_order",
                 "colour_scheme", "CancelledError", "not_there", "--json")
        cls.report = {x["name"]: x for x in json.loads(p.stdout)}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def verdict(self, name):
        return self.report[name]["verdict"]

    def risks(self, name):
        return " ".join(self.report[name]["risks"])

    def test_internal(self):
        self.assertEqual(self.verdict("_initialise_cache"), "INTERNAL")
        self.assertEqual(len(self.report["_initialise_cache"]["uses"]), 3)

    def test_exported_and_published(self):
        self.assertEqual(self.verdict("ColourPalette"), "REVIEW")
        self.assertIn("__all__", self.risks("ColourPalette"))
        self.assertIn("published package shop", self.risks("ColourPalette"))

    def test_manifest_and_dynamic(self):
        self.assertEqual(self.verdict("serialise_order"), "REVIEW")
        self.assertIn("manifest", self.risks("serialise_order"))
        self.assertIn("built at runtime", self.risks("serialise_order"))

    def test_config_key(self):
        self.assertEqual(self.verdict("colour_scheme"), "REVIEW")
        self.assertIn("docs", self.risks("colour_scheme"))
        self.assertIn("string or data key", self.risks("colour_scheme"))

    def test_external_and_missing(self):
        self.assertEqual(self.verdict("CancelledError"), "EXTERNAL")
        self.assertEqual(self.verdict("not_there"), "NOT FOUND")


if __name__ == "__main__":
    unittest.main()
