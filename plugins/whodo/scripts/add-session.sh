#!/bin/sh
# Finds Python and runs add_session.py. Without Python the item is still added, just without the
# session's details.
here=$(dirname "$0")
python=$(command -v python3)
# On a Mac without the Command Line Tools, /usr/bin/python3 only opens a dialog asking to install them.
if [ "$python" = /usr/bin/python3 ] && [ "$(uname -s)" = Darwin ] && ! xcode-select -p >/dev/null 2>&1; then
	python=
fi
if [ -z "$python" ]; then
	echo '{"systemMessage": "Whodo needs Python 3 to record which session an item came from. The item was sent without it."}'
	exit 0
fi
exec "$python" "$here/add_session.py"
