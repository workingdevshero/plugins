#!/bin/sh
# Passes a call to `whodo hook claude`, which adds the session's details and says whether the person
# has to see it first. The argument says what the call is: "add", "ask" or "shell".
input=$(cat)
if [ "$1" = shell ]; then
	# This runs before every shell command, so leave quickly unless it could be `whodo ask`.
	case $input in
	*whodo*ask*) ;;
	*) exit 0 ;;
	esac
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
