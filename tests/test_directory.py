"""Checks each plugin in directory/ against what Claude's and OpenAI's plugin directories say they refuse.

https://claude.com/docs/plugins/pre-submission-checklist
https://developers.openai.com/plugins/deploy/submission-errors
"""

import json
import pathlib
import re
import struct
import unittest

ROOT = pathlib.Path(__file__).parent.parent / "directory"
# What a skill may put in backticks: a name the server has, a value it takes, or an example.
NAME = re.compile(r"[A-Za-z]+(?:_[A-Za-z]+)*")


def contrast_with_white(color):
    channels = [int(color[start : start + 2], 16) / 255 for start in (1, 3, 5)]
    red, green, blue = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels)
    return 1.05 / (0.2126 * red + 0.7152 * green + 0.0722 * blue + 0.05)


class Checks:
    """The checks for one plugin. A class below names the plugin, its server and what its skills may name."""

    plugin: str
    server: str
    authorization: str
    skills: set
    tools: set
    words: set

    def load(self, name):
        return json.loads((self.folder / name).read_text(encoding="utf-8"))

    def setUp(self):
        self.folder = ROOT / self.plugin
        self.claude = self.load(".claude-plugin/plugin.json")
        self.openai = self.load("plugin.json")
        self.extension = self.openai["extensions"]["com.openai"]
        self.listing = self.extension["interface"]

    def test_it_has_only_parts_that_both_directories_accept(self):
        # A new part, such as hooks, needs a look at both directories' rules first.
        parts = {path.name for path in self.folder.iterdir() if path.name != ".DS_Store"}
        self.assertEqual(parts, {".claude-plugin", ".mcp.json", "README.md", "assets", "mcp.json", "plugin.json", "skills"})
        for manifest in (self.claude, self.openai):
            self.assertFalse({"hooks", "mcpServers", "commands", "agents"} & set(manifest))

    def test_both_manifests_say_the_same(self):
        for field in ("name", "version", "description", "author", "homepage", "repository", "license", "keywords"):
            with self.subTest(field):
                self.assertEqual(self.claude[field], self.openai[field])
        self.assertEqual(self.claude["name"], self.plugin)
        self.assertEqual(self.claude["displayName"], self.listing["displayName"])
        for claude, openai in (("supportUrl", "supportURL"), ("privacyPolicyUrl", "privacyPolicyURL"), ("termsOfServiceUrl", "termsOfServiceURL")):
            with self.subTest(claude):
                self.assertEqual(self.claude[claude], self.listing[openai])
                self.assertTrue(self.claude[claude].startswith("https://"))

    def test_both_connect_to_the_same_server_and_hold_no_key(self):
        claude = self.load(".mcp.json")["mcpServers"][self.plugin]
        openai = self.load("mcp.json")["mcpServers"][self.plugin]
        self.assertEqual(claude, {"type": "http", "url": self.server})
        self.assertEqual(openai["url"], claude["url"])
        self.assertNotIn("headers", openai)
        auth = openai["extensions"]["com.openai"]["auth"]
        self.assertEqual(auth["type"], "oauth")
        # With "cimd", OpenAI takes only "mode" here.
        self.assertEqual(auth["client"], {"mode": "cimd"})
        for field in ("authorizationUrl", "tokenUrl"):
            self.assertTrue(auth[field].startswith(self.authorization))

    def test_the_listing_fits_openai(self):
        for field, limit in (("displayName", 30), ("shortDescription", 30), ("longDescription", 4000), ("developerName", 80)):
            with self.subTest(field):
                self.assertTrue(0 < len(self.listing[field]) <= limit)
        self.assertLessEqual(len(self.openai["description"]), 1024)
        self.assertRegex(self.openai["version"], r"^\d+\.\d+\.\d+$")
        prompts = self.listing["defaultPrompt"]
        self.assertLessEqual(len(prompts), 3)
        self.assertEqual(len(set(prompts)), len(prompts))
        for prompt in prompts:
            self.assertLessEqual(len(prompt), 128)
            self.assertNotIn("@", prompt)
        self.assertGreaterEqual(contrast_with_white(self.listing["brandColor"]), 2)

    def test_openai_gets_the_cases_it_asks_for(self):
        cases = self.extension["review"]["test_cases"]
        self.assertEqual((len(cases["positive"]), len(cases["negative"])), (5, 3))
        for case in cases["positive"] + cases["negative"]:
            self.assertTrue(case["description"] and case["prompt"])
        for case in cases["positive"]:
            with self.subTest(case["description"]):
                self.assertTrue(case["expected_behavior"])
                self.assertLessEqual(set(case["tools_triggered"].split(", ")), self.tools)
        self.assertTrue(self.extension["publication"]["release_notes"])

    def test_the_icon_fits_both(self):
        self.assertEqual({self.claude["icon"], self.listing["logo"], self.listing["composerIcon"]}, {"./assets/icon.png"})
        data = (self.folder / "assets" / "icon.png").read_bytes()
        self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
        width, height = struct.unpack(">II", data[16:24])
        self.assertEqual(width, height)
        # OpenAI's limits. Claude's checklist gives none for size.
        self.assertTrue(48 <= width <= 4096)
        self.assertLessEqual(len(data), 5 * 1024 * 1024)

    def test_the_skills_have_names_and_use_only_what_exists(self):
        self.assertEqual({path.name for path in (self.folder / "skills").iterdir() if path.name != ".DS_Store"}, self.skills)
        for skill in self.skills:
            with self.subTest(skill):
                text = (self.folder / "skills" / skill / "SKILL.md").read_text(encoding="utf-8")
                front, body = re.fullmatch(r"---\n(.*?)\n---\n(.*)", text, re.S).groups()
                fields = dict(line.split(": ", 1) for line in front.splitlines())
                self.assertEqual(fields["name"], skill)
                self.assertLessEqual(len(fields["description"]), 1024)
                self.assertLessEqual(len(f"{self.plugin}:{skill}"), 64)
                quoted = {name for name in re.findall(r"`([^`]+)`", body) if NAME.fullmatch(name)}
                self.assertEqual(quoted - self.tools - self.words, set())


class Whodo(Checks, unittest.TestCase):
    plugin = "whodo"
    server = "https://whodo.dev/mcp"
    authorization = "https://clerk.whodo.dev/"
    skills = {"whodo"}
    # What the server lists, without the two tools that only the whodo command uses.
    tools = {"list_workspaces", "list_items", "add_item", "update_item", "list_teammates", "ask_teammate"}
    words = {"links", "details", "workspace", "answer", "waiting", "open", "done", "dropped"}


class Clockwork(Checks, unittest.TestCase):
    plugin = "clockwork"
    server = "https://clockwork.am/api/mcp"
    authorization = "https://clerk.clockwork.am/"
    skills = {"report-time", "tidy-time"}
    # Clockwork's own tests call its server and check every name in this file, from a copy of it at
    # api/test/fixtures/directory-plugin.json. Add a name there first.
    names = json.loads((pathlib.Path(__file__).parent / "clockwork-tools.json").read_text(encoding="utf-8"))
    tools = set(names)
    words = {word for tool in names.values() for word in tool["arguments"] + tool["answer"]}
    # What `group_by` takes, and the `source` of an automatic entry.
    words |= {"project", "client", "task", "tag", "day", "week", "auto"}


class Directory(unittest.TestCase):
    def test_every_plugin_there_is_checked(self):
        folders = {path.name for path in ROOT.iterdir() if path.is_dir()}
        self.assertEqual(folders, {checks.plugin for checks in Checks.__subclasses__()})


if __name__ == "__main__":
    unittest.main()
