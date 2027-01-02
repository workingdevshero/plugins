# Clockwork

[Clockwork](https://clockwork.am) records the time you spend on your computer and works out your hours from it, so there is no timer to start or stop. This plugin lets an agent answer questions about that time and tidy it up.

## Examples

- "What did I work on last week?"
- "How many hours did I work for Northwind in March?"
- "Help me sort my uncategorized time."
- "My last entry yesterday really ended at 4:30. Please fix it."

## Set it up

1. Install the plugin.
2. Connect Clockwork and sign in when you're asked. In Claude Code, run `/mcp` and choose clockwork. You can make an account there if you don't have one.

## What it doesn't record

The plugin records nothing by itself. Your time reaches Clockwork in two other ways:

- **Time on your computer** comes from the [desktop app](https://clockwork.am/download) for macOS and Windows.
- **Claude Code sessions** come from Clockwork's command line tool. [Install it](https://clockwork.am/setup), then run `clockwork hooks install claude`, which adds the hooks that record each session. That also connects Claude Code to Clockwork, so there this plugin adds only its skills.

## What it runs and sends

The plugin runs nothing on your computer. It has two skills, which are instructions for the agent, and a connection to `https://clockwork.am/api/mcp`, signed in as you.

Through that connection the agent can read your entries, reports, clients, projects, categories, rules and settings, and the apps and window titles the desktop app recorded. What it reads becomes part of your conversation with it. It can also change them: add, correct and delete entries, sort time, and edit clients, projects and rules. The skills tell it to ask you before it deletes something or changes many entries. Agents can make mistakes, so check what yours did. A deleted entry can't be brought back.

Your conversation isn't sent to Clockwork, only what the agent writes in a change, such as a note on an entry.

Older time and amounts of money depend on your Clockwork plan. The agent says so when something is left out.

## If something doesn't work

- **The agent has no Clockwork tools, or says you aren't signed in.** Connect Clockwork again and sign in. In Claude Code, run `/mcp`, choose clockwork and sign in.
- **There are no hours.** Install the desktop app and sign in to the same account. It starts from then, so earlier days stay empty.
- **Nothing is uncategorized.** Time is listed there only for clients that have categories.

To disconnect an agent, open Settings in Clockwork, then Computers and agents.

[Help](https://clockwork.am/help) has more, and says how to reach us.

[Docs](https://clockwork.am/docs) · [Privacy](https://clockwork.am/privacy) · [Terms](https://clockwork.am/terms)
