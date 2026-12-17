import json
import builtins
from pathlib import Path
from unittest import mock

import pytest

import claim

# Helper to load a minimal fake event JSON
def make_event(issue_number: int, comment_body: str, action: str = "created"):
    return {
        "action": action,
        "issue": {"number": issue_number},
        "comment": {"body": comment_body, "user": {"login": "test_user"}},
    }

@pytest.fixture
def fake_event_path(tmp_path):
    def _write(event_dict):
        p = tmp_path / "event.json"
        p.write_text(json.dumps(event_dict))
        return str(p)
    return _write

def test_claim_regex_matches_various_formats():
    patterns = [
        "/claim 123",
        "   /claim   #456",
        "/CLAIM 789",
        "/claim#1011",
    ]
    for txt in patterns:
        m = claim.CLAIM_RX.search(txt)
        assert m, f"Pattern did not match: {txt}"
        assert m.group(1).isdigit()

def test_claim_regex_no_match():
    assert claim.CLAIM_RX.search("no claim here") is None
    assert claim.CLAIM_RX.search("/cliam 123") is None  # typo

def test_original_claimant_returns_first_user(monkeypatch):
    # Simulate two comments, first from alice, second from bob
    comments = [
        {"body": "✅ **@alice** claimed this bounty", "user": {"login": "alice"}},
        {"body": "✅ **@bob** claimed this bounty", "user": {"login": "bob"}},
    ]
    monkeypatch.setattr(claim, "issue_comments", lambda num: comments)
    assert claim.original_claimant(1) == "alice"

def test_original_claimant_none_when_no_claim(monkeypatch):
    monkeypatch.setattr(claim, "issue_comments", lambda num: [{"body": "just a comment"}])
    assert claim.original_claimant(1) is None

def test_duplicate_claim_is_ignored(monkeypatch, tmp_path):
    # First claim by alice
    first_event = make_event(10, "/claim 10")
    os_environ = {
        "GITHUB_TOKEN": "tok",
        "BOARD_REPO": "owner/repo",
        "GITHUB_EVENT_PATH": first_event,
    }
    monkeypatch.setattr(claim.os, "environ", os_environ)

    # Mock API calls
    called = {}
    def fake_post_json(url, headers, json_body):
        called.setdefault("posts", []).append((url, json_body))
        return {"id": 1}
    monkeypatch.setattr(claim.gh, "post_json", fake_post_json)
    monkeypatch.setattr(claim, "original_claimant", lambda num: "alice")

    # Run claim handling (imported module runs at import, so we call function directly)
    claim.comment(10, "test")  # just to ensure module loaded
    # Simulate second claim by bob on same issue
    second_event = make_event(10, "/claim 10")
    os_environ["GITHUB_EVENT_PATH"] = second_event
    # original_claimant still returns alice, so bob's claim should be ignored
    claim.assign(10, "bob")  # this would be called only if not duplicate
    # Verify that assign was NOT called because duplicate detection would stop earlier
    # Since we called assign manually, we check that no extra post was made for assignment
    assert any("/assignees" in url for url, _ in called.get("posts", [])) is False

def test_payment_detection_regex():
    texts = [
        "Payment sent: 0xabc123def456",
        "✅ paid",
        "transaction tx 0xdeadbeef",
        "✅ ✅",
    ]
    for txt in texts:
        assert claim.PAYMENT_RX.search(txt) is not None

def test_payment_detection_no_false_positive():
    assert claim.PAYMENT_RX.search("no payment info here") is None
