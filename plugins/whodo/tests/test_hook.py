"""Tests what Claude Code is told to run, and when. The whodo command has its own tests for the rest."""

import json
import pathlib
import re
import unittest

PLUGIN = pathlib.Path(__file__).parent.parent
TOOL = "mcp__plugin_whodo_whodo__add_item"
HOOKS = json.loads((PLUGIN / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]


def before(tool):
    """The hooks that could run before a tool. re.search, so this holds whether the matcher is anchored or not."""
    return [hook for entry in HOOKS["PreToolUse"] if re.search(entry["matcher"], tool) for hook in entry["hooks"]]


class Hooks(unittest.TestCase):
    def test_every_hook_starts_whodo_without_a_shell_or_a_script(self):
        # With "args", Claude Code starts the program itself. A Windows machine may have no sh, and no Git Bash.
        for entries in HOOKS.values():
            for entry in entries:
                for hook in entry["hooks"]:
                    self.assertEqual((hook["command"], hook["args"]), ("whodo", ["hook", "claude"]))
                    self.assertNotIn("shell", hook)

    def test_each_tool_gets_the_right_check(self):
        for tool in (TOOL, "mcp__whodo-local__add_item", TOOL.replace("add_item", "ask_teammate")):
            self.assertEqual(len(before(tool)), 1)
        for other in (TOOL.replace("add_item", "update_item"), TOOL + "_later", "mcp__other__add_item"):
            self.assertEqual(before(other), [])

    def test_a_question_is_not_sent_when_the_check_fails(self):
        self.assertEqual(before(TOOL.replace("add_item", "ask_teammate"))[0]["onFailure"], "block")
        # Other work goes on without whodo.
        for tool in (TOOL, "Bash", "PowerShell"):
            self.assertTrue(all("onFailure" not in hook for hook in before(tool)))

    def test_only_shell_commands_that_could_ask_are_checked(self):
        self.assertEqual({hook["if"] for hook in before("Bash")}, {"Bash(*whodo*ask*)", "PowerShell(*whodo*ask*)"})

    def test_a_message_never_waits_for_whodo(self):
        self.assertTrue(HOOKS["UserPromptSubmit"][0]["hooks"][0]["async"])


if __name__ == "__main__":
    unittest.main()
