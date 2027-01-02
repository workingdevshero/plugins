# Working Devs Hero plugins

Claude Code plugins, in one place. Install only the ones you want. [whodo](plugins/whodo#grok-build) works in Grok
Build too.

| Plugin | What it does | Where its code lives |
| --- | --- | --- |
| [whodo](plugins/whodo) | A to-do list shared by you and all of your agents | This repository |
| [automate-it](https://github.com/workingdevshero/automate-it-plugin) | Drafts social posts and works your Automate It review queue | Its own repository |
| [markychecky](https://github.com/workingdevshero/markydowny/tree/main/plugins/markychecky) | A live board of what every session is doing | The Markydowny repository |

## Install

In a terminal, with the name of the plugin you want:

```bash
claude plugin install whodo --marketplace workingdevshero/plugins
```

That needs Git. Without it, use the address of the list itself, which works for whodo:

```bash
claude plugin install whodo --marketplace https://raw.githubusercontent.com/workingdevshero/plugins/main/.claude-plugin/marketplace.json
```

Either way Claude Code remembers the list, so later plugins install with `claude plugin install <name>@workingdevshero`.

## The copies for the directories

`directory/` has the copies of Whodo and Clockwork for other people's plugin directories: Claude's, OpenAI's and Grok's.
Each has skills and a connection to its server, and no hooks: OpenAI doesn't accept them, and Anthropic refuses them from
an organization it hasn't [verified](https://claude.com/docs/directory/publish#prepare-for-review). They aren't in our
marketplace, so merging a change to one releases nothing.

| File | Read by |
| --- | --- |
| `.claude-plugin/plugin.json`, `.mcp.json`, `README.md` | Claude |
| `plugin.json`, `mcp.json` | OpenAI and Grok, in the [Agent Plugins](https://agent-plugins.org) format |
| `skills/`, `assets/` | All of them |

Claude reads the folder from this repository. In its [submission form](https://claude.com/docs/plugins/submit), set
**Plugin path** to `directory/whodo` or `directory/clockwork`. The root holds only our marketplace, and `plugins/whodo` has
hooks.

OpenAI takes a ZIP, which this makes:

```bash
name=clockwork
(cd "directory/$name" && zip -r -X "../../$name-openai.zip" plugin.json mcp.json skills assets -x "*.DS_Store")
```

Raise `version` in both `plugin.json` files with every change that goes to a directory. Before submitting one, run:

```bash
claude plugin validate directory/clockwork --profile directory --strict
grok plugin validate directory/clockwork
```

OpenAI also scans the tools on each server, and
[refuses the submission](https://developers.openai.com/plugins/deploy/submission-errors) unless every tool sets
`readOnlyHint`, `destructiveHint` and `openWorldHint`. That includes the tools these copies don't use. Set them on the
server before submitting. OpenAI's [guidelines](https://developers.openai.com/plugins/plugin-guidelines) say which value fits.

Clockwork's skills may name only the tools, arguments and answer fields in `tests/clockwork-tools.json`. Clockwork's own
tests check the same list against its server, so a name can't change there while this plugin still uses it. To use a new
one, add it to Clockwork's copy first (`api/test/fixtures/directory-plugin.json`).

## Add or change a plugin

1. Put it in `plugins/<name>/`, with its tests in `plugins/<name>/tests/`.
2. List it in `.claude-plugin/marketplace.json`.
3. Raise `version` in its `plugin.json` whenever its files change, and run `python3 scripts/pack.py`, which puts
   the new version's address and checksum in the marketplace. Merging releases it.

Each plugin is installed on its own, so it can't use files outside its folder.

Run the checks with Python 3 and nothing else to install:

```bash
for tests in plugins/*/tests; do python3 -m unittest discover -s "$tests"; done
python3 -m unittest discover -s tests
claude plugin validate .
```
