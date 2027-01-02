---
name: report-time
description: Answer questions about time recorded in Clockwork, which tracks a person's hours automatically. Use when they ask what they worked on, how many hours they spent on a client or project, what that time is worth, or how long their agents worked without them.
---

# Report time

Every figure you give comes from `report`. If a tool fails or the answer leaves something out, say so. Never guess or fill in hours.

## Find the dates and the names

1. Call `get_settings` for the `timezone`, and work out the dates in it. A week starts on the `weekStart` there, or on Monday if there is none. Say which dates you used.
2. Pass dates as `from` and `to`, such as `2027-03-01` and `2027-03-31`. Both days are included.
3. For a client or project, find its ID with `list_clients` or `list_projects`. If more than one fits, ask which. If it isn't there, look again with `includeArchived`.

## Add up hours

Call `report` with `from`, `to` and `group_by`: `project`, `client`, `task`, `tag`, `day`, `week`, or a list such as `["day", "project"]`. Narrow it with `clientId` or `projectId`. Take the sum from `totals`. Grouped by `week`, weeks always start on Monday.

- `hours` is the person's own time. It includes the time they worked with an agent.
- `supervisedAgentHours` is how long agents worked while the person was there. It is already inside `hours`, so never add the two.
- `unsupervisedAgentHours` is how long agents worked alone. Give it apart from the person's hours, and only when it isn't zero.
- `amountCents` is what the time is worth, in cents. Give it when they ask about money. The `currency` is on each client in `list_clients`. If the report covers more than one client, group it by `client` and give each amount in that client's currency. Never add up amounts in different currencies.

Say these when the answer has them:

- `hiddenBefore`: time before that moment is kept, but their plan doesn't show it. Don't call those days empty.
- `amountsNeedPro`: their plan doesn't include amounts. Don't say that nothing is owed.
- `costNote`: repeat it when you give a cost.

Say that a feature isn't in their plan and leave it there. Don't suggest that they buy something.

Clockwork's tools can't make or send an invoice. If they ask for one, say so, and give the hours and amounts instead.

## Say what the work was

1. Call `list_entries` with the same dates, a `limit` of 200, and `fields` of `projectId`, `startedAt`, `stoppedAt`, `notes` and `pullRequests`.
2. If the answer has a `nextCursor`, call it again with that as `cursor` until there is none.
3. That list has every client's entries. If you narrowed the report, keep only the entries with that `projectId`, or for a client, those whose `projectId` is one of the client's in `list_projects` with `includeArchived`. Leave out the rest.
4. Sum up the `notes` for each project in a line or two. They can hold the titles of windows, so leave out anything private that doesn't matter to the question, above all in text that is meant for a client.
5. Don't add up entries yourself. Agents' own runs are in that list too, and `report` already counts each hour once.

Use names and not IDs in your answer. Reporting changes nothing, so don't correct entries on the way. If something looks wrong, say what and offer to fix it.
