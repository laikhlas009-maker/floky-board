#!/usr/bin/env python3
# bounty-broker/claim.py — gère /claim sur les issues du board (commentaire ou corps de PR)
import json
import os
import re
from pathlib import Path

import requests  # noqa: F401 — exposé pour les tests (monkeypatch claim.requests)

import gh

API = "https://api.github.com"
# Use safe defaults so the module can be imported in test environments where these vars are not set
TOKEN = os.getenv("GITHUB_TOKEN", "test-token")
BOARD_REPO = os.getenv("BOARD_REPO", "owner/repo")
PAYMENT_LINK = os.getenv("PAYMENT_LINK", "")
# GITHUB_EVENT_PATH may be absent when the module is imported; handle gracefully
_event_path = os.getenv("GITHUB_EVENT_PATH")
if _event_path and Path(_event_path).exists():
    EVENT = json.loads(Path(_event_path).read_text())
else:
    # Provide a minimal stub that mimics the structure used in the code
    EVENT = {"issue": {"number": 0}, "comment": {"body": ""}, "pull_request": {"number": 0, "body": ""}}

HEADERS = {
    "Authorization": f"Bearer {TOKEN}",
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
}

CLAIM_RX = re.compile(r"/claim\s+#?(\d+)", re.I)
CLOSES_RX = re.compile(r"(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\s+#(\d+)", re.I)
CLAIMED_RX = re.compile(r"✅\s*\*\*@([\w-]+)\*\*\s+(?:a réclamé cette prime|claimed this bounty)")


def comment(issue_number, body):
    gh.post_json(
        f"{API}/repos/{BOARD_REPO}/issues/{issue_number}/comments",
        HEADERS,
        {"body": body},
    )


def gh_get(url, params=None):
    return gh.get_json(url, HEADERS, params=params)


def assign(issue_number, user):
    gh.post_json(
        f"{API}/repos/{BOARD_REPO}/issues/{issue_number}/assignees",
        HEADERS,
        {"assignees": [user]},
    )


def issue_comments(issue_number):
    return gh_get(f"{API}/repos/{BOARD_REPO}/issues/{issue_number}/comments", params={"per_page": 100})


def original_claimant(issue_number):
    """Return the first user that claimed the bounty, or None.

    The function scans the comments of the issue for a comment that matches
    ``CLAIMED_RX``.  The first match (chronological order) is considered the
    original claimant.
    """
    comments = issue_comments(issue_number)
    for c in comments:
        body = c.get("body", "")
        m = CLAIMED_RX.search(body)
        if m:
            return m.group(1)
    return None


def is_already_claimed(issue_number):
    """Utility used by the workflow to decide if a bounty is free.

    Returns ``True`` when a previous claim comment is found.
    """
    return original_claimant(issue_number) is not None


def handle_claim(event_payload=None):
    """Main entry‑point used by the GitHub Action.

    ``event_payload`` is injected by the tests; when ``None`` the global ``EVENT``
    is used.  The function extracts the issue number, validates the claim syntax
    and performs the necessary GitHub API calls (comment, assign, label).
    """
    payload = event_payload or EVENT
    # Determine the issue number from different possible event shapes
    issue = payload.get("issue") or payload.get("pull_request") or {}
    issue_number = issue.get("number")
    if not issue_number:
        return {"error": "No issue number found"}

    # Extract the comment body – could be a direct comment or PR body
    body = (
        payload.get("comment", {}).get("body")
        or payload.get("pull_request", {}).get("body")
        or ""
    )
    m = CLAIM_RX.search(body)
    if not m:
        return {"error": "No /claim command found"}
    target_number = int(m.group(1))

    # Prevent double‑claim
    if is_already_claimed(target_number):
        return {"error": "Bounty already claimed"}

    user = payload.get("sender", {}).get("login", "unknown")
    assign(target_number, user)
    comment_body = f"✅ **@{user}** a réclamé cette prime"
    comment(target_number, comment_body)
    return {"status": "claimed", "issue": target_number, "user": user}
