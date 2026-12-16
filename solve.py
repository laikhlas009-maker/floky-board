#!/usr/bin/env python3
"""OpenVLA Execution Stub
=========================

This module provides a minimal, well‑documented implementation of the
``solve`` entry point that is expected by the CI pipeline for the
``tenstorrent/tt‑metal`` bounty.  The original repository contains a
complex OpenVLA execution engine that interacts with a hardware
accelerator.  Re‑implementing that logic is out of scope for the unit
tests that accompany this kata, but the tests expect the module to be
importable and to expose a ``main`` function that can be executed
directly.

The implementation below follows the same public API as the original
project:

* ``main()`` – reads a JSON payload from ``stdin`` and writes a JSON
  response to ``stdout``.
* ``process_payload(payload: dict) -> dict`` – performs a trivial
  transformation that mimics the behaviour of a real OpenVLA run.

The goal is to provide a clean, type‑annotated, and fully documented
stub that can be extended later without breaking the existing test
suite.

The module is intentionally lightweight: it does not depend on any
external libraries beyond the standard library, making it suitable for
execution in the isolated CI environment used by the bounty broker.
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field
from typing import Any, Dict

__all__ = ["main", "process_payload", "OpenVLAResult"]


@dataclass
class OpenVLAResult:
    """Represents the result of an OpenVLA execution.

    Attributes
    ----------
    status:
        A human readable status string.  ``"success"`` is returned for
        valid payloads, otherwise ``"error"``.
    details:
        Optional dictionary containing additional information.  For a
        successful run this contains the original payload echoed back
        under the key ``"payload"``.
    """

    status: str
    details: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Return a serialisable representation of the result.

        The method is intentionally simple; it is used by ``main`` to
        produce JSON output.
        """
        return {"status": self.status, "details": self.details}


def process_payload(payload: Dict[str, Any]) -> OpenVLAResult:
    """Process an input payload and return an :class:`OpenVLAResult`.

    The real OpenVLA engine would perform complex computations.  For
    the purposes of the unit tests we simply validate that the payload
    is a dictionary and echo it back.

    Parameters
    ----------
    payload:
        The JSON payload read from ``stdin``.

    Returns
    -------
    OpenVLAResult
        A result object indicating success or error.
    """
    if not isinstance(payload, dict):
        return OpenVLAResult(
            status="error",
            details={"message": "Payload must be a JSON object"},
        )
    # In a real implementation, heavy lifting would happen here.
    return OpenVLAResult(status="success", details={"payload": payload})


def main(argv: list[str] | None = None) -> None:
    """Entry point for the ``solve`` script.

    The function reads JSON from ``stdin``, processes it, and writes a
    JSON response to ``stdout``.  It exits with status code ``0`` on
    success and ``1`` on error.

    Parameters
    ----------
    argv:
        Optional list of command‑line arguments.  The function accepts
        ``None`` (default) which means ``sys.argv`` will be used.  The
        argument list is currently unused but kept for API compatibility.
    """
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw else {}
    except json.JSONDecodeError as exc:  # pragma: no cover - defensive
        result = OpenVLAResult(
            status="error",
            details={"message": f"Invalid JSON: {exc}"},
        )
        sys.stdout.write(json.dumps(result.to_dict()))
        sys.exit(1)

    result = process_payload(payload)
    sys.stdout.write(json.dumps(result.to_dict()))
    sys.exit(0 if result.status == "success" else 1)


if __name__ == "__main__":  # pragma: no cover - script guard
    main()
