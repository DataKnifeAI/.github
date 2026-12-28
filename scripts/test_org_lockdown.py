#!/usr/bin/env python3
"""Unit tests for org lockdown helpers (no live GitHub)."""

from __future__ import annotations

import importlib.util
import json
import os
import unittest
from pathlib import Path
from unittest.mock import patch

_SPEC = importlib.util.spec_from_file_location(
    "org_lockdown",
    Path(__file__).resolve().parent / "org_lockdown.py",
)
ol = importlib.util.module_from_spec(_SPEC)
assert _SPEC.loader is not None
_SPEC.loader.exec_module(ol)


def _creation_only(**overrides):
    detail = {
        "name": ol.RULESET_NAME,
        "target": "branch",
        "enforcement": "active",
        "bypass_actors": list(ol.REQUIRED_BYPASS),
        "conditions": {"ref_name": {"include": ["~ALL"], "exclude": []}},
        "rules": [{"type": "creation"}],
    }
    detail.update(overrides)
    return detail


class MixedRulesetTests(unittest.TestCase):
    def test_disabled_mixed_ruleset_is_not_activated(self):
        detail = _creation_only(
            enforcement="disabled",
            rules=[
                {"type": "creation"},
                {"type": "pull_request", "parameters": {"required_approving_review_count": 1}},
            ],
        )
        body, notes = ol.ruleset_repair_body(detail)
        self.assertIsNone(body)
        self.assertTrue(any("mixed" in n.lower() for n in notes))

    def test_mixed_signature_ruleset_does_not_gain_write_bypass(self):
        detail = _creation_only(
            rules=[{"type": "creation"}, {"type": "required_signatures"}],
            bypass_actors=[{"actor_id": None, "actor_type": "OrganizationAdmin", "bypass_mode": "always"}],
        )
        body, _ = ol.ruleset_repair_body(detail)
        self.assertIsNone(body)
        reasons = ol.ruleset_repair_reasons(detail)
        self.assertTrue(any("mixed" in r.lower() for r in reasons))

    def test_dedicated_creation_ruleset_can_still_be_repaired(self):
        detail = _creation_only(
            enforcement="disabled",
            bypass_actors=[{"actor_id": None, "actor_type": "OrganizationAdmin", "bypass_mode": "always"}],
        )
        body, notes = ol.ruleset_repair_body(detail)
        self.assertIsNotNone(body)
        self.assertEqual(body["enforcement"], "active")
        self.assertEqual(body["rules"], [{"type": "creation"}])
        self.assertFalse(notes)


class ProtectionBodyTests(unittest.TestCase):
    def test_put_body_preserves_review_options(self):
        existing = {
            "required_pull_request_reviews": {
                "dismiss_stale_reviews": False,
                "require_code_owner_reviews": True,
                "required_approving_review_count": 2,
                "require_last_push_approval": True,
                "dismissal_restrictions": {
                    "users": [{"login": "lee"}],
                    "teams": [{"slug": "contributors"}],
                    "apps": [{"slug": "dkai-sayagaki"}],
                },
                "bypass_pull_request_allowances": {
                    "users": [{"login": "lee"}],
                    "teams": [],
                    "apps": [],
                },
            },
            "required_status_checks": None,
            "required_linear_history": {"enabled": True},
            "required_conversation_resolution": {"enabled": True},
            "block_creations": {"enabled": False},
            "lock_branch": {"enabled": False},
            "allow_fork_syncing": {"enabled": False},
        }
        body = ol.protection_put_body(existing)
        reviews = body["required_pull_request_reviews"]
        self.assertTrue(reviews["require_last_push_approval"])
        self.assertEqual(reviews["dismissal_restrictions"]["users"], ["lee"])
        self.assertEqual(reviews["dismissal_restrictions"]["teams"], ["contributors"])
        self.assertNotIn("apps", reviews["dismissal_restrictions"])
        self.assertEqual(reviews["bypass_pull_request_allowances"]["users"], ["lee"])
        self.assertNotIn("teams", reviews["bypass_pull_request_allowances"])
        self.assertNotIn("apps", reviews["bypass_pull_request_allowances"])
        self.assertEqual(reviews["required_approving_review_count"], 2)


