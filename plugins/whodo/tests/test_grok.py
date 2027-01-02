"""Tests the hooks Grok Build runs. Grok reads .grok-plugin/plugin.json first, so it never runs the ones for Claude Code."""

import json
import re
import unittest

from test_hook import HOOKS as CLAUDE
from test_hook import PLUGIN, PS_INSTALL, SH_INSTALL, WINDOWS, Shell, shells

MANIFEST = json.loads((PLUGIN / ".grok-plugin" / "plugin.json").read_text(encoding="utf-8"))
HOOKS = json.loads((PLUGIN / MANIFEST["hooks"]).read_text(encoding="utf-8"))["hooks"]
# A hook that sets "if" doesn't run in Grok, and every session says so. The others are ignored, and say so too.
UNREAD = {"if", "async", "asyncRewake", "shell", "statusMessage", "headers", "continueOnBlock"}


def command(hooks, event, index):
    return hooks[event][index]["hooks"][-1]["command"]


class Grok(unittest.TestCase):
    def test_the_manifest_is_the_one_for_claude_code_with_its_own_hooks(self):
        claude = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        self.assertEqual({key: value for key, value in MANIFEST.items() if key != "hooks"}, claude)

    def test_only_what_grok_can_use_is_there(self):
        self.assertEqual(set(HOOKS), {"SessionStart", "PreToolUse", "UserPromptSubmit"})
        # Grok gives the agent nothing that a hook prints when a person sends a message, so only the one for renames is there.
        self.assertEqual([len(entry["hooks"]) for entry in HOOKS["UserPromptSubmit"]], [1])
        for entries in HOOKS.values():
            for entry in entries:
                for hook in entry["hooks"]:
                    self.assertFalse(UNREAD & set(hook))

    def test_the_checks_are_the_same_as_in_claude_code(self):
        for index in range(3):
            self.assertEqual(command(HOOKS, "PreToolUse", index), command(CLAUDE, "PreToolUse", index).replace("hook claude\n", "hook grok\n"))
        rename = CLAUDE["UserPromptSubmit"][0]["hooks"][0]["command"]
        self.assertEqual(command(HOOKS, "UserPromptSubmit", 0), rename.replace("hook claude\n", "hook grok\n"))

    def test_each_tool_gets_the_right_check(self):
        add, ask, shell = HOOKS["PreToolUse"]
        for server in ("whodo", "whodo-local"):
            self.assertRegex(f"{server}__add_item", add["matcher"])
            self.assertRegex(f"{server}__ask_teammate", ask["matcher"])
        for other in ("other__add_item", "whodo__update_item", "whodo__add_item_later"):
            self.assertIsNone(re.search(add["matcher"], other))
            self.assertIsNone(re.search(ask["matcher"], other))
        # Grok's own name for it is run_terminal_command, and "Bash" matches that.
        self.assertEqual(shell["matcher"], "Bash")

    def test_a_question_is_not_sent_when_the_check_fails(self):
        self.assertEqual([{hook["onFailure"] for hook in entry["hooks"]} for entry in HOOKS["PreToolUse"]], [{"continue"}, {"block"}, {"continue"}])

    def test_a_person_sees_a_question_first_even_with_an_older_whodo(self):
        # whodo before 0.5.0 knows no Grok tool, so it says nothing, and Grok would send the question.
        first = HOOKS["PreToolUse"][1]["hooks"][0]
        for name, argv, form in shells():
            with self.subTest(name):
                code, out, err = Shell(self, argv, form).run(first["command"])
                self.assertEqual((code, err), (0, ""))
                self.assertEqual(json.loads(out)["decision"], "ask")

    def test_a_new_session_says_what_is_missing_and_how_to_install_it(self):
        for name, argv, form in shells():
            with self.subTest(name):
                shell = Shell(self, argv, form)
                code, out, err = shell.run(command(HOOKS, "SessionStart", 0), b'{"hook_event_name": "SessionStart", "source": "new"}')
                self.assertEqual((code, err), (0, ""))
                message = json.loads(out)["systemMessage"]
                install = PS_INSTALL if WINDOWS or name == "pwsh" else SH_INSTALL
                # Grok cuts the notice a little after this.
                self.assertIn(install, message[:250])
                shell.install_whodo()
                self.assertEqual(shell.run(command(HOOKS, "SessionStart", 0)), (0, "", ""))


if __name__ == "__main__":
    unittest.main()
