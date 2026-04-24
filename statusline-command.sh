#!/usr/bin/env bash
# Claude Code status line wrapper: prepends model name to the existing status bar output.

input=$(cat)

# Debug: log input JSON to temp file once
echo "$input" > /tmp/statusline_debug.json 2>/dev/null

model_name=$(echo "$input" | python3 -c "
import json, sys
data = json.load(sys.stdin)
m = data.get('model', '')
if isinstance(m, dict):
    print(m.get('display_name') or m.get('id') or '')
elif isinstance(m, str):
    print(m)
" 2>/dev/null)

existing=$(echo "$input" | python3 "$HOME/.claude/status_bar.py" 2>/dev/null)

RESET="\033[0m"
DIM="\033[2m"
BLUE="\033[34m"
BOLD="\033[1m"

if [ -n "$model_name" ]; then
  printf "${DIM}model:${RESET}${BLUE}${BOLD}%s${RESET}%s\n" "$model_name" "$existing"
else
  printf "%s\n" "$existing"
fi
