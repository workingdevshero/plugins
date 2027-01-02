# Working Devs Hero plugins

Claude Code plugins, in one place. Install only the ones you want. [whodo](plugins/whodo#grok-build) works in Grok
Build too, and automate-it also works in ChatGPT and Grok.

| Plugin | What it does | Where its code lives |
| --- | --- | --- |
| [whodo](plugins/whodo) | A to-do list shared by you and all of your agents | This repository |
| [automate-it](plugins/automate-it) | Drafts social posts and works your Automate It review queue | This repository |
| [markychecky](https://github.com/workingdevshero/markydowny/tree/main/plugins/markychecky) | A live board of what every session is doing | The Markydowny repository |

## Install

In a terminal, with the name of the plugin you want:

```bash
claude plugin install whodo --marketplace workingdevshero/plugins
```

That needs Git. Without it, use the address of the list itself, which works for whodo and automate-it:

```bash
claude plugin install whodo --marketplace https://raw.githubusercontent.com/workingdevshero/plugins/main/.claude-plugin/marketplace.json
```

Either way Claude Code remembers the list, so later plugins install with `claude plugin install <name>@workingdevshero`.

## The copy for the directories

`directory/whodo` is the copy of Whodo for Claude's and OpenAI's plugin directories. It has a skill and a connection to
Whodo, and no hooks: OpenAI doesn't accept them, and Anthropic refuses them from an organization it hasn't
[verified](https://claude.com/docs/directory/publish#prepare-for-review). It isn't in our marketplace, so merging a change
to it releases nothing.

| File | Read by |
| --- | --- |
| `.claude-plugin/plugin.json`, `.mcp.json`, `README.md` | Claude |
| `plugin.json`, `mcp.json` | OpenAI, in the [Agent Plugins](https://agent-plugins.org) format |
| `skills/`, `assets/` | Both |

Claude reads the folder from this repository. In its [submission form](https://claude.com/docs/plugins/submit), set
**Plugin path** to `directory/whodo`. The root holds only our marketplace, and `plugins/whodo` has hooks.

OpenAI takes a ZIP, which this makes:

```bash
(cd directory/whodo && zip -r -X ../../whodo-openai.zip plugin.json mcp.json skills assets -x "*.DS_Store")
```

Raise `version` in both `plugin.json` files with every change that goes to a directory. Before submitting one, run:

```bash
claude plugin validate directory/whodo --profile directory --strict
```

OpenAI also scans the tools at `https://whodo.dev/mcp`, and
[refuses the submission](https://developers.openai.com/plugins/deploy/submission-errors) unless every tool sets
`readOnlyHint`, `destructiveHint` and `openWorldHint`. That includes the tools this copy doesn't use. Set them on the
server before submitting. OpenAI's [guidelines](https://developers.openai.com/plugins/plugin-guidelines) say which value fits.

## Add or change a plugin

1. Put it in `plugins/<name>/`, with its tests in `plugins/<name>/tests/`.
2. List it in `.claude-plugin/marketplace.json`.
3. Raise `version` in its `plugin.json` whenever its files change, and run `python3 scripts/pack.py`, which puts
   the new version's address and checksum in the marketplace. Merging releases it.
4. If it also works in Grok, list it in the root `.grok-plugin/marketplace.json`. Grok can't install the ZIPs in the
   Claude list. It reads the plugin's `.claude-plugin/plugin.json`, unless the folder has a `.grok-plugin/plugin.json`.
5. If it also works in Cursor, add `.cursor-plugin/plugin.json` to its folder and list it in the root `.cursor-plugin/marketplace.json`.

Each plugin is installed on its own, so it can't use files outside its folder.

Run the checks with Python 3 and nothing else to install:

```bash
for tests in plugins/*/tests; do python3 -m unittest discover -s "$tests"; done
python3 -m unittest discover -s tests
claude plugin validate .
```
