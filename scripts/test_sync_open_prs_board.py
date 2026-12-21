#!/usr/bin/env python3
from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

_SPEC = importlib.util.spec_from_file_location(
    "sync_open_prs_board",
    Path(__file__).resolve().parent / "sync_open_prs_board.py",
)
_mod = importlib.util.module_from_spec(_SPEC)
assert _SPEC.loader is not None
_SPEC.loader.exec_module(_mod)
column = _mod.column
family = _mod.family


class ColumnTests(unittest.TestCase):
    def test_changes_requested_wins(self) -> None:
        self.assertEqual(
            column(
                {
                    "reviewDecision": "CHANGES_REQUESTED",
                    "mergeable": "CONFLICTING",
                    "checks": "FAILURE",
                }
            ),
            "Changes requested",
        )

    def test_conflicts(self) -> None:
        self.assertEqual(
            column({"reviewDecision": None, "mergeable": "CONFLICTING", "checks": "SUCCESS"}),
            "Conflicts",
        )

    def test_checks_failing(self) -> None:
        self.assertEqual(
            column({"reviewDecision": None, "mergeable": "MERGEABLE", "checks": "FAILURE"}),
            "Checks failing",
        )

    def test_checks_error(self) -> None:
        self.assertEqual(
            column({"reviewDecision": None, "mergeable": "MERGEABLE", "checks": "ERROR"}),
            "Checks failing",
        )

    def test_ready(self) -> None:
        self.assertEqual(
            column(
                {
                    "reviewDecision": "APPROVED",
                    "mergeable": "MERGEABLE",
                    "checks": "SUCCESS",
                }
            ),
            "Ready",
        )

    def test_in_review_default(self) -> None:
        self.assertEqual(
            column({"reviewDecision": None, "mergeable": "MERGEABLE", "checks": "PENDING"}),
            "In review",
        )


class FamilyTests(unittest.TestCase):
    def test_high_command(self) -> None:
        self.assertEqual(family("high-command-ui"), "High Command")
        self.assertEqual(family("high-command"), "High Command")

    def test_mcp(self) -> None:
        self.assertEqual(family("household-bank-feed-mcp"), "MCP")

    def test_fleet(self) -> None:
        self.assertEqual(family("bolster"), "Fleet")
        self.assertEqual(family("agent-workspace"), "Fleet")

    def test_org(self) -> None:
        self.assertEqual(family(".github"), "Org")
        self.assertEqual(family("github-workflows"), "Org")


if __name__ == "__main__":
    unittest.main()
