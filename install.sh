#!/usr/bin/env bash
# Install Claude Code statusline scripts to ~/.claude/

set -e

DEST="$HOME/.claude"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

cp "$SCRIPT_DIR/statusline-command.sh" "$DEST/statusline-command.sh"
cp "$SCRIPT_DIR/status_bar.py" "$DEST/status_bar.py"
chmod +x "$DEST/statusline-command.sh"

SETTINGS="$DEST/settings.json"

if [ ! -f "$SETTINGS" ]; then
  echo '{}' > "$SETTINGS"
fi

# Inject statusLine config if not already present
python3 - <<'EOF'
import json, os, sys

settings_path = os.path.expanduser("~/.claude/settings.json")
with open(settings_path, "r") as f:
    cfg = json.load(f)

if "statusLine" not in cfg:
    cfg["statusLine"] = {
        "type": "command",
        "command": 'bash "$HOME/.claude/statusline-command.sh"'
    }
    with open(settings_path, "w") as f:
        json.dump(cfg, f, indent=2)
    print("statusLine added to settings.json")
else:
    print("statusLine already configured, skipping")
EOF

echo "Done. Restart Claude Code to apply."