class PolicyTests(unittest.TestCase):
    def test_unknown_issue_policy_is_unverified(self):
        repo = {
            "name": "sayagaki",
            "id": 1,
            "node_id": "R_sayagaki",
            "archived": False,
            "private": False,
            "fork": False,
            "default_branch": "main",
            "has_wiki": False,
        }
        policies = {
            "R_sayagaki": {
                "name": "sayagaki",
                "id": "R_sayagaki",
                "issueCreationPolicy": None,
                "pullRequestCreationPolicy": "COLLABORATORS_ONLY",
                "hasWikiEnabled": False,
            }
        }
        with patch.object(ol, "list_repo_rulesets", return_value=(True, [], "")):
            with patch.object(ol, "gh_ok", return_value=(True, {}, "")):
                with patch.object(ol, "endpoint_state", return_value="enabled"):
                    report = ol.inspect_repo("DataKnifeAI", repo, policies)
        self.assertIn("issue creation policy is unverified", report["drift"])


class RulesetLookupTests(unittest.TestCase):
    def test_list_repo_rulesets_paginates_and_drops_inherited(self):
        pages = [
            [
                {"id": 1, "name": "other", "source_type": "Repository"},
                {"id": 9, "name": ol.RULESET_NAME, "source_type": "Organization"},
            ],
            [{"id": 2, "name": ol.RULESET_NAME, "source_type": "Repository"}],
        ]

        def fake_gh(args, input_obj=None):
            self.assertIn("--paginate", args)
            self.assertTrue(any("includes_parents=false" in a for a in args))
            return pages[0] + pages[1]

        with patch.object(ol, "gh", side_effect=fake_gh):
            ok, items, err = ol.list_repo_rulesets("DataKnifeAI/sayagaki")
        self.assertTrue(ok)
        self.assertEqual(err, "")
        self.assertEqual([i["id"] for i in items], [1, 2])
        owned = ol.owned_ruleset(items, ol.RULESET_NAME)
        self.assertEqual(owned["id"], 2)

    def test_owned_ruleset_ignores_organization_source(self):
        items = [
            {"id": 9, "name": ol.RULESET_NAME, "source_type": "Organization"},
            {"id": 2, "name": ol.RULESET_NAME, "source_type": "Repository"},
        ]
        self.assertEqual(ol.owned_ruleset(items, ol.RULESET_NAME)["id"], 2)

    def test_missing_source_type_is_not_treated_as_owned(self):
        items = [
            {"id": 3, "name": ol.RULESET_NAME},
            {"id": 4, "name": ol.RULESET_NAME, "source": "DataKnifeAI/sayagaki"},
        ]
        self.assertIsNone(ol.owned_ruleset(items, ol.RULESET_NAME))


class DependabotTests(unittest.TestCase):
    def test_paused_security_updates_are_reported(self):
        self.assertEqual(
            ol.automated_security_fixes_state({"enabled": True, "paused": True}),
            "paused",
        )
        self.assertEqual(
            ol.automated_security_fixes_state({"enabled": True, "paused": False}),
            "enabled",
        )
        self.assertEqual(
            ol.automated_security_fixes_state({"enabled": False, "paused": False}),
            "disabled",
        )
        self.assertEqual(ol.automated_security_fixes_state({}), "disabled")


class ProtectionApplyTests(unittest.TestCase):
    def test_protection_repair_rereads_before_put(self):
        report = {
            "protection_state": "present",
            "default_branch": "main",
            "protection": {
                "required_pull_request_reviews": {"required_approving_review_count": 1},
                "allow_force_pushes": {"enabled": True},
                "allow_deletions": {"enabled": False},
                "enforce_admins": {"enabled": False},
            },
            "failures": [],
            "applied": [],
        }
        live = {
            "required_pull_request_reviews": {
                "required_approving_review_count": 2,
                "dismiss_stale_reviews": True,
                "require_code_owner_reviews": False,
            },
            "allow_force_pushes": {"enabled": True},
            "allow_deletions": {"enabled": False},
            "enforce_admins": {"enabled": False},
        }
        puts = []

        def fake_ok(args, input_obj=None):
            if "-X" in args and "PUT" in args:
                puts.append(input_obj)
                return True, {}, ""
            return True, live, ""

        with patch.object(ol, "gh_ok", side_effect=fake_ok):
            ol.apply_classic_protection("DataKnifeAI/sayagaki", report)
        self.assertEqual(len(puts), 1)
        self.assertEqual(
            puts[0]["required_pull_request_reviews"]["required_approving_review_count"],
            2,
        )
        self.assertFalse(puts[0]["allow_force_pushes"])


