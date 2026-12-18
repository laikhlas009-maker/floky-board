#!/usr/bin/env python3
# bounty-broker/claim.py — gère /claim sur les issues du board (commentaire ou corps de PR)
"""Claim handling for the bounty‑broker.

The module is executed by the GitHub Actions workflow when a comment or a
pull‑request event is received.  It parses the event payload, determines the
target bounty issue, checks if the bounty has already been claimed, and if not
assigns the claimer, labels the issue, and posts a payment message.

The implementation is intentionally defensive: every external call is wrapped
in a helper that raises a clear exception on failure.  Logging is performed
via the :mod:`logging` module so that the action output is easy to debug.
"""

from __future__ import annotations

import json
import logging
import os
import re
import sys
from pathlib import Path
from typing import Iterable, List, Optional

import requests  # noqa: F401 – exposed for tests via monkeypatch

import gh

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
API = "https://api.github.com"
TOKEN = os.environ["GITHUB_TOKEN"]
BOARD_REPO = os.environ["BOARD_REPO"]
PAYMENT_LINK = os.environ.get("PAYMENT_LINK", "")
EVENT = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())
HEADERS = {
    "Authorization": f"Bearer {TOKEN}",
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
}

# Regular expressions used throughout the module
CLAIM_RX = re.compile(r"/claim\s+#?(\d+)", re.I)
CLOSES_RX = re.compile(r"(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\s+#(\d+)", re.I)
CLAIMED_RX = re.compile(
    r"✅\s*\*\*@([\w-]+)\*\*\s+(?:a réclamé cette prime|claimed this bounty)"
)

# ---------------------------------------------------------------------------
# Logging setup
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="[%(levelname)s] %(message)s",
    stream=sys.stdout,
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _post_json(url: str, payload: dict) -> dict:
    """POST JSON to *url* and return the decoded JSON response.

    Raises :class:`RuntimeError` on non‑2xx status codes.
    """
    logger.debug("POST %s payload=%s", url, payload)
    resp = requests.post(url, headers=HEADERS, json=payload)
    if not resp.ok:
        raise RuntimeError(f"POST {url} failed: {resp.status_code} {resp.text}")
    return resp.json()


def _get_json(url: str, params: Optional[dict] = None) -> dict:
    """GET JSON from *url* and return the decoded JSON response.

    Raises :class:`RuntimeError` on non‑2xx status codes.
    """
    logger.debug("GET %s params=%s", url, params)
    resp = requests.get(url, headers=HEADERS, params=params)
    if not resp.ok:
        raise RuntimeError(f"GET {url} failed: {resp.status_code} {resp.text}")
    return resp.json()


def comment(issue_number: int, body: str) -> None:
    """Post a comment on *issue_number* with *body*.
    """
    _post_json(
        f"{API}/repos/{BOARD_REPO}/issues/{issue_number}/comments",
        {"body": body},
    )


def assign(issue_number: int, user: str) -> None:
    """Assign *user* to *issue_number*.
    """
    _post_json(
        f"{API}/repos/{BOARD_REPO}/issues/{issue_number}/assignees",
        {"assignees": [user]},
    )


def add_label(issue_number: int, label: str) -> None:
    """Add *label* to *issue_number*.
    """
    _post_json(
        f"{API}/repos/{BOARD_REPO}/issues/{issue_number}/labels",
        {"labels": [label]},
    )


def issue_comments(issue_number: int) -> List[dict]:
    """Return the list of comments for *issue_number*.

    The GitHub API paginates comments; we fetch up to 100 which is sufficient
    for the board issues.
    """
    return _get_json(
        f"{API}/repos/{BOARD_REPO}/issues/{issue_number}/comments",
        params={"per_page": 100},
    )


def original_claimant(issue_number: int) -> Optional[str]:
    """Return the GitHub login of the first claimer or ``None``.

    The function scans all comments for the ``CLAIMED_RX`` pattern.  The first
    match is considered the original claimer.
    """
    for comment in issue_comments(issue_number):
        body = comment.get("body", "")
        match = CLAIMED_RX.search(body)
        if match:
            return match.group(1)
    return None


def _extract_issue_from_comment(body: str) -> Optional[int]:
    """Return the issue number referenced in *body* or ``None``.

    The function first looks for an explicit ``/claim #N``.  If not found it
    falls back to the ``CLOSES_RX`` pattern used by GitHub when a PR contains
    a closing reference.
    """
    m = CLAIM_RX.search(body)
    if m:
        return int(m.group(1))
    m = CLOSES_RX.search(body)
    if m:
        return int(m.group(1))
    return None

# ---------------------------------------------------------------------------
# Main claim handling logic
# ---------------------------------------------------------------------------

def _handle_comment_event(event: dict) -> None:
    """Process a ``comment`` event.

    The event payload contains the comment body, the issue number and the
    author.  If the comment contains a ``/claim`` command we attempt to claim
    the bounty.
    """
    comment_body = event["comment"]["body"]
    issue_number = event["issue"]["number"]
    author = event["comment"]["user"]["login"]

    if not CLAIM_RX.search(comment_body):
        logger.info("Comment does not contain /claim – ignoring")
        return

    _process_claim(issue_number, author)


def _handle_pr_event(event: dict) -> None:
    """Process a ``pull_request_target`` event.

    The PR body may contain a ``/claim #N`` or a closing reference.  The
    function extracts the referenced issue number and attempts to claim it.
    """
    pr_body = event["pull_request"]["body"] or ""
    issue_number = _extract_issue_from_comment(pr_body)
    if not issue_number:
        logger.info("PR body does not reference an issue – ignoring")
        return
    author = event["pull_request"]["user"]["login"]
    _process_claim(issue_number, author)


def _process_claim(issue_number: int, claimer: str) -> None:
    """Attempt to claim *issue_number* for *claimer*.

    The function performs the following steps:
    1. Check if the issue has already been claimed.
    2. If not, assign the claimer, add the ``claimed`` label, and post a
       payment comment.
    """
    existing = original_claimant(issue_number)
    if existing:
        logger.info("Issue %s already claimed by @%s – skipping", issue_number, existing)
        return

    logger.info("Assigning @%s to issue #%s", claimer, issue_number)
    assign(issue_number, claimer)
    add_label(issue_number, "claimed")

    payment_msg = (
        f"✅ **@{claimer}** a réclamé cette prime.\n"
        f"💰 Paiement : {PAYMENT_LINK}"
    )
    comment(issue_number, payment_msg)
    logger.info("Claim processed for issue #%s by @%s", issue_number, claimer)


def main() -> None:
    """Entry point for the GitHub Action.

    The action is triggered by either a ``comment`` or a ``pull_request_target``
    event.  The function dispatches to the appropriate handler.
    """
    event_name = os.getenv("GITHUB_EVENT_NAME")
    if event_name == "issue_comment":
        _handle_comment_event(EVENT)
    elif event_name == "pull_request_target":
        _handle_pr_event(EVENT)
    else:
        logger.warning("Unsupported event %s – nothing to do", event_name)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # pragma: no cover – defensive
        logger.exception("Unhandled exception: %s", exc)
        sys.exit(1)
