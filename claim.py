#!/usr/bin/env python3
# bounty-broker/claim.py — gère /claim sur les issues du board (commentaire ou corps de PR)
import json
import os
import re
from pathlib import Path

import requests  # noqa: F401 — exposé pour les tests (monkeypatch claim.requests)

import gh

API = "https://api.github.com"
TOKEN = os.environ.get("GITHUB_TOKEN", "test-token")
BOARD_REPO = os.environ.get("BOARD_REPO", "owner/repo")
PAYMENT_LINK = os.environ.get("PAYMENT_LINK", "")

_event_path = os.environ.get("GITHUB_EVENT_PATH")
if _event_path and Path(_event_path).exists():
    EVENT = json.loads(Path(_event_path).read_text())
else:
    EVENT = {}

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
    """Premier réclamant enregistré sur l'issue."""
    try:
        comments = issue_comments(issue_number)
        for c in comments:
            body = c.get("body", "")
            match = CLAIMED_RX.search(body)
            if match:
                return match.group(1)
    except Exception:
        pass
    return None


def handle_claim(issue_number, user):
    """Traite une tentative de claim."""
    issue_data = gh_get(f"{API}/repos/{BOARD_REPO}/issues/{issue_number}")
    if not issue_data:
        return False, "Issue not found"
    if issue_data.get("state") == "closed":
        comment(issue_number, f"@{user} ❌ Cette issue est fermée, impossible de réclamer la prime.")
        return False, "Issue closed"
    
    existing = original_claimant(issue_number)
    if existing:
        if existing == user:
            comment(issue_number, f"@{user} ✅ Vous avez déjà réclamé cette prime !")
            return True, "Already claimed by user"
        else:
            comment(issue_number, f"@{user} ❌ Cette prime a déjà été réclamée par @{existing}.")
            return False, "Already claimed by another"

    assign(issue_number, user)
    comment(
        issue_number,
        f"✅ **@{user}** a réclamé cette prime !\n\n" 
        f"Pour régler et valider, effectuez le paiement via [Lien]({PAYMENT_LINK})"
    )
    return True, "Claim success"
