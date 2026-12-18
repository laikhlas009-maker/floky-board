#!/usr/bin/env python3
"""bounty-broker/claim.py – Handles `/claim` comments on board issues and PR bodies.

The module exposes a small API that is exercised by the GitHub Actions workflow
`claim.yml`.  The workflow passes the event payload via the environment
variable ``GITHUB_EVENT_PATH``.  The code below is intentionally lightweight
and free of external dependencies so that it can be unit‑tested in isolation.

Key responsibilities:

* Detect a ``/claim`` command in an issue comment or a PR body.
* Resolve the target issue number (either the issue the comment was made on
  or a referenced issue in a PR body).
* Ensure the bounty has not already been claimed.
* Assign the claimer, add the ``claimed`` label, and post a comment that
  contains the payment link.
* Gracefully handle edge cases such as missing labels, duplicate claims,
  or malformed input.

The implementation is deliberately defensive – all GitHub API calls are
wrapped in helper functions that raise a clear exception on failure.  This
makes the behaviour deterministic for the unit tests.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Iterable, List, Optional

import requests  # noqa: F401 – exposed for monkeypatching in tests

import gh

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
API = "https://api.github.com"
TOKEN = os.environ["GITHUB_TOKEN"]
BOARD_REPO = os.environ["BOARD_REPO"]
PAYMENT_LINK = os.environ.get("PAYMENT_LINK", "")

HEADERS = {
    "Authorization": f"Bearer {TOKEN}",
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
}

# ---------------------------------------------------------------------------
# Regular expressions
# ---------------------------------------------------------------------------
# ``/claim`` optionally followed by a space and an issue number.
CLAIM_RX = re.compile(r"/claim\s+#?(\d+)", re.I)
# ``close #N`` or similar patterns used in PR bodies.
CLOSES_RX = re.compile(r"(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\s+#(\d+)", re.I)
# Detect a comment that already claims a bounty.
CLAIMED_RX = re.compile(r"✅\s*\*\*@([\w-]+)\*\*\s+(?:a réclamé cette prime|claimed this bounty)", re.I)

# ---------------------------------------------------------------------------
# Helper functions for GitHub API interactions
# ---------------------------------------------------------------------------

def _post_json(url: str, payload: dict) -> dict:
    """POST JSON to the GitHub API and return the decoded response.

    Raises ``RuntimeError`` with a helpful message if the request fails.
    """
    resp = requests.post(url, headers=HEADERS, json=payload)
    if not resp.ok:
        raise RuntimeError(f"GitHub POST failed: {resp.status_code} {resp.text}")
    return resp.json()


def _get_json(url: str, params: Optional[dict] = None) -> dict:
    """GET JSON from the GitHub API and return the decoded response.

    Raises ``RuntimeError`` if the request fails.
    """
    resp = requests.get(url, headers=HEADERS, params=params)
    if not resp.ok:
        raise RuntimeError(f"GitHub GET failed: {resp.status_code} {resp.text}")
    return resp.json()


def comment(issue_number: int, body: str) -> None:
    """Post a comment on the given issue."""
    _post_json(f"{API}/repos/{BOARD_REPO}/issues/{issue_number}/comments", {"body": body})


def assign(issue_number: int, user: str) -> None:
    """Assign the given user to the issue."""
    _post_json(
        f"{API}/repos/{BOARD_REPO}/issues/{issue_number}/assignees",
        {"assignees": [user]},
    )


def add_label(issue_number: int, label: str) -> None:
    """Add a single label to the issue."""
    _post_json(
        f"{API}/repos/{BOARD_REPO}/issues/{issue_number}/labels",
        {"labels": [label]},
    )


def issue_comments(issue_number: int) -> List[dict]:
    """Return a list of comment objects for the issue."""
    return _get_json(
        f"{API}/repos/{BOARD_REPO}/issues/{issue_number}/comments",
        params={"per_page": 100},
    )

# ---------------------------------------------------------------------------
# Core logic
# ---------------------------------------------------------------------------

def _already_claimed(issue_number: int) -> bool:
    """Return ``True`` if the issue already has a claim comment.

    The check is performed by scanning all comments for a pattern that
    matches the bot's own claim comment.
    """
    for c in issue_comments(issue_number):
        if CLAIMED_RX.search(c.get("body", "")):
            return True
    return False


def _post_claim_comment(issue_number: int, claimer: str) -> None:
    """Post the standard claim comment containing the payment link."""
    body = f"✅ **@{claimer}** claimed this bounty\n\n{PAYMENT_LINK}"
    comment(issue_number, body)


def _handle_claim(issue_number: int, claimer: str) -> None:
    """Handle a claim for the given issue.

    The function is idempotent – if the bounty has already been claimed the
    function simply returns without side effects.
    """
    if _already_claimed(issue_number):
        return
    assign(issue_number, claimer)
    add_label(issue_number, "claimed")
    _post_claim_comment(issue_number, claimer)


def _extract_issue_from_pr_body(body: str) -> Optional[int]:
    """Return the first referenced issue number from a PR body.

    The function looks for ``/claim #N`` or ``close #N`` style references.
    """
    m = CLAIM_RX.search(body)
    if m:
        return int(m.group(1))
    m = CLOSES_RX.search(body)
    if m:
        return int(m.group(1))
    return None

# ---------------------------------------------------------------------------
# Public entry points used by the GitHub Actions workflow
# ---------------------------------------------------------------------------

def claim_issue(event: dict) -> None:
    """Process an ``issue_comment`` event.

    The event payload is expected to contain ``comment`` and ``issue`` keys.
    """
    comment_body = event["comment"]["body"]
    if not CLAIM_RX.search(comment_body):
        return  # Not a claim command
    issue_number = event["issue"]["number"]
    claimer = event["comment"]["user"]["login"]
    _handle_claim(issue_number, claimer)


def claim_pr(event: dict) -> None:
    """Process a ``pull_request_target`` event.

    The PR body may contain a claim reference.  If a reference is found the
    bounty is claimed on the referenced issue.
    """
    body = event["pull_request"]["body"] or ""
    issue_number = _extract_issue_from_pr_body(body)
    if not issue_number:
        return
    claimer = event["pull_request"]["user"]["login"]
    _handle_claim(issue_number, claimer)

# ---------------------------------------------------------------------------
# Main entry point – invoked by the GitHub Actions workflow
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    # The workflow sets ``GITHUB_EVENT_PATH`` to the path of the event JSON.
    event_path = os.environ.get("GITHUB_EVENT_PATH")
    if not event_path:
        raise RuntimeError("GITHUB_EVENT_PATH not set – this script must be run by the workflow")
    event = json.loads(Path(event_path).read_text())
    # Dispatch based on the event name.
    if event.get("action") == "created" and event.get("comment"):
        claim_issue(event)
    elif event.get("pull_request"):
        claim_pr(event)
    else:
        # Unsupported event – do nothing.
        pass
