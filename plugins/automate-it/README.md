# Automate It for Claude, ChatGPT and Grok

Tell Claude "post about what we just shipped" and a draft for each platform you pick lands in your Automate It review queue, written to your workspace's house style and waiting for your approval.

[Automate It](https://automate.it.com) schedules and publishes social posts, and by default holds each one for a person's approval first. This plugin connects Claude to your Automate It workspace and teaches it how the workspace runs: every post is a task, and a person approves a task before it publishes.

## What you can ask for

- "Turn this conversation into a LinkedIn post and an X thread."
- "What's waiting for review?"
- "Approve the first two and send the third back. The hook is too long."
- "Schedule everything I approved for the next open slots."
- "Set up a recap post every Friday at 9 AM."

## What the plugin contains

| Part | What it does |
|---|---|
| Connector | Adds the Automate It MCP server at `https://api.automate.it.com/mcp`. |
| `guide` skill | The task lifecycle, the review gate, media uploads and the rules for deleting. Claude loads it whenever a request involves Automate It. |
| `post` skill | Drafts one post per platform from your words, a document, a link or the current conversation, then submits the drafts for review. |
| `review` skill | Walks the review queue with you and approves, rejects, schedules or skips each task on your decision. |

In Claude Code you can also run the skills by name: `/automate-it:post` and `/automate-it:review`.

## Setup

The steps are the same in every client. [Which client reads what](#which-client-reads-what) lists the files each one uses.

1. Install the plugin. In Claude Code:

   ```sh
   claude plugin install automate-it --marketplace workingdevshero/plugins
   ```

2. The first time the assistant uses an Automate It tool, sign in with your Automate It account. The connector uses OAuth, so there is no API key to copy.
3. Connect the accounts you publish to in Automate It. The assistant can only post to platforms the workspace has connected.

You need an Automate It account. New accounts start with a 7-day Free Trial.

To try the plugin from a local checkout in Claude Code:

```sh
claude --plugin-dir plugins/automate-it
```

## What the plugin runs and sends

The plugin contains no scripts, hooks or executables. Its files are three manifests (one for Claude and Grok, one for ChatGPT and one for Cursor), two connector entries pointing at the same server, two copies of the icon, this README, a license and three skill files.

The connector sends requests to `https://api.automate.it.com/mcp`, signed in as you. The assistant can do what your workspace role allows: read tasks, content, files and connected platforms, create and edit tasks and content, and approve, schedule and publish when your role permits it. The skills tell the assistant to approve, schedule or publish only when you ask.

Text you ask the assistant to post is sent to Automate It as task content. When you attach a file, the assistant uploads it to your workspace's storage through an upload link that Automate It issues.

## Which client reads what

Every client gets the same three skills and the same connector.

| File | Read by |
|---|---|
| `.claude-plugin/`, `.mcp.json` | Claude and Grok |
| `plugin.json`, `mcp.json`, `assets/icon.png` | ChatGPT ([Agent Plugins](https://agent-plugins.org) format) |
| `.cursor-plugin/plugin.json`, `.mcp.json`, `assets/icon.png` | Cursor |
| `skills/` | All of them |

The ChatGPT connector signs in with OAuth through dynamic client registration, so the package holds no client ID or secret.

The three manifests share their version, description, links and keywords. Change them together: the tests in `tests/` fail when they differ.

### Building the ChatGPT ZIP

ChatGPT's listing is an uploaded ZIP. From this folder:

```sh
rm -f ~/Desktop/automate-it-chatgpt-plugin.zip
zip -r -X ~/Desktop/automate-it-chatgpt-plugin.zip plugin.json mcp.json skills assets LICENSE -x '*.DS_Store'
```

Upload it to the existing plugin in OpenAI's dashboard with **Upload new version**.

The ZIP leaves out:

- `README.md`: it mentions the Free Trial, and the ChatGPT guidelines forbid promoting trials.
- `.claude-plugin/`, `.cursor-plugin/` and `.mcp.json`: with them in, the upload would hold several manifests and two MCP configs.

## Links

- Documentation: https://docs.automate.it.com
- Connect Claude without the plugin: https://docs.automate.it.com/connect/claude
- Privacy policy: https://automate.it.com/privacy
- Terms: https://automate.it.com/terms
- Support: https://automate.it.com/contact

## License

MIT. See [LICENSE](LICENSE).
