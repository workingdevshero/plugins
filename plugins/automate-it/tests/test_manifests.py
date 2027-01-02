import json
import pathlib
import unittest

FOLDER = pathlib.Path(__file__).parent.parent


def load(path):
    return json.loads((FOLDER / path).read_text(encoding="utf-8"))


class Manifests(unittest.TestCase):
    def setUp(self):
        self.claude = load(".claude-plugin/plugin.json")
        self.chatgpt = load("plugin.json")
        self.cursor = load(".cursor-plugin/plugin.json")

    def test_every_manifest_says_the_same(self):
        for field in ("name", "version", "description", "homepage", "repository", "license", "keywords"):
            for client, manifest in (("chatgpt", self.chatgpt), ("cursor", self.cursor)):
                with self.subTest(field, client=client):
                    self.assertEqual(manifest[field], self.claude[field])
        self.assertEqual(self.chatgpt["author"], self.claude["author"])
        self.assertEqual(self.cursor["author"]["name"], self.claude["author"]["name"])

    def test_the_chatgpt_listing_has_the_same_links(self):
        listing = self.chatgpt["extensions"]["com.openai"]["interface"]
        self.assertEqual(listing["supportURL"], self.claude["supportUrl"])
        self.assertEqual(listing["privacyPolicyURL"], self.claude["privacyPolicyUrl"])
        self.assertEqual(listing["termsOfServiceURL"], self.claude["termsOfServiceUrl"])

    def test_every_client_connects_to_the_same_server(self):
        servers = [load(name)["mcpServers"]["automate-it"]["url"] for name in (".mcp.json", "mcp.json")]
        self.assertEqual(servers, ["https://api.automate.it.com/mcp"] * 2)

    def test_cursor_uses_the_plain_connector(self):
        # mcp.json is for ChatGPT. Cursor's docs say it is the default there, so the manifest names the other one.
        self.assertEqual(self.cursor["mcpServers"], "./.mcp.json")
        self.assertEqual(load(self.cursor["mcpServers"])["mcpServers"]["automate-it"]["type"], "http")

    def test_the_icons_are_there_and_the_same(self):
        icon = (FOLDER / self.cursor["logo"]).read_bytes()
        self.assertEqual(icon, (FOLDER / ".claude-plugin" / "icon.png").read_bytes())


if __name__ == "__main__":
    unittest.main()
