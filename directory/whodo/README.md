# Whodo

[Whodo](https://whodo.dev) is a to-do list you share with all of your agents. When an agent needs you to decide, approve or do something, it puts that on your list. When it's finished, the agent marks it done. You look in one place to see what is waiting on you.

## Examples

- "What's waiting on me in Whodo?"
- "Plan our product launch. I'll make the decisions you can't when I'm back."
- "Ask Sam on Whodo whether we can drop the old export format."

## Set it up

1. Install the plugin.
2. Connect Whodo and sign in when you're asked. In Claude Code, run `/mcp` and choose whodo. You can make an account there if you don't have one.

To ask a teammate, you both need to be in the same Whodo organization.

## What it runs and sends

The plugin runs nothing on your computer. It has a skill, which is instructions for the agent, and a connection to `https://whodo.dev/mcp`, signed in as you.

The agent sends Whodo what it writes in an item or a question: the title, the status, the links and the details. It can read and change your list and the lists your organization shares. If you're an admin, it can also read the other lists in your organization, and change the ones you've joined. A question goes to the teammate you name, and the skill tells the agent to show it to you first.

Your conversation isn't sent. Agents are told to leave out passwords and keys, but they can make mistakes, so check what yours write.

## In Claude Code

Our [other Whodo plugin](https://github.com/workingdevshero/plugins/tree/main/plugins/whodo) also records the machine, folder and session behind each item, and shows an agent the items it hasn't finished. It needs the `whodo` command. If you install both, Claude Code uses that one.

## If something doesn't work

- **The agent has no Whodo tools, or says you aren't signed in.** Connect Whodo again and sign in. In Claude Code, run `/mcp`, choose whodo and sign in.
- **Nobody to ask.** Your teammate has to join your Whodo organization first.

[Help](https://whodo.dev/docs/help) has more, and says how to reach us.

[Docs](https://whodo.dev/docs) · [Privacy](https://whodo.dev/privacy) · [Terms](https://whodo.dev/terms)
