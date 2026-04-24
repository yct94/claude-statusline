#!/usr/bin/env python3
"""Claude Code status bar: shows token usage, context %, cost, and current directory."""

import json
import os
import sys
from pathlib import Path

CLAUDE_DIR = Path.home() / ".claude" / "projects"

PRICING = {
    "input": 3.00,
    "cache_write": 3.75,
    "cache_read": 0.30,
    "output": 15.00,
}

MODEL_CONTEXT = {
    "claude-sonnet-4-6": 200_000,
    "claude-opus-4-6": 200_000,
    "claude-haiku-4-5": 200_000,
    "default": 200_000,
}

# ANSI colors
RESET  = "\033[0m"
BOLD   = "\033[1m"
CYAN   = "\033[36m"
GREEN  = "\033[32m"
YELLOW = "\033[33m"
RED    = "\033[31m"
DIM    = "\033[2m"
BLUE   = "\033[34m"
MAGENTA = "\033[35m"


def find_current_session():
    all_files = []
    if not CLAUDE_DIR.exists():
        return None
    for project_dir in CLAUDE_DIR.iterdir():
        if project_dir.is_dir():
            for f in project_dir.glob("*.jsonl"):
                try:
                    all_files.append((f.stat().st_mtime, f))
                except OSError:
                    pass
    if not all_files:
        return None
    return max(all_files, key=lambda x: x[0])[1]


def parse_session(filepath):
    totals = {"input": 0, "cache_write": 0, "cache_read": 0, "output": 0}
    last_ctx = 0
    model = "default"

    with open(filepath, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
                msg = entry.get("message", {})
                usage = msg.get("usage", {})
                if not usage:
                    continue
                inp = usage.get("input_tokens", 0)
                cw  = usage.get("cache_creation_input_tokens", 0)
                cr  = usage.get("cache_read_input_tokens", 0)
                out = usage.get("output_tokens", 0)
                totals["input"]       += inp
                totals["cache_write"] += cw
                totals["cache_read"]  += cr
                totals["output"]      += out
                last_ctx = inp + cw + cr
                m = msg.get("model", "")
                if m:
                    model = m
            except (json.JSONDecodeError, AttributeError):
                continue

    return totals, last_ctx, model


def fmt_k(n):
    if n >= 1_000_000:
        return f"{n/1_000_000:.2f}M"
    if n >= 1_000:
        return f"{n/1_000:.1f}K"
    return str(n)


def ctx_color(pct):
    if pct >= 80:
        return RED
    if pct >= 50:
        return YELLOW
    return GREEN


def main():
    # Current working directory (show only last 2 parts to keep it short)
    cwd = Path(os.getcwd())
    parts = cwd.parts
    if len(parts) >= 2:
        short_dir = "/".join(parts[-2:])
    else:
        short_dir = str(cwd)

    session_file = find_current_session()
    if not session_file:
        out = f" {CYAN}{short_dir}{RESET}  {DIM}no session{RESET}"
        sys.stdout.buffer.write((out + "\n").encode("utf-8", errors="replace"))
        return

    try:
        totals, last_ctx, model = parse_session(session_file)
    except Exception:
        out = f" {CYAN}{short_dir}{RESET}  {RED}err{RESET}"
        sys.stdout.buffer.write((out + "\n").encode("utf-8", errors="replace"))
        return

    # Cost
    cost = (
        totals["input"]       * PRICING["input"]
        + totals["cache_write"] * PRICING["cache_write"]
        + totals["cache_read"]  * PRICING["cache_read"]
        + totals["output"]      * PRICING["output"]
    ) / 1_000_000

    # Context %
    ctx_window = MODEL_CONTEXT.get(model, MODEL_CONTEXT["default"])
    ctx_pct = min(100.0, last_ctx / ctx_window * 100)

    # Colored context bar (10 chars)
    filled = int(ctx_pct / 10)
    cc = ctx_color(ctx_pct)
    bar = f"{cc}{'█' * filled}{DIM}{'░' * (10 - filled)}{RESET}"

    # Cost color
    cost_col = RED if cost > 1.0 else YELLOW if cost > 0.1 else GREEN

    out = (
        f" {CYAN}{BOLD}{short_dir}{RESET}"
        f"  {DIM}in:{RESET}{GREEN}{fmt_k(totals['input'] + totals['cache_write'])}{RESET}"
        f" {DIM}out:{RESET}{MAGENTA}{fmt_k(totals['output'])}{RESET}"
        f" {DIM}ctx:{RESET}[{bar}]{cc}{ctx_pct:.0f}%{RESET}"
        f" {cost_col}${cost:.3f}{RESET}"
    )
    sys.stdout.buffer.write((out + "\n").encode("utf-8", errors="replace"))


if __name__ == "__main__":
    main()
