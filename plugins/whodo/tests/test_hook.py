"""Tests what the plugin does itself. The whodo command has its own tests for the rest."""

import json
import os
import pathlib
import re
import subprocess
import tempfile
import unittest

PLUGIN = pathlib.Path(__file__).parent.parent
TOOL = "mcp__plugin_whodo_whodo__add_item"


def run(kind, call, installed=True, fails=False):
    """Runs the hook with a stand-in for the whodo command that prints its arguments and its input.

    With fails, the stand-in exits 1 afterwards, and both stdout and stderr are returned."""
    with tempfile.TemporaryDirectory() as folder:
        if installed:
            command = pathlib.Path(folder) / "whodo"
            command.write_text('#!/bin/sh\nprintf "%s|" "$*"\ncat\n' + ("exit 1\n" if fails else ""), encoding="utf-8")
            command.chmod(0o755)
        done = subprocess.run(
            ["/bin/sh", str(PLUGIN / "scripts" / "hook.sh"), kind],
            input=json.dumps(call),
            env={**os.environ, "PATH": f"{folder}:/usr/bin:/bin"},
            capture_output=True,
            text=True,
            check=True,
        )
    return (done.stdout, done.stderr) if fails else done.stdout


class Hook(unittest.TestCase):
    def test_passes_the_call_to_whodo_unchanged(self):
        call = {"tool_input": {"title": 'It\'s "100%" \\n done 💻'}}
        for kind in ("add", "ask"):
            arguments, passed = run(kind, call).split("|", 1)
            self.assertEqual(arguments, "hook claude")
            self.assertEqual(json.loads(passed), call)

    def test_only_checks_shell_commands_that_could_ask(self):
        self.assertIn("whodo ask", run("shell", {"tool_input": {"command": "whodo ask Dana Q"}}))
        self.assertEqual(run("shell", {"tool_input": {"command": "npm test"}}), "")

    def test_without_whodo_a_question_is_still_shown_first(self):
        asked = json.loads(run("ask", {}, installed=False))
        self.assertEqual(asked["hookSpecificOutput"]["permissionDecision"], "ask")
        self.assertIn("not installed", asked["systemMessage"])

    def test_without_whodo_an_item_is_added_without_an_approval(self):
        self.assertEqual(list(json.loads(run("add", {}, installed=False))), ["systemMessage"])
        shell = {"tool_input": {"command": "whodo ask Dana Q"}}
        self.assertEqual(run("shell", shell, installed=False), "")

    def test_a_message_is_only_passed_on_when_the_session_has_a_name(self):
        named = {"hook_event_name": "UserPromptSubmit", "session_title": "Whodo"}
        arguments, passed = run("prompt", named).split("|", 1)
        self.assertEqual(arguments, "hook claude")
        self.assertEqual(json.loads(passed), named)
        self.assertEqual(run("prompt", {"hook_event_name": "UserPromptSubmit"}), "")
        self.assertEqual(run("prompt", named, installed=False), "")

    def test_a_name_that_could_not_be_sent_does_not_fail_the_hook(self):
        # run() checks the exit code, so this also fails if the hook exits non-zero.
        named = {"hook_event_name": "UserPromptSubmit", "session_title": "Whodo"}
        stdout, stderr = run("prompt", named, fails=True)
        self.assertTrue(stdout.startswith("hook claude|"))
        self.assertIn("not sent yet", stderr)


class Matcher(unittest.TestCase):
    def kinds(self, tool):
        hooks = json.loads((PLUGIN / "hooks" / "hooks.json").read_text(encoding="utf-8"))
        # re.search, so this holds whether Claude Code anchors the matcher or not.
        return [
            entry["hooks"][0]["args"][1]
            for entry in hooks["hooks"]["PreToolUse"]
            if re.search(entry["matcher"], tool)
        ]

    def test_each_tool_gets_the_right_check(self):
        self.assertEqual(self.kinds(TOOL), ["add"])
        self.assertEqual(self.kinds("mcp__whodo-local__add_item"), ["add"])
        self.assertEqual(self.kinds(TOOL.replace("add_item", "ask_teammate")), ["ask"])
        self.assertEqual(self.kinds("Bash"), ["shell"])
        for other in (TOOL.replace("add_item", "update_item"), TOOL + "_later", "mcp__other__add_item"):
            self.assertEqual(self.kinds(other), [])


if __name__ == "__main__":
    unittest.main()
