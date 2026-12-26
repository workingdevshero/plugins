# Working Devs Hero plugins

Claude Code plugins, in one place. Install only the ones you want.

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

That also adds this repository to Claude Code, so later plugins install with
`claude plugin install <name>@workingdevshero`.

## Add or change a plugin

1. Put it in `plugins/<name>/`, with its tests in `plugins/<name>/tests/`.
2. List it in `.claude-plugin/marketplace.json`.
3. Raise `version` in its `plugin.json` whenever its files change. People who already installed it only
   get new files when the version changes.

Each plugin is installed on its own, so it can't use files outside its folder.

Run the checks with Python 3 and nothing else to install:

```bash
for tests in plugins/*/tests; do python3 -m unittest discover -s "$tests"; done
python3 -m unittest discover -s tests
claude plugin validate .
```
