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
- **A hook** that runs with each message you send, and shows the agent the items its session added that aren't
  finished, so it closes them when they're done. If the session has added something to Whodo, it sends the session
  ID and gets those items back. Otherwise it sends nothing. Your message never leaves your machine through this
  hook either, and it is sent without the list if Whodo can't be reached. It needs `whodo` 0.4.0 or later; an older
  one does nothing here.

The first hook also approves adding items, so Claude Code doesn't ask you about each one. It approves nothing
else, and your own deny and ask rules still apply. A question goes to another person, so Claude Code
always shows it to you first. That also means an agent running unattended can't ask a teammate.

Another hook looks at each shell command on your machine, and shows you one that runs `whodo ask`. It
leaves every other command alone. A script that runs `whodo ask` inside it isn't caught.

The hooks need the `whodo` command on your `PATH`, from the installer above or from npm. When a session starts
without it, a hook tells you once, with the line that installs it, and tells the agent too. Until you install it,
items are added without those details, and a question to a teammate through MCP is stopped, not sent. A `whodo ask`
in a shell fails, because there is no `whodo` to run it, and the agent is told not to reach it another way, such as
`npx`. The other hooks stay quiet.

They start `whodo` through the shell your system already has: `sh`, Git Bash, or PowerShell on Windows without Git
Bash. They run nothing else and download nothing.

If `whodo` is there but can't start, or takes too long, a question to a teammate through MCP is stopped too. The
hook for shell commands lets the command run then. That needs Claude Code 2.1.295 or later. An older version sends
the question without showing it to you first, so update Claude Code with `claude update`.

## Try it with a local copy of Whodo

Start Whodo, connect to it under the name `whodo-local`, and load the plugin from this folder:

```bash
claude mcp add --transport http whodo-local http://localhost:5173/mcp --header "Authorization: Bearer local-admin"
claude --plugin-dir plugins/whodo
```
