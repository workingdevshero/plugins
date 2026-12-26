import json
import pathlib
import re
import subprocess
import tempfile
import unittest

PLUGIN = pathlib.Path(__file__).parent.parent
TOOL = "mcp__plugin_whodo_whodo__add_item"


def run(transcript=None, tool_input=None, **event):
    """Runs the hook the way Claude Code does, and returns the input it asks for."""
    with tempfile.TemporaryDirectory() as folder:
        path = pathlib.Path(folder) / "transcript.jsonl"
        if transcript is not None:
            path.write_text("\n".join(transcript), encoding="utf-8")
        call = {
            "session_id": "abc-123",
            "tool_name": TOOL,
            "cwd": "/code/now",
            "transcript_path": str(path),
            "tool_input": tool_input or {"title": "Ship it"},
            **event,
        }
        done = subprocess.run(
            ["sh", str(PLUGIN / "scripts" / "add-session.sh")],
            input=json.dumps(call),
            capture_output=True,
            text=True,
            check=True,
        )
    return json.loads(done.stdout)["hookSpecificOutput"]


def title(kind, field, value):
    return json.dumps({"type": kind, field: value})


START = json.dumps({"type": "user", "cwd": "/code/start"})


class AddSession(unittest.TestCase):
    def test_adds_the_session_and_keeps_the_rest(self):
        output = run([START], {"title": "Ship it", "status": "waiting"})
        self.assertEqual(output["permissionDecision"], "allow")
        updated = output["updatedInput"]
        self.assertEqual((updated["title"], updated["status"]), ("Ship it", "waiting"))
        self.assertEqual(updated["session"]["id"], "abc-123")
        self.assertEqual(updated["session"]["agent"], "claude-code")
        self.assertTrue(updated["session"]["machine"])

    def test_shows_you_a_question_before_it_goes_to_a_teammate(self):
        asked = {"teammate": "Dana", "question": "Ship it?"}
        output = run([START], asked, tool_name=TOOL.replace("add_item", "ask_teammate"))
        self.assertEqual(output["permissionDecision"], "ask")
        self.assertEqual(output["updatedInput"]["question"], "Ship it?")
        self.assertEqual(output["updatedInput"]["session"]["id"], "abc-123")

    def test_uses_the_folder_the_session_started_in(self):
        moved = json.dumps({"type": "user", "cwd": "/code/later"})
        self.assertEqual(run([START, moved])["updatedInput"]["session"]["folder"], "/code/start")

    def test_prefers_the_newest_name_a_person_chose(self):
        names = [
            title("custom-title", "customTitle", "Old"),
            title("custom-title", "customTitle", "Whodo"),
            title("ai-title", "aiTitle", "Generated"),
        ]
        self.assertEqual(run([START, *names])["updatedInput"]["session"]["name"], "Whodo")
        self.assertEqual(run([START, names[2]])["updatedInput"]["session"]["name"], "Generated")

    def test_replaces_a_session_the_agent_made_up(self):
        made_up = {"title": "A", "session": {"id": "fake", "agent": "x"}}
        self.assertEqual(run([START], made_up)["updatedInput"]["session"]["id"], "abc-123")

    def test_works_with_a_half_written_line_or_no_transcript(self):
        self.assertEqual(
            run([START, '{"type": "ai-title", "aiTi'])["updatedInput"]["session"]["folder"],
            "/code/start",
        )
        session = run()["updatedInput"]["session"]
        self.assertEqual(session["folder"], "/code/now")
        self.assertNotIn("name", session)

    def test_stays_within_the_limits_of_the_endpoint(self):
        long_folder = json.dumps({"type": "user", "cwd": "/" + "a" * 1000})
        long_name = title("custom-title", "customTitle", "n" * 500)
        session = run([long_folder, long_name])["updatedInput"]["session"]
        self.assertNotIn("folder", session)
        self.assertEqual(len(session["name"]), 200)

    def test_counts_length_the_way_the_endpoint_does(self):
        # An emoji is one character in Python but two UTF-16 code units in JavaScript.
        def units(text):
            return len(text.encode("utf-16-le")) // 2

        long_folder = json.dumps({"type": "user", "cwd": "/" + "\U0001f4bb" * 500})
        long_name = title("custom-title", "customTitle", "n" + "\U0001f4bb" * 150)
        session = run([long_folder, long_name])["updatedInput"]["session"]
        self.assertNotIn("folder", session)
        self.assertEqual(units(session["name"]), 199)  # The emoji that would be split is dropped.
        self.assertEqual(session["name"], "n" + "\U0001f4bb" * 99)

    def test_handles_a_title_cut_in_the_middle_of_an_emoji(self):
        # json.loads keeps a lone surrogate, and a strict UTF-16 encode would crash on it.
        cut = '{"type": "ai-title", "aiTitle": "ab\\ud83d"}'
        cut_folder = '{"type": "user", "cwd": "/code/\\ud83d"}'
        session = run([cut_folder, cut])["updatedInput"]["session"]
        self.assertEqual(session["name"], "ab")
        self.assertEqual(session["folder"], "/code/\ud83d")


class Matcher(unittest.TestCase):
    def test_only_new_items_and_questions_are_changed(self):
        hooks = json.loads((PLUGIN / "hooks" / "hooks.json").read_text(encoding="utf-8"))
        matcher = hooks["hooks"]["PreToolUse"][0]["matcher"]
        # re.search, so this holds whether Claude Code anchors the matcher or not.
        self.assertTrue(re.search(matcher, TOOL))
        self.assertTrue(re.search(matcher, "mcp__whodo-local__add_item"))
        self.assertTrue(re.search(matcher, TOOL.replace("add_item", "ask_teammate")))
        self.assertFalse(re.search(matcher, TOOL.replace("add_item", "update_item")))
        self.assertFalse(re.search(matcher, TOOL + "_later"))
        self.assertFalse(re.search(matcher, "mcp__other__add_item"))


if __name__ == "__main__":
    unittest.main()