class IdentityTests(unittest.TestCase):
    def test_resolve_live_repo_stops_on_id_mismatch(self):
        with patch.object(
            ol,
            "gh_ok",
            return_value=(True, {"id": 99, "name": "sayagaki", "node_id": "R_other"}, ""),
        ):
            live, err = ol.resolve_live_repo("DataKnifeAI", "sayagaki", expected_id=1)
        self.assertIsNone(live)
        self.assertIn("identity", err.lower())

    def test_apply_repo_skips_writes_when_name_reused(self):
        report = {
            "id": 1,
            "has_wiki": True,
            "applied": [],
            "failures": [],
            "notes": [],
            "plan_blocked": [],
        }
        repo = {"name": "sayagaki", "id": 1, "archived": False, "private": False}
        with patch.object(
            ol,
            "gh_ok",
            return_value=(True, {"id": 99, "name": "sayagaki"}, ""),
        ):
            ol.apply_repo("DataKnifeAI", repo, report)
        self.assertTrue(report["failures"])
        self.assertFalse(report["applied"])


class PublicReportTests(unittest.TestCase):
    def test_public_view_drops_ruleset_and_protection_payloads(self):
        report = {
            "name": "sayagaki",
            "private": False,
            "archived": False,
            "drift": [],
            "ruleset": {"bypass_actors": [{"actor_id": 2, "actor_type": "RepositoryRole"}]},
            "protection": {"required_pull_request_reviews": {"required_approving_review_count": 0}},
            "notes": ["ok"],
        }
        view = ol.public_report_view(report)
        self.assertNotIn("ruleset", view)
        self.assertNotIn("protection", view)
        self.assertEqual(view["name"], "sayagaki")

    def test_private_apply_notes_are_not_copied_onto_public_reread(self):
        private_apply = {
            "private": True,
            "applied": ["Dependabot alerts"],
            "failures": [],
            "notes": ["scan-enable request failed: private detail"],
            "plan_blocked": ["secret scanning not applied: private repo"],
        }
        public_latest = {
            "private": False,
            "name": "opened",
            "drift": [],
            "notes": [],
            "plan_blocked": [],
            "failures": [],
        }
        merged = ol.merge_apply_into_reread(private_apply, public_latest)
        blob = json.dumps(merged)
        self.assertNotIn("private detail", blob)
        self.assertNotIn("private repo", blob)
        self.assertEqual(merged["applied"], ["Dependabot alerts"])

    def test_apply_notes_survive_successful_reread(self):
        apply_report = {
            "private": False,
            "applied": [],
            "failures": [],
            "notes": ["Dependabot security updates not enabled: 403"],
            "plan_blocked": [],
        }
        latest = {
            "private": False,
            "notes": ["fresh audit"],
            "plan_blocked": [],
            "failures": [],
            "drift": ["Dependabot security updates are off"],
        }
        merged = ol.merge_apply_into_reread(apply_report, latest)
        self.assertTrue(
            any("Dependabot security updates not enabled" in n for n in merged["notes"])
        )


class GraphQLPolicyTests(unittest.TestCase):
    def test_policy_for_requires_matching_node_id(self):
        repo = {"name": "X", "node_id": "R_A"}
        policies = {
            "R_B": {
                "name": "X",
                "id": "R_B",
                "issueCreationPolicy": "COLLABORATORS_ONLY",
            }
        }
        self.assertEqual(ol.policy_for(repo, policies), {})

    def test_policy_for_uses_node_id(self):
        repo = {"name": "renamed", "node_id": "R_A"}
        policies = {
            "R_A": {"name": "renamed", "id": "R_A", "issueCreationPolicy": "COLLABORATORS_ONLY"}
        }
        self.assertEqual(ol.policy_for(repo, policies)["id"], "R_A")


class InsufficientScopeTests(unittest.TestCase):
    def test_resource_not_accessible_is_insufficient_scope(self) -> None:
        self.assertTrue(
            ol.insufficient_scope("gh: HTTP 403: Resource not accessible by integration")
        )
        self.assertFalse(ol.insufficient_scope("Branch not protected"))

    def test_unreadable_public_rulesets_are_notes_not_drift(self) -> None:
        report: dict = {
            "name": "sayagaki",
            "private": False,
            "drift": [],
            "notes": [],
            "plan_blocked": [],
        }
        ol.record_unreadable(
            report,
            private=False,
            kind="rulesets",
            err="HTTP 403: Resource not accessible by integration",
        )
        self.assertFalse(report["drift"])
        self.assertTrue(any("admin token" in n.lower() for n in report["notes"]))

    def test_other_unreadable_public_errors_stay_drift(self) -> None:
        report: dict = {
            "name": "sayagaki",
            "private": False,
            "drift": [],
            "notes": [],
            "plan_blocked": [],
        }
        ol.record_unreadable(report, private=False, kind="rulesets", err="HTTP 500: boom")
        self.assertTrue(report["drift"])


