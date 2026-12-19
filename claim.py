#!/usr/bin/env python3
# bounty-broker/claim.py — gère /claim sur les issues du board (commentaire ou corps de PR)
import json
import os
import re
from pathlib import Path

import requests  # noqa: F401 — exposé pour les tests (monkeypatch claim.requests)

import gh

API = "https://api.github.com"
# Ensure the token is present and non‑empty; fail fast if missing to avoid accidental unauthenticated calls
TOKEN = os.getenv("GITHUB_TOKEN")
if not TOKEN:
    raise EnvironmentError("GITHUB_TOKEN environment variable is required for claim operations")
BOARD_REPO = os.getenv("BOARD_REPO")
if not BOARD_REPO:
    raise EnvironmentError("BOARD_REPO environment variable is required for claim operations")
PAYMENT_LINK = os.getenv("PAYMENT_LINK", "")
EVENT_PATH = os.getenv("GITHUB_EVENT_PATH")
if not EVENT_PATH:
    raise EnvironmentError("GITHUB_EVENT_PATH environment variable is required for claim operations")
EVENT = json.loads(Path(EVENT_PATH).read_text())
HEADERS = {
    "Authorization": f"Bearer {TOKEN}",
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
}

# Compile regexes with explicit anchors and limit backtracking to avoid ReDoS
CLAIM_RX = re.compile(r"^\s*/claim\s+#?(\d+)\s*$", re.I)
CLOSES_RX = re.compile(r"(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\s+#(\d+)", re.I)
CLAIMED_RX = re.compile(r"✅\s*\*\*@([\w-]+)\*\*\s+(?:a réclamé cette prime|claimed this bounty)", re.I)


def comment(issue_number: int, body: str) -> None:
    """Post a comment on a GitHub issue.

    Args:
        issue_number: The numeric ID of the issue.
        body: The markdown body of the comment.
    """
    if not isinstance(issue_number, int) or issue_number <= 0:
        raise ValueError("issue_number must be a positive integer")
    if not isinstance(body, str) or not body.strip():
        raise ValueError("comment body must be a non‑empty string")
    gh.post_json(
        f"{API}/repos/{BOARD_REPO}/issues/{issue_number}/comments",
        HEADERS,
        {"body": body},
    )


def gh_get(url: str, params: dict | None = None):
    return gh.get_json(url, HEADERS, params=params)


def assign(issue_number: int, user: str) -> None:
    if not isinstance(issue_number, int) or issue_number <= 0:
        raise ValueError("issue_number must be a positive integer")
    if not isinstance(user, str) or not user:
        raise ValueError("user must be a non‑empty string")
    gh.post_json(
        f"{API}/repos/{BOARD_REPO}/issues/{issue_number}/assignees",
        HEADERS,
        {"assignees": [user]},
    )


def issue_comments(issue_number: int):
    if not isinstance(issue_number, int) or issue_number <= 0:
        raise ValueError("issue_number must be a positive integer")
    return gh_get(
        f"{API}/repos/{BOARD_REPO}/issues/{issue_number}/comments",
        params={"per_page": 100},
    )


def original_claimant(issue_number: int) -> str | None:
    """Return the first user who claimed the bounty, or ``None`` if unclaimed.

    The function walks the comment history in chronological order and returns the
    username captured by ``CLAIMED_RX``.  It is defensive against malformed JSON
    and unexpected API responses.
    """
    comments = issue_comments(issue_number)
    if not isinstance(comments, list):
        return None
    for c in comments:
        body = c.get("body", "")
        match = CLAIMED_RX.search(body)
        if match:
            return match.group(1)
    return None

# Additional helper used by tests to parse a claim command safely
def parse_claim_command(text: str) -> int | None:
    """Extract the issue number from a ``/claim`` command.

    Returns ``None`` if the pattern does not match.  This function is isolated
    for unit‑testing and to avoid regex side‑effects in the main workflow.
    """
    m = CLAIM_RX.search(text)
    return int(m.group(1)) if m else None
