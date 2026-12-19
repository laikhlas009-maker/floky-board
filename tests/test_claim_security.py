import pytest
from claim import parse_claim_command, original_claimant, comment, assign, issue_comments

# Mocked GitHub responses for safe unit testing
class DummyGH:
    def __init__(self):
        self.posts = []
        self.comments = []
    def post_json(self, url, headers, json_body):
        self.posts.append((url, json_body))
    def get_json(self, url, headers, params=None):
        # Return a deterministic comment list for original_claimant tests
        if "comments" in url:
            return self.comments
        return {}

def monkeypatch_gh(monkeypatch, dummy):
    monkeypatch.setattr('claim.gh', dummy)

def test_parse_claim_command_valid():
    assert parse_claim_command("/claim 123") == 123
    assert parse_claim_command("   /claim #456   ") == 456
    assert parse_claim_command("/CLAIM 789") == 789

def test_parse_claim_command_invalid():
    assert parse_claim_command("/claim") is None
    assert parse_claim_command("claim 12") is None
    assert parse_claim_command("/claim abc") is None

def test_original_claimant_none(monkeypatch):
    dummy = DummyGH()
    dummy.comments = []
    monkeypatch_gh(monkeypatch, dummy)
    assert original_claimant(1) is None

def test_original_claimant_found(monkeypatch):
    dummy = DummyGH()
    dummy.comments = [
        {"body": "random comment"},
        {"body": "✅ **@alice** claimed this bounty"},
        {"body": "✅ **@bob** claimed this bounty"},
    ]
    monkeypatch_gh(monkeypatch, dummy)
    assert original_claimant(2) == "alice"

def test_comment_validation(monkeypatch):
    dummy = DummyGH()
    monkeypatch_gh(monkeypatch, dummy)
    comment(10, "Test comment")
    assert dummy.posts[0][0].endswith("/issues/10/comments")
    assert dummy.posts[0][1]["body"] == "Test comment"
    with pytest.raises(ValueError):
        comment(-1, "bad")
    with pytest.raises(ValueError):
        comment(5, "   ")

def test_assign_validation(monkeypatch):
    dummy = DummyGH()
    monkeypatch_gh(monkeypatch, dummy)
    assign(5, "bob")
    assert dummy.posts[0][0].endswith("/issues/5/assignees")
    assert dummy.posts[0][1]["assignees"] == ["bob"]
    with pytest.raises(ValueError):
        assign(0, "bob")
    with pytest.raises(ValueError):
        assign(5, "")
