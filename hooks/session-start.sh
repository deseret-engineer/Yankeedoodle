#!/bin/sh
# Adds the American English reminder to every session (again after compaction)
# and to every subagent. Turn it off with YANKEEDOODLE_REMINDER=off; the
# /yankeedoodle skill still works.
case "${YANKEEDOODLE_REMINDER:-on}" in
  off|0|false|no) exit 0 ;;
esac
event="${1:-SessionStart}"
# Emit {"hookSpecificOutput":{"hookEventName":..., "additionalContext":...}}
# using only POSIX awk, so no Python is needed on any platform.
awk -v ev="$event" '
  { gsub(/\\/, "\\\\"); gsub(/"/, "\\\""); gsub(/\t/, "\\t"); s = s $0 "\\n" }
  END { printf "{\"hookSpecificOutput\":{\"hookEventName\":\"%s\",\"additionalContext\":\"%s\"}}\n", ev, s }
' "$(dirname "$0")/reminder.md"
