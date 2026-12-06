#!/bin/bash
# Create GitHub Issues from documented TODOs
# Requires: gh CLI authenticated (gh auth login)

set -e

# Check if gh is installed and authenticated
if ! command -v gh &> /dev/null; then
    echo "Error: GitHub CLI (gh) is not installed."
    echo "Install with: brew install gh (macOS) or see https://cli.github.com/"
    exit 1
fi

if ! gh auth status &> /dev/null; then
    echo "Error: Not authenticated with GitHub CLI."
    echo "Run: gh auth login"
    exit 1
fi

echo "Creating GitHub Issues from documented TODOs..."

# Every item in docs/ISSUES_ROADMAP.md is closed (2026-12-05): item 1 was closed as not planned and item 2 is done.
echo "No open TODOs to file. See docs/ISSUES_ROADMAP.md."
