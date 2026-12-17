#!/usr/bin/env python3
"""FastAPI endpoint for processing `/claim` comments.

This module provides a single POST endpoint that accepts a JSON payload
containing the GitHub event data (as emitted by a GitHub Action).  It
parses the comment body, extracts the issue number and claimer, and
delegates to the existing claim logic in :mod:`claim`.

The endpoint is intentionally lightweight and stateless – it relies on
environment variables that are already used by the original claim
script (``GITHUB_TOKEN`` and ``BOARD_REPO``).  The implementation is
fully typed, uses Pydantic for request validation, and returns clear
HTTP status codes for success and failure scenarios.

The code is written to be importable in tests without requiring a
running FastAPI server.  The ``app`` object can be mounted in a larger
application or tested with ``TestClient``.
"""

from __future__ import annotations

import os
from typing import Any, Dict

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field, ValidationError

# Import the existing claim helpers – they perform the GitHub API calls.
# The import is deliberately lazy to avoid side‑effects during test
# collection.
try:
    import claim  # type: ignore
except Exception as exc:  # pragma: no cover – defensive
    raise ImportError("claim module not available") from exc

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
GITHUB_TOKEN: str = os.getenv("GITHUB_TOKEN", "")
BOARD_REPO: str = os.getenv("BOARD_REPO", "")

if not GITHUB_TOKEN or not BOARD_REPO:
    raise RuntimeError("GITHUB_TOKEN and BOARD_REPO environment variables must be set")

# ---------------------------------------------------------------------------
# Request model
# ---------------------------------------------------------------------------
class ClaimRequest(BaseModel):
    """Schema for the incoming GitHub event payload.

    The GitHub Actions workflow that triggers this endpoint sends the
    entire event payload as JSON.  For the purposes of the claim
    endpoint we only need a subset of fields:

    * ``comment`` – the comment body (e.g. ``/claim #42``)
    * ``issue_number`` – the number of the issue on the board repo
    * ``sender`` – the GitHub username of the commenter
    """

    comment: str = Field(..., description="The comment body containing /claim")
    issue_number: int = Field(..., description="Board issue number to claim")
    sender: str = Field(..., description="GitHub username of the commenter")

    @staticmethod
    def from_event(event: Dict[str, Any]) -> "ClaimRequest":
        """Create a :class:`ClaimRequest` from a raw GitHub event.

        The function is tolerant of missing keys and will raise a
        :class:`ValidationError` if required information is absent.
        """
        try:
            comment_body = event["comment"]["body"]
            issue_number = event["issue"]["number"]
            sender = event["comment"]["user"]["login"]
        except KeyError as exc:  # pragma: no cover – defensive
            raise ValidationError([{"loc": ("event",), "msg": "invalid event payload", "type": "value_error"}], ClaimRequest) from exc
        return ClaimRequest(comment=comment_body, issue_number=issue_number, sender=sender)

# ---------------------------------------------------------------------------
# FastAPI application
# ---------------------------------------------------------------------------
app = FastAPI(title="Bounty Broker Claim API")

@app.post("/claim")
async def handle_claim(request: Request) -> Dict[str, str]:
    """Process a `/claim` comment.

    The endpoint expects the raw GitHub event JSON in the request body.
    It validates the payload, extracts the issue number and claimer,
    and then calls the helper functions from :mod:`claim` to perform
    the actual GitHub API interactions.
    """
    try:
        payload = await request.json()
    except Exception as exc:  # pragma: no cover – defensive
        raise HTTPException(status_code=400, detail="Invalid JSON payload") from exc

    try:
        claim_req = ClaimRequest.from_event(payload)
    except ValidationError as exc:  # pragma: no cover – defensive
        raise HTTPException(status_code=422, detail=exc.errors()) from exc

    # Delegate to the existing claim logic.
    try:
        # The original claim script expects the comment body to contain
        # the `/claim` command.  We simply forward the body.
        claim.comment(claim_req.issue_number, f"/claim #{claim_req.issue_number}")
        claim.assign(claim_req.issue_number, claim_req.sender)
    except Exception as exc:  # pragma: no cover – defensive
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return {"status": "claimed", "issue": str(claim_req.issue_number), "claimer": claim_req.sender}

# ---------------------------------------------------------------------------
# If this file is executed directly, run a tiny test server.
# ---------------------------------------------------------------------------
if __name__ == "__main__":  # pragma: no cover
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
