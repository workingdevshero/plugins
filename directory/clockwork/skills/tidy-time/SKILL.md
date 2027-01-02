---
name: tidy-time
description: Sort and correct time recorded in Clockwork, which tracks a person's hours automatically. Use when they want to sort uncategorized time, put entries in the right project or category, make a rule that sorts time, add time that was missed, or change, split or delete an entry.
---

# Tidy time

These are the person's records, and they may bill from them. Change only what they asked for, and never make up a time, a project or a note.

## Before you change anything

- Find the entry first, and read its times in the `timezone` from `get_settings`. If more than one fits, ask which.
- Whenever you call `list_entries`, pass the day as `from` and `to` and a `limit` of 200. If the answer has a `nextCursor`, call it again with that as `cursor` until there is none. Only then choose an entry.
- For a client they name, find the ID with `list_clients`. For a project, find it with `list_projects`, where `clientId` says whose it is. If more than one fits, ask which.
- One clear correction they spelled out, such as "that call ended at 4:30", needs no second question.
- Ask before you delete anything, change more than one entry, merge projects, or save or delete a rule. Say how many entries, and how much time and which dates as far as the tools tell you, and wait for a yes.
- If a tool refuses because a period is locked, tell them. Don't unlock it or work around it.
- Afterward, say what changed, with the old and new values.

## Sort uncategorized time

Uncategorized time isn't a mistake, and nobody has to sort it.

1. Call `list_needs_category`, with `clientId`, `from` and `to` if they named a client or dates. Time is listed only for clients that have categories.
2. Each client has its own categories. If they named a client, call `list_categories` with its ID. If not, find the `clientId` of each group's `projectId` in `list_projects` with `includeArchived`, and call `list_categories` once for each client. Choose only from that client's categories, by the `name`. If the answer also says what belongs in a category, go by that.
3. Show each of the `groups` with the category you would choose, and say when you aren't sure. Give its time and dates if the answer has them, and if not, only how many entries it has.
4. A `suggestion` is a category that doesn't exist yet, so it has no ID and you can't sort time into it. If the person wants it, ask them to add it in Clockwork, then call `list_categories` again.
5. If the same kind of time keeps coming back and the group has a `rule`, offer to save it, and preview it before you sort the group: sorted entries no longer count in the preview. Call `create_category_rule` with `preview` set to true, the category's `id` as `categoryId`, the group's `projectId`, and the `kind` and `pattern` from its `rule`. Say how many `entries` it would sort, and turn `durationMs`, which is in milliseconds, into hours and minutes. Say that a saved rule also sorts time that comes in later. If they then choose another category, preview again with its `id` before you sort.
6. Once they agree to the category, call `categorize_entries` with the group's `entryIds` and the category's `id` from `list_categories` as `categoryId`.
7. Only if they agreed to the rule too, call `create_category_rule` again without `preview`, with the `categoryId` they agreed to and the same `projectId`, `kind` and `pattern`.
8. Give the counts from the `categorize_entries` answer: `changed`, and `locked`, `notFitting` or `missing` when they aren't zero. If you saved a rule, say that separately, and don't mix the numbers from its answer with these.

## Correct an entry

1. Call `list_entries` for that day. Use the entry's `id`.
2. Call `update_entry` with that `id` and only what changes: `startedAt`, `stoppedAt`, `projectId`, `notes`, `categoryId`, `taskName` or `billable`. Times are ISO timestamps with an offset, such as `2027-03-01T16:30:00-05:00`.
3. To divide one entry, call `split_entry` with the time as `at`. Then call `list_entries` again to find both halves, and change the `projectId` of a half only if they said which project it belongs to.

An entry that Clockwork worked out has the `source` `auto`. Once its times, project or notes are changed, it is the person's own and no longer follows their recorded activity.

## Add time that was missed

1. Ask for the project, the start and the end if you don't have them. There is no timer to start.
2. Call `list_entries` for that day.
3. Take the first of these that fits:
   - Any of the time is before `hiddenBefore`: stop. Their plan doesn't show what is there, even if the day looks empty. Say that and don't add an entry.
   - Entries already cover all of that time: stop. Say so and don't add another.
   - Entries cover only part of it: show them and ask what they want.
   - Otherwise, call `create_entry` with `projectId`, `startedAt`, `stoppedAt` and `notes`. Entries at other times that day don't matter.

## Delete an entry

Show the entry, ask, then call `delete_entry`. It can't be undone. An automatic entry can come back, because Clockwork works it out again from recorded activity. Say so, and offer to change it instead.
