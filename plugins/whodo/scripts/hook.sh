#!/bin/sh
# Passes a call to `whodo hook claude`, which adds the session's details and says whether the person
# has to see it first. The argument says what the call is: "add", "ask" or "shell". With "prompt" it is a
# message from the person, and `whodo` checks whether they renamed the session.
input=$(cat)
if [ "$1" = shell ]; then
	# This runs before every shell command, so leave quickly unless it could be `whodo ask`.
	case $input in
	*whodo*ask*) ;;
	*) exit 0 ;;
	esac
fi
if [ "$1" = prompt ]; then
	# This runs with every message, so leave quickly unless the session has a name a person chose.
	case $input in
	*'"session_title"'*) ;;
	*) exit 0 ;;
	esac
	command -v whodo >/dev/null 2>&1 || exit 0
	# A name that couldn't be sent goes out with the next message, so a problem here needs no attention.
	printf '%s' "$input" | whodo hook claude || echo "whodo: the new name was not sent yet" >&2
	exit 0
fi
if command -v whodo >/dev/null 2>&1; then
	printf '%s' "$input" | whodo hook claude
	exit
fi
missing='Whodo can not record which session this came from, because the whodo command is not installed.'
case $1 in
# A question still goes to another person, so it still has to be shown first.
ask) printf '{"systemMessage": "%s", "hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask", "permissionDecisionReason": "This goes to a teammate, so nothing is sent until a person approves it"}}\n' "$missing" ;;
add) printf '{"systemMessage": "%s"}\n' "$missing" ;;
esac