class LimitedTokenFieldTests(unittest.TestCase):
    def test_empty_bypass_without_admin_is_unverified(self) -> None:
        detail = _creation_only(bypass_actors=[])
        drift, notes = ol.ruleset_drift(detail, admin=False)
        self.assertFalse(any("missing bypass" in item for item in drift))
        self.assertTrue(any("bypass" in n.lower() for n in notes))

    def test_partial_bypass_without_admin_is_still_drift(self) -> None:
        detail = _creation_only(
            bypass_actors=[
                {"actor_id": None, "actor_type": "OrganizationAdmin", "bypass_mode": "always"},
            ]
        )
        drift, notes = ol.ruleset_drift(detail, admin=False)
        self.assertTrue(any("missing bypass" in item for item in drift))
        self.assertFalse(notes)

    def test_empty_bypass_with_admin_is_drift(self) -> None:
        detail = _creation_only(bypass_actors=[])
        drift, notes = ol.ruleset_drift(detail, admin=True)
        self.assertTrue(any("missing bypass" in item for item in drift))
        self.assertFalse(notes)

    def test_missing_security_payload_without_admin_is_unverified(self) -> None:
        drift, notes = ol.secret_scanning_drift(None, admin=False)
        self.assertFalse(drift)
        self.assertTrue(notes)

    def test_disabled_scanning_with_admin_is_drift(self) -> None:
        security = {
            "secret_scanning": {"status": "disabled"},
            "secret_scanning_push_protection": {"status": "disabled"},
        }
        drift, notes = ol.secret_scanning_drift(security, admin=True)
        self.assertIn("secret scanning is not enabled", drift)
        self.assertFalse(notes)

    def test_disabled_scanning_without_admin_is_still_drift(self) -> None:
        security = {
            "secret_scanning": {"status": "disabled"},
            "secret_scanning_push_protection": {"status": "disabled"},
        }
        drift, notes = ol.secret_scanning_drift(security, admin=False)
        self.assertIn("secret scanning is not enabled", drift)
        self.assertFalse(notes)

    def test_missing_status_with_admin_is_unverified_not_disabled(self) -> None:
        drift, notes = ol.secret_scanning_drift(None, admin=True)
        self.assertFalse(drift)
        self.assertTrue(notes)

    def test_mixed_none_and_disabled_without_admin(self) -> None:
        security = {
            "secret_scanning": {"status": "disabled"},
            "secret_scanning_push_protection": {},
        }
        drift, notes = ol.secret_scanning_drift(security, admin=False)
        self.assertEqual(drift, ["secret scanning is not enabled"])
        self.assertTrue(any("push protection" in n.lower() for n in notes))
        self.assertFalse(any("is not enabled" in n for n in notes))


class RulesetPutRetryTests(unittest.TestCase):
    def test_put_drops_integration_bypass_after_422(self) -> None:
        body = {
            "name": ol.RULESET_NAME,
            "bypass_actors": [
                {"actor_id": None, "actor_type": "OrganizationAdmin", "bypass_mode": "always"},
                {"actor_id": 999, "actor_type": "Integration", "bypass_mode": "always"},
            ],
        }
        calls: list[dict] = []

        def fake_ok(args, input_obj=None):
            calls.append(input_obj)
            if input_obj and any(
                a.get("actor_type") == "Integration" for a in input_obj.get("bypass_actors") or []
            ):
                return False, None, "HTTP 422: Integration must be part of the ruleset source"
            return True, {}, ""

        with patch.object(ol, "gh_ok", side_effect=fake_ok):
            ok, err, sent = ol.put_ruleset("DataKnifeAI/sayagaki", 1, body)
        self.assertTrue(ok)
        self.assertEqual(err, "")
        self.assertEqual(len(calls), 2)
        self.assertFalse(any(a.get("actor_type") == "Integration" for a in sent["bypass_actors"]))


class WorkflowTests(unittest.TestCase):
    def test_pull_request_runs_tests_not_apply(self):
        path = os.path.join(
            os.path.dirname(__file__), "..", ".github", "workflows", "org-lockdown.yml"
        )
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        self.assertIn("pull_request:", text)
        self.assertIn("test_org_lockdown.py", text)
        self.assertIn("github.event_name == 'schedule'", text)
        self.assertIn("github.event_name == 'workflow_dispatch'", text)
        self.assertNotIn("continue-on-error:", text)
        self.assertIn("needs.audit.result == 'success'", text)
        self.assertIn("github.event.repository.default_branch", text)
        apply_idx = text.find("name: Apply missing lockdown")
        apply_block = text[apply_idx:]
        self.assertIn("github.event_name == 'schedule'", apply_block)
        self.assertNotIn("github.event.inputs.mode == 'apply'", apply_block)


if __name__ == "__main__":
    unittest.main()
