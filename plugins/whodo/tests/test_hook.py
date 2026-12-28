"""Tests what Claude Code is told to run, and when. The whodo command has its own tests for the rest."""

import base64
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

PLUGIN = pathlib.Path(__file__).parent.parent
TOOL = "mcp__plugin_whodo_whodo__add_item"
ASK = TOOL.replace("add_item", "ask_teammate")
HOOKS = json.loads((PLUGIN / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]
WINDOWS = sys.platform == "win32"
SH_INSTALL = "curl -fsSL https://whodo.dev/install | sh"
PS_INSTALL = "irm https://whodo.dev/install.ps1 | iex"
REASON = "Whodo: this question goes to a teammate, so it waits for caf\u00e9."
# Shell commands that run whodo ask, and ones that only match the gate's *whodo*ask* without running it.
ASKS = ("whodo ask bob 'is the build green?'", "cd /tmp && Whodo  ask bob hi", "C:\\npm\\whodo.cmd ask bob hi", 'bash -c "whodo ask bob hi"', "echo hi\nwhodo\task bob", '"whodo" ask bob hi', "whodo 'ask' bob hi", 'whodo "ask" bob hi', "'C:\\npm\\whodo.cmd' ask bob hi")
NOT_ASKS = ("cat plugins/whodo/tasks.md", 'git commit -m "whodo: fix task list"', "grep -r whodo . | grep -i task", "whodo-asker run", "whodo askew")


def tool_input(command):
    """What Claude Code hands a PreToolUse hook for a shell command. The description says whodo ask, the command may not."""
    return json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": command, "description": "Not whodo ask"}}).encode("utf-8")


def before(tool):
    """The hooks that could run before a tool. re.search, so this holds whether the matcher is anchored or not."""
    return [hook for entry in HOOKS["PreToolUse"] if re.search(entry["matcher"], tool) for hook in entry["hooks"]]


def every_hook():
    return [hook for entries in HOOKS.values() for entry in entries for hook in entry["hooks"]]


def at_start(source):
    """The hooks that run when a session starts this way. SessionStart matchers here are exact names, split on |."""
    return [hook for entry in HOOKS["SessionStart"] if source in entry["matcher"].split("|") for hook in entry["hooks"]]


GUARDED = [hook for hook in every_hook() if hook not in before(ASK) and hook not in HOOKS["SessionStart"][0]["hooks"] + HOOKS["SessionStart"][1]["hooks"]]
# The hooks on a shell command that could ask a teammate. The rest of GUARDED is adding an item and sending a message.
GATES = before("Bash")
QUIET = [hook for hook in GUARDED if hook not in GATES]


def shells():
    """The shells Claude Code starts a hook's command in, as (name, argv before the command, how to pass it).

    Without "shell" set, that is sh on a Mac or Linux, Git Bash on Windows, or PowerShell on Windows without Git Bash.
    pwsh is tried as well where it is installed: Claude Code prefers it to Windows PowerShell 5.1.
    """
    found = []
    if WINDOWS:
        git = shutil.which("git")
        if git:
            for bash in (pathlib.Path(git).parent.parent / "bin" / "bash.exe", pathlib.Path(git).parent / "bash.exe"):
                if bash.is_file():
                    found.append(("Git Bash", [str(bash), "-c"], "text"))
                    break
        root = os.environ.get("SystemRoot", r"C:\Windows")
        found.append(("Windows PowerShell", [os.path.join(root, "System32", "WindowsPowerShell", "v1.0", "powershell.exe")], "encoded"))
    else:
        found.append(("sh", ["/bin/sh", "-c"], "text"))
    pwsh = shutil.which("pwsh")
    if pwsh:
        found.append(("pwsh", [pwsh], "encoded"))
    return found


def without_whodo(path):
    """PATH without the folders that hold a whodo of this machine's own, so a test can't find it by accident."""
    names = ("whodo", "whodo.exe", "whodo.cmd", "whodo.ps1")
    return os.pathsep.join(folder for folder in path.split(os.pathsep) if folder and not any(os.path.exists(os.path.join(folder, name)) for name in names))


class Shell:
    """Runs a hook's command the way Claude Code does, in a folder of its own, with whodo on the PATH or not."""

    def __init__(self, test, argv, form):
        self.test, self.argv, self.form = test, argv, form
        self.folder = pathlib.Path(tempfile.mkdtemp())
        test.addCleanup(shutil.rmtree, self.folder, True)
        self.bin = self.folder / "bin"
        self.bin.mkdir()
        self.env = dict(os.environ, PATH=os.pathsep.join([str(self.bin), without_whodo(os.environ.get("PATH", ""))]))
        if not WINDOWS:
            self.env.pop("OS", None)
        # So pwsh starts on a Linux box without the ICU library.
        self.env.setdefault("DOTNET_SYSTEM_GLOBALIZATION_INVARIANT", "1")

    def install_whodo(self, exit_code=0):
        """A whodo that records its arguments and input, and answers with JSON that isn't ASCII.

        When it exits non-zero it says why on stderr, as whodo does: Claude Code shows that reason when it denies a command.

        It is this Python under the name whodo, so on Windows it is a real .exe. `whodo hook claude` then runs the file
        named hook in the current folder, with ["hook", "claude"] as its sys.argv.
        """
        executable = pathlib.Path(getattr(sys, "_base_executable", sys.executable))
        if WINDOWS:
            shutil.copy(executable, self.bin / "whodo.exe")
            for library in executable.parent.glob("*.dll"):
                shutil.copy(library, self.bin / library.name)
            self.env["PYTHONHOME"] = sys.base_prefix
        else:
            (self.bin / "whodo").symlink_to(executable)
        (self.folder / "hook").write_text(
            "import json, pathlib, sys\n"
            "pathlib.Path('seen.json').write_text(json.dumps({'args': sys.argv, 'input': sys.stdin.buffer.read().decode('utf-8')}), encoding='utf-8')\n"
            "sys.stdout.buffer.write(json.dumps({'systemMessage': 'caf\\u00e9'}, ensure_ascii=False).encode('utf-8') + b'\\n')\n"
            f"sys.stderr.buffer.write({REASON!r}.encode('utf-8') + b'\\n') if {exit_code} else None\n"
            f"sys.exit({exit_code})\n",
            encoding="utf-8",
        )

    def install_npm_whodo(self):
        """What npm puts on the PATH on Windows: scripts, which a hook can't start without a shell."""
        (self.bin / "whodo").write_text("#!/bin/sh\necho npm\n", encoding="utf-8")
        (self.bin / "whodo.cmd").write_text("@echo npm\r\n", encoding="utf-8")
        (self.bin / "whodo.ps1").write_text("'npm'\r\n", encoding="utf-8")
        if not WINDOWS:
            (self.bin / "whodo").chmod(0o755)
            self.env["OS"] = "Windows_NT"

    def seen(self):
        path = self.folder / "seen.json"
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None

    def run(self, command, stdin=b'{"hook_event_name": "PreToolUse", "cwd": "/caf\xc3\xa9"}'):
        if self.form == "encoded":
            # How Claude Code hands a command to PowerShell.
            argv = self.argv + ["-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-EncodedCommand", base64.b64encode(command.encode("utf-16-le")).decode("ascii")]
        else:
            argv = self.argv + [command]
        result = subprocess.run(argv, input=stdin, capture_output=True, cwd=self.folder, env=self.env, timeout=60)
        self.raw_err = err = result.stderr.decode("utf-8", "replace")
        # Windows PowerShell reports its own start-up ("Preparing modules for first use") as progress records on stderr,
        # as CLIXML. These come from PowerShell, not from the hook, so leave out a block that holds nothing else.
        if err.startswith("#< CLIXML"):
            def progress_only(block):
                return "" if all(f'S="{kind}"' not in block[0] for kind in ("Error", "warning", "information")) else block[0]

            err = re.sub(r"<Objs .*?</Objs>", progress_only, err[len("#< CLIXML"):], flags=re.S).lstrip("\r\n")
        return result.returncode, result.stdout.decode("utf-8"), err


class Hooks(unittest.TestCase):
    def test_a_question_to_a_teammate_starts_whodo_without_a_shell(self):
        # With "args", Claude Code starts the program itself, so nothing but whodo can let a question through.
        (hook,) = before(ASK)
        self.assertEqual((hook["command"], hook["args"]), ("whodo", ["hook", "claude"]))
        self.assertNotIn("shell", hook)

    def test_the_other_hooks_run_whodo_only_when_it_is_there(self):
        self.assertEqual((len(QUIET), len(GATES)), (2, 2))
        for group in (QUIET, GATES):
            for hook in group:
                self.assertEqual(hook["command"], group[0]["command"])
                # No "args" and no "shell": Claude Code picks sh, Git Bash or PowerShell, whichever the machine has.
                self.assertNotIn("args", hook)
                self.assertNotIn("shell", hook)

    def test_no_hook_hides_an_error(self):
        # PowerShell reports a failed line on stderr and goes on, so nothing here needs a catch.
        for hook in every_hook():
            self.assertNotIn("catch", hook["command"])

    def test_each_tool_gets_the_right_check(self):
        for tool in (TOOL, "mcp__whodo-local__add_item", ASK):
            self.assertEqual(len(before(tool)), 1)
        for other in (TOOL.replace("add_item", "update_item"), TOOL + "_later", "mcp__other__add_item"):
            self.assertEqual(before(other), [])

    def test_a_question_is_not_sent_when_the_check_fails(self):
        self.assertEqual(before(ASK)[0]["onFailure"], "block")
        # Other work goes on without whodo. Set, because on Windows without Git Bash a failed hook in a shell blocks otherwise.
        for tool in (TOOL, "Bash", "PowerShell"):
            self.assertTrue(all(hook["onFailure"] == "continue" for hook in before(tool)))

    def test_only_shell_commands_that_could_ask_are_checked(self):
        self.assertEqual({hook["if"] for hook in before("Bash")}, {"Bash(*whodo*ask*)", "PowerShell(*whodo*ask*)"})

    def test_a_message_never_waits_for_whodo(self):
        self.assertTrue(HOOKS["UserPromptSubmit"][0]["hooks"][0]["async"])

    def test_one_check_runs_whenever_a_session_starts(self):
        for source in ("startup", "resume", "clear", "fork", "compact"):
            with self.subTest(source):
                (hook,) = at_start(source)
                self.assertNotIn("args", hook)
                self.assertNotIn("async", hook)
                self.assertLessEqual(hook["timeout"], 10)


class WithoutWhodo(unittest.TestCase):
    def check(self, test):
        for name, argv, form in shells():
            with self.subTest(name):
                test(Shell(self, argv, form), name)

    def test_a_new_session_says_once_what_is_missing_and_how_to_install_it(self):
        def test(shell, name):
            code, out, err = shell.run(at_start("startup")[0]["command"], b'{"hook_event_name": "SessionStart", "source": "startup"}')
            self.assertEqual((code, err), (0, ""))
            answer = json.loads(out)
            install = PS_INSTALL if WINDOWS or name == "pwsh" else SH_INSTALL
            message = answer["systemMessage"]
            for words in ("not installed", "PATH", "machine, folder and session", "cannot ask a teammate", install):
                self.assertIn(words, message)
            context = answer["hookSpecificOutput"]
            self.assertEqual(context["hookEventName"], "SessionStart")
            for words in ("cannot find the whodo command", "is blocked", install, "does not run the installer"):
                self.assertIn(words, context["additionalContext"])

        self.check(test)

    def test_a_compacted_session_reminds_the_agent_but_not_the_person(self):
        def test(shell, name):
            code, out, err = shell.run(at_start("compact")[0]["command"], b'{"hook_event_name": "SessionStart", "source": "compact"}')
            self.assertEqual((code, err), (0, ""))
            answer = json.loads(out)
            self.assertNotIn("systemMessage", answer)
            self.assertIn("does not run the installer", answer["hookSpecificOutput"]["additionalContext"])

        self.check(test)

    def test_adding_an_item_sending_a_message_and_running_a_command_stay_quiet(self):
        def test(shell, name):
            for hook in GUARDED:
                self.assertEqual(shell.run(hook["command"]), (0, "", ""))

        self.check(test)

    def test_whodo_from_npm_counts_as_missing_on_windows(self):
        def test(shell, name):
            shell.install_npm_whodo()
            code, out, err = shell.run(at_start("startup")[0]["command"])
            self.assertEqual((code, err), (0, ""))
            message = json.loads(out)["systemMessage"]
            self.assertIn(PS_INSTALL, message)
            self.assertIn("npm", message)
            for hook in QUIET:
                self.assertEqual(shell.run(hook["command"]), (0, "", ""))
            # The agent's shell could still start the npm whodo, and nothing would show the question first, so it is denied.
            for hook in GATES:
                for command in ASKS:
                    code, out, err = shell.run(hook["command"], tool_input(command))
                    self.assertEqual((code, out), (2, ""), command)
                    for words in ("whodo ask", "npm", "not sent", PS_INSTALL):
                        self.assertIn(words, err)
                # Claude Code runs this hook for any command matching *whodo*ask*, so the rest go ahead.
                for command in NOT_ASKS:
                    self.assertEqual(shell.run(hook["command"], tool_input(command)), (0, "", ""), command)

        self.check(test)


class WithWhodo(unittest.TestCase):
    def check(self, test):
        for name, argv, form in shells():
            with self.subTest(name):
                shell = Shell(self, argv, form)
                shell.install_whodo()
                test(shell)

    def test_a_new_session_says_nothing(self):
        def test(shell):
            for source in ("startup", "compact"):
                self.assertEqual(shell.run(at_start(source)[0]["command"]), (0, "", ""))

        self.check(test)

    def test_the_hooks_hand_whodo_their_input_and_pass_on_its_answer(self):
        def test(shell):
            for hook in GUARDED:
                code, out, _ = shell.run(hook["command"])
                self.assertEqual(code, 0)
                self.assertEqual(json.loads(out), {"systemMessage": "caf\u00e9"})
                self.assertEqual(shell.seen(), {"args": ["hook", "claude"], "input": '{"hook_event_name": "PreToolUse", "cwd": "/caf\u00e9"}'})

        self.check(test)

    def test_the_hooks_pass_on_how_whodo_exited_and_why(self):
        # Exit code 2 denies a shell command that asks a teammate, and Claude Code shows whodo's stderr as the reason,
        # so both have to reach it unchanged: not wrapped by PowerShell as an error record or as CLIXML.
        for name, argv, form in shells():
            with self.subTest(name):
                shell = Shell(self, argv, form)
                shell.install_whodo(exit_code=2)
                for hook in GUARDED:
                    code, _, err = shell.run(hook["command"])
                    self.assertEqual((code, err.replace("\r\n", "\n")), (2, REASON + "\n"), ascii(shell.raw_err))


if __name__ == "__main__":
    unittest.main()
