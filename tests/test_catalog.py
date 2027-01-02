import io
import json
import pathlib
import sys
import tempfile
import unittest
from unittest import mock
import zipfile

ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import pack  # noqa: E402


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


class Catalog(unittest.TestCase):
    def setUp(self):
        self.entries = {p["name"]: p for p in load(ROOT / ".claude-plugin" / "marketplace.json")["plugins"]}

    def test_every_plugin_here_is_listed_under_its_own_name(self):
        for folder in (ROOT / "plugins").iterdir():
            if not folder.is_dir():
                continue
            with self.subTest(folder.name):
                manifest = load(folder / ".claude-plugin" / "plugin.json")
                self.assertEqual(manifest["name"], folder.name)
                # When this fails, run: python3 scripts/pack.py
                self.assertEqual(self.entries[folder.name]["source"], pack.source(folder.name))
                self.assertTrue(manifest["version"])

    def test_the_marketplace_is_what_pack_writes(self):
        # The release job stops on any difference, so a hand-edited layout fails here instead of on main.
        # When this fails, run: python3 scripts/pack.py
        written = (ROOT / ".claude-plugin" / "marketplace.json").read_bytes().replace(b"\r\n", b"\n")
        self.assertEqual(written.decode("utf-8"), pack.marketplace_text())

    def test_no_listing_needs_the_rest_of_this_repository(self):
        # Without Git, Claude Code downloads only the marketplace file, so a path in it leads nowhere.
        for name, entry in self.entries.items():
            with self.subTest(name):
                self.assertNotIsInstance(entry["source"], str)

    def test_a_zip_has_what_the_plugin_needs_and_no_tests(self):
        with zipfile.ZipFile(io.BytesIO(pack.pack("whodo"))) as archive:
            names = archive.namelist()
        for name in (".claude-plugin/plugin.json", ".grok-plugin/plugin.json", ".mcp.json", "README.md", "hooks/hooks.json", "hooks/grok.json"):
            self.assertIn(name, names)
        self.assertFalse([name for name in names if "test" in name])

    def test_a_zip_has_text_with_lf_and_binary_files_as_they_are(self):
        with tempfile.TemporaryDirectory() as root:
            folder = pathlib.Path(root) / "plugins" / "demo"
            folder.mkdir(parents=True)
            (folder / "notes.md").write_bytes(b"one\r\ntwo\r\n")
            image = b"\x89PNG\r\n\x1a\n\0\0\r\n"
            (folder / "icon.png").write_bytes(image)
            with mock.patch.object(pack, "ROOT", pathlib.Path(root)):
                packed = pack.pack("demo")
        with zipfile.ZipFile(io.BytesIO(packed)) as archive:
            self.assertEqual(archive.read("notes.md"), b"one\ntwo\n")
            self.assertEqual(archive.read("icon.png"), image)

    def test_grok_lists_plugins_that_are_here(self):
        # Without this list Grok reads the Claude one, and it can't install the zips there.
        for entry in load(ROOT / ".grok-plugin" / "marketplace.json")["plugins"]:
            with self.subTest(entry["name"]):
                folder = ROOT / entry["source"]
                self.assertEqual(folder.parent, ROOT / "plugins")
                own = folder / ".grok-plugin" / "plugin.json"
                manifest = load(own if own.exists() else folder / ".claude-plugin" / "plugin.json")
                self.assertEqual(manifest["name"], entry["name"])
                self.assertEqual(manifest["description"], entry["description"])

    def test_cursor_lists_plugins_that_are_here(self):
        for entry in load(ROOT / ".cursor-plugin" / "marketplace.json")["plugins"]:
            with self.subTest(entry["name"]):
                folder = ROOT / entry["source"]
                self.assertEqual(folder.parent, ROOT / "plugins")
                manifest = load(folder / ".cursor-plugin" / "plugin.json")
                self.assertEqual(manifest["name"], entry["name"])
                self.assertEqual(manifest["description"], entry["description"])

    def test_plugins_in_other_repositories_install_without_an_ssh_key(self):
        # Claude Code clones the owner/repo shorthand of a git-subdir source over SSH.
        for name, entry in self.entries.items():
            source = entry["source"]
            if "url" not in source:
                continue
            with self.subTest(name):
                self.assertTrue(source["url"].startswith("https://"))


if __name__ == "__main__":
    unittest.main()
