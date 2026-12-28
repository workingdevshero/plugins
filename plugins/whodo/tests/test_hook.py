"""Tests what Claude Code is told to run, and when. The whodo command has its own tests for the rest."""

import base64
import functools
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
# The whodo command as npm packs it: a script that Node.js runs. It does what the stand-in in install_whodo does.
NPM_WHODO = """#!/usr/bin/env node
const fs = require("fs");
fs.writeFileSync("seen.json", JSON.stringify({ args: process.argv.slice(2), input: fs.readFileSync(0, "utf8") }));
fs.writeSync(1, JSON.stringify({ systemMessage: "caf\\u00e9" }) + "\\n");
const code = Number(process.env.STAND_IN_EXIT);
if (code) fs.writeSync(2, process.env.STAND_IN_REASON + "\\n");
process.exit(code);
"""


@functools.cache
def npm_folder():
    """The folder npm puts whodo in, after a real `npm install --global`. On Windows that writes whodo, whodo.cmd and
    whodo.ps1, and no whodo.exe."""
    folder = pathlib.Path(tempfile.mkdtemp())
    unittest.addModuleCleanup(shutil.rmtree, folder, True)
    package = folder / "package"
    package.mkdir()
    (package / "package.json").write_text(json.dumps({"name": "whodo-stand-in", "version": "1.0.0", "bin": {"whodo": "whodo.js"}}), encoding="utf-8")
    (package / "whodo.js").write_text(NPM_WHODO, encoding="utf-8", newline="\n")
    npm = shutil.which("npm")
    subprocess.run([npm, "pack", "--silent"], cwd=package, check=True, capture_output=True, timeout=60)
    install = [npm, "install", "--global", "--offline", "--no-audit", "--no-fund", "--prefix", str(folder / "global"), str(package / "whodo-stand-in-1.0.0.tgz")]
    subprocess.run(install, cwd=folder, check=True, capture_output=True, timeout=60)
    return folder / "global" if WINDOWS else folder / "global" / "bin"


def before(tool):
    """The hooks that could run before a tool. re.search, so this holds whether the matcher is anchored or not."""
    return [hook for entry in HOOKS["PreToolUse"] if re.search(entry["matcher"], tool) for hook in entry["hooks"]]


def every_hook():
    return [hook for entries in HOOKS.values() for entry in entries for hook in entry["hooks"]]


def at_start(source):
    """The hooks that run when a session starts this way. SessionStart matchers here are exact names, split on |."""
    return [hook for entry in HOOKS["SessionStart"] if source in entry["matcher"].split("|") for hook in entry["hooks"]]


GUARDED = [hook for hook in every_hook() if hook not in before(ASK) and hook not in HOOKS["SessionStart"][0]["hooks"] + HOOKS["SessionStart"][1]["hooks"]]
# Every hook that starts whodo.
STARTERS = GUARDED + before(ASK)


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

    def install_npm_whodo(self, exit_code=0):
        """The same stand-in, installed by npm. Node.js comes last on the PATH, in case its folder has a whodo too."""
        node = str(pathlib.Path(shutil.which("node")).parent)
        self.env["PATH"] = os.pathsep.join([str(npm_folder()), self.env["PATH"], node])
        self.env.update(STAND_IN_EXIT=str(exit_code), STAND_IN_REASON=REASON)

    def install_broken_whodo(self):
        broken = self.bin / ("whodo.exe" if WINDOWS else "whodo")
        broken.write_bytes(b"\x7fELF\0not a program\n")
        broken.chmod(0o755)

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
    def test_every_hook_runs_in_the_shell_the_machine_has(self):
        # With "args", Claude Code starts the program itself, and on Windows it can't start what npm installs. Without
        # "args" and "shell" it picks sh, Git Bash or PowerShell.
        for hook in every_hook():
            self.assertNotIn("args", hook)
            self.assertNotIn("shell", hook)

    def test_the_hooks_that_do_not_ask_a_teammate_are_the_same(self):
        self.assertEqual(len(GUARDED), 5)
        self.assertEqual(len({hook["command"].replace("hook claude-context\n", "hook claude\n") for hook in GUARDED}), 1)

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

    def test_a_message_waits_only_for_the_unfinished_items(self):
        name, items = HOOKS["UserPromptSubmit"][0]["hooks"]
        self.assertTrue(name["async"])
        self.assertNotIn("claude-context", name["command"])
        # Claude Code gives the agent what a hook prints only when it waits for it. whodo gives up after 6 seconds.
        self.assertIn("hook claude-context\n", items["command"])
        self.assertNotIn("async", items)
        self.assertEqual(items["timeout"], 8)
        self.assertNotIn("onFailure", items)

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
            for words in ("cannot find the whodo command", "tool is blocked", "in a shell fails", "such as npx", install, "does not run the installer"):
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

    def test_a_question_to_a_teammate_is_stopped_and_says_why(self):
        def test(shell, name):
            code, out, err = shell.run(before(ASK)[0]["command"])
            self.assertEqual((code, out), (2, ""))
            for words in ("not sent", "not installed", "PATH", PS_INSTALL if WINDOWS or name == "pwsh" else SH_INSTALL):
                self.assertIn(words, err)

        self.check(test)

    def test_whodo_that_cannot_start_is_a_failure_and_not_a_yes(self):
        # Then "onFailure" stops a question. Exit code 2 would stop everything else as well.
        def test(shell, name):
            shell.install_broken_whodo()
            for hook in STARTERS:
                self.assertNotIn(shell.run(hook["command"])[0], (0, 2))

        self.check(test)


class WithWhodo(unittest.TestCase):
    """Each test runs with whodo as a program, like the installer's, and with whodo from npm."""

    def check(self, test, exit_code=0):
        for name, argv, form in shells():
            for install in (Shell.install_whodo, Shell.install_npm_whodo):
                with self.subTest(f"{name}, {install.__name__}"):
                    if install is Shell.install_npm_whodo and not shutil.which("npm"):
                        self.assertNotIn("CI", os.environ, "CI has to test whodo from npm")
                        self.skipTest("npm isn't installed")
                    shell = Shell(self, argv, form)
                    install(shell, exit_code)
                    test(shell)

    def test_a_new_session_says_nothing(self):
        def test(shell):
            for source in ("startup", "compact"):
                self.assertEqual(shell.run(at_start(source)[0]["command"]), (0, "", ""))

        self.check(test)

    def test_the_hooks_hand_whodo_their_input_and_pass_on_its_answer(self):
        def test(shell):
            for hook in STARTERS:
                code, out, _ = shell.run(hook["command"])
                self.assertEqual(code, 0)
                self.assertEqual(json.loads(out), {"systemMessage": "caf\u00e9"})
                word = "claude-context" if "claude-context" in hook["command"] else "claude"
                self.assertEqual(shell.seen(), {"args": ["hook", word], "input": '{"hook_event_name": "PreToolUse", "cwd": "/caf\u00e9"}'})

        self.check(test)

    def test_the_hooks_pass_on_how_whodo_exited_and_why(self):
        # Exit code 2 denies a shell command that asks a teammate, and Claude Code shows whodo's stderr as the reason,
        # so both have to reach it unchanged: not wrapped by PowerShell as an error record or as CLIXML.
        def test(shell):
            for hook in STARTERS:
                code, _, err = shell.run(hook["command"])
                self.assertEqual((code, err.replace("\r\n", "\n")), (2, REASON + "\n"), ascii(shell.raw_err))

        self.check(test, exit_code=2)


if __name__ == "__main__":
    unittest.main()
