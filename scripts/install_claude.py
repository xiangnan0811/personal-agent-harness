#!/usr/bin/env python3
"""Install the Claude Code PAH adapter into an explicitly selected config home."""

from install_codex import main


if __name__ == "__main__":
    raise SystemExit(main(platform="claude"))
