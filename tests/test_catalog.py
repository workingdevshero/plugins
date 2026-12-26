import json
import pathlib
import unittest

ROOT = pathlib.Path(__file__).parent.parent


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
                self.assertEqual(self.entries[folder.name]["source"], f"./plugins/{folder.name}")
                self.assertTrue(manifest["version"])

    def test_every_local_listing_has_its_plugin(self):
        for name, entry in self.entries.items():
            if not isinstance(entry["source"], str):
                continue
            with self.subTest(name):
                self.assertTrue((ROOT / entry["source"] / ".claude-plugin" / "plugin.json").is_file())

    def test_plugins_in_other_repositories_install_without_an_ssh_key(self):
        # Claude Code clones the owner/repo shorthand of a git-subdir source over SSH.
        for name, entry in self.entries.items():
            source = entry["source"]
            if isinstance(source, str) or "url" not in source:
                continue
            with self.subTest(name):
                self.assertTrue(source["url"].startswith("https://"))


if __name__ == "__main__":
    unittest.main()
