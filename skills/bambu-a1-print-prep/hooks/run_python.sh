#!/usr/bin/env bash
# Runs one of this skill's Python hooks with whichever Python 3 is installed:
# python3 (macOS/Linux), then python, then the Windows launcher "py -3".
# Claude Code runs hooks through bash (Git Bash on Windows), so this works on all three systems.
# If no Python 3 is found, the hook does nothing rather than break the session.
script="$(dirname "$0")/$1"
for py in python3 python "py -3"; do
  if $py -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' >/dev/null 2>&1; then
    exec $py -I "$script"
  fi
done
exit 0
