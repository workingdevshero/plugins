# whodo

Connects Claude Code to [Whodo](https://whodo.dev), a to-do list shared by you and all of your agents.

Install the `whodo` command. On a Mac or Linux:

```bash
curl -fsSL https://whodo.dev/install | sh
```

On Windows, in PowerShell:

```powershell
irm https://whodo.dev/install.ps1 | iex
```

Then add this plugin and sign in:

```bash
whodo setup claude
```

In a session, `/plugin install whodo --marketplace workingdevshero/plugins` adds only the plugin, and needs Git.

Last, run `/mcp` in a new session and sign in to Whodo there too. The rest of this needs no Git, Node.js or Python.

## What it runs and sends

- **A connection** to `https://whodo.dev/mcp`, signed in as you. Set `WHODO_URL` to use another copy.
- **A hook** that runs before an agent adds an item or asks a teammate, through MCP. It fills in the machine's name, the folder the
  session started in, the session ID and the session name, so you can get back to that session. It
  reads the folder and the name from the session's transcript on your machine, and sends nothing else
  from it.
- **A hook** that runs with each message you send, for `/rename`. If the session has added something to Whodo
  and you have renamed it since, it sends the session ID and the new name. Otherwise it sends nothing. Your
  message never leaves your machine through this hook.

The first hook also approves adding items, so Claude Code doesn't ask you about each one. It approves nothing
else, and your own deny and ask rules still apply. A question goes to another person, so Claude Code
always shows it to you first. That also means an agent running unattended can't ask a teammate.

Another hook looks at each shell command on your machine, and shows you one that runs `whodo ask`. It
leaves every other command alone. A script that runs `whodo ask` inside it isn't caught.

The hooks need the `whodo` command on your `PATH`. On Windows that has to be the `whodo.exe` from the installer
above, because Claude Code can't start the one from npm without a shell. When a session starts without it, a
hook tells you once, with the line that installs it, and tells the agent too. Until you install it, items are
added without those details and agents can't ask a teammate. The other hooks stay quiet: they run through the
shell your system already has (`sh`, Git Bash, or PowerShell on Windows without Git Bash), and only start `whodo`
when it is there. That check runs no other program and downloads nothing. The hook for a question to a teammate
still starts `whodo` directly, so when it's missing the question is stopped, not sent. On Windows with only the
`whodo` from npm, a shell command that runs `whodo ask` is stopped too, because the agent's shell could still start
that one and nothing would show you the question first.

Stopping a question when `whodo` is missing or can't start needs Claude Code 2.1.295 or later. An older version
ignores that setting, so there a question to a teammate goes ahead without being shown to you first. Update
Claude Code with `claude update`.

## Try it with a local copy of Whodo

Start Whodo, connect to it under the name `whodo-local`, and load the plugin from this folder:

```bash
claude mcp add --transport http whodo-local http://localhost:5173/mcp --header "Authorization: Bearer local-admin"
claude --plugin-dir plugins/whodo
```
