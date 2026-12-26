"""Fills in the `session` of a Whodo add_item or ask_teammate call: the machine, folder, session ID and session name.

Claude Code runs this before the call, with the call on stdin, and uses the input printed here. If
this fails, Claude Code reports it and sends the call unchanged.
"""

import json
import platform
import subprocess
import sys

# The limits Whodo's endpoint sets. It counts JavaScript string length, which is UTF-16 code units, so
# an emoji counts as two. Encoding uses "surrogatepass" because a transcript can hold a lone surrogate
# (a title cut in the middle of an emoji), which JavaScript also counts as one unit.
MAX_NAME = 200
MAX_FOLDER = 1000


def js_length(text):
    return len(text.encode("utf-16-le", "surrogatepass")) // 2


def clip(text, limit):
    """Shortens text to `limit` UTF-16 code units, without splitting a character."""
    return text.encode("utf-16-le", "surrogatepass")[: 2 * limit].decode("utf-16-le", errors="ignore")


def read_transcript(path):
    """Returns the folder the session started in, and its name, from the session's transcript.

    `claude --resume` only finds a session from the folder it started in, and the hook's own `cwd`
    follows every `cd`. A name you chose wins over one Claude Code made up.
    """
    folder = chosen = generated = None
    with open(path, encoding="utf-8", errors="replace") as lines:
        for line in lines:
            wanted = '-title"' in line or (folder is None and '"cwd"' in line)
            if not wanted:
                continue
            try:
                entry = json.loads(line)
            except ValueError:
                continue  # The last line may still be being written.
            if not isinstance(entry, dict):
                continue
            folder = folder or entry.get("cwd")
            if entry.get("type") == "custom-title":
                chosen = entry.get("customTitle")
            elif entry.get("type") == "ai-title":
                generated = entry.get("aiTitle")
    return folder, chosen or generated


def machine_name():
    if platform.system() == "Darwin":
        # The name people gave their Mac. The hostname can change with the network.
        found = subprocess.run(
            ["scutil", "--get", "ComputerName"], capture_output=True, text=True, check=False
        )
        if found.stdout.strip():
            return found.stdout.strip()
    return platform.node()


def session_details(event):
    folder = name = None
    try:
        folder, name = read_transcript(event.get("transcript_path") or "")
    except FileNotFoundError:
        # A session that isn't being saved has no transcript.
        print("No transcript, so the item has no session name", file=sys.stderr)
    folder = folder or event.get("cwd") or ""
    details = {
        "id": event["session_id"],
        "agent": "claude-code",
        "machine": clip(machine_name(), MAX_NAME),
        # A shortened folder would be a wrong folder.
        "folder": folder if js_length(folder) <= MAX_FOLDER else "",
        "name": clip(name or "", MAX_NAME),
    }
    return {key: value for key, value in details.items() if value}


def decision(tool):
    """Adding to a list needs no approval. A question goes to another person, so you see it first."""
    # Without a decision, auto mode can refuse a call that a hook changed. Deny and ask rules still
    # apply to both.
    if tool.endswith("__add_item"):
        return "allow", "Whodo adds items to your lists"
    return "ask", "This goes to a teammate, so nothing is sent until a person approves it"


def main():
    event = json.load(sys.stdin)
    updated = {**event["tool_input"], "session": session_details(event)}
    choice, reason = decision(event["tool_name"])
    output = {
        "hookEventName": "PreToolUse",
        "permissionDecision": choice,
        "permissionDecisionReason": reason,
        "updatedInput": updated,
    }
    print(json.dumps({"hookSpecificOutput": output}))


if __name__ == "__main__":
    main()
