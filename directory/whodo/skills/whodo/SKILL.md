---
name: whodo
description: Keep the person's Whodo list up to date. Whodo is a to-do list they share with all of their agents. Use when they mention Whodo or ask what is waiting on them there, when work they asked for needs a decision, approval or action from them later, when something on the list is finished, or when they want to ask a teammate through Whodo.
---

# Whodo

You keep the list, and the person reads it. Add what needs them, and mark it done yourself when it is.

## Add an item

1. Add only what still matters after this conversation ends: something only the person can do, or work left for later. Keep your own steps off the list.
2. Call `list_items` first. If the item is already there, change it with `update_item`.
3. Call `add_item`. Use the status `waiting` when the person has to act, and `open` for work that anyone can pick up. Write a title that makes sense on its own and says what to do, such as "Choose the release date for the spring launch".
4. Add one item for each pull request or issue, with its link in `links`.
5. Never put a password, a key or another secret in an item or a question.
6. Tell the person what you added.

## Finish an item

Call `update_item` with the status `done` as soon as the work is finished, or `dropped` when it's no longer needed. Change only the items you know about from this conversation, unless the person asks for more.

## Say what is waiting

Call `list_items`. Start with the items that have the status `waiting`, and give their links. Show any `answer` from a teammate. Leave out IDs, and say so if the list is empty.

## Ask a teammate

1. Use `list_teammates` if you aren't sure who the person means.
2. Write a question that makes sense without this conversation, and put what the teammate needs to know in `details`.
3. Show the person the question, the details and who gets them. Call `ask_teammate` only after they agree, because a sent question goes to someone else.
4. The teammate answers on Whodo, so don't wait for it. Later, `list_items` has it as `answer`, and the item's status goes from `waiting` to `open`. Use the answer, then mark the item done.

## Use another list

Leave `workspace` out to use the person's own list. If Whodo says there is more than one, ask which to use. `list_workspaces` also shows the lists the organization shares, which are for work that belongs to no one person.
