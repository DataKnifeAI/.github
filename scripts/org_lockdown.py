#!/usr/bin/env python3
"""Audit or apply the DataKnifeAI public-repo lockdown baseline.

Modes:
  audit  Report drift and exit 1 when public non-archived repos are missing controls.
  apply  Add missing per-repo controls only. Never change visibility, never require
         1+ reviews, never lower an existing review count, never replace branch
         protection or rules that could not be read. Forks keep contribution
         lockdown and the branch-creation ruleset, not classic default-branch
         protection. Never add pull_request_target auto-merge.

Auth: GH_TOKEN, GITHUB_TOKEN, or ORG_LOCKDOWN_TOKEN (preferred when set).
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from typing import Any
from urllib.parse import quote

ORG_DEFAULT = "DataKnifeAI"
RULESET_NAME = "Restrict branch creation to collaborators"
CONTRIBUTORS_TEAM_ID = 21028896
REQUIRED_BYPASS = [
    {"actor_id": None, "actor_type": "OrganizationAdmin", "bypass_mode": "always"},
    {"actor_id": 5, "actor_type": "RepositoryRole", "bypass_mode": "always"},  # admin
    {"actor_id": 2, "actor_type": "RepositoryRole", "bypass_mode": "always"},  # maintain
    {"actor_id": 4, "actor_type": "RepositoryRole", "bypass_mode": "always"},  # write
    {"actor_id": CONTRIBUTORS_TEAM_ID, "actor_type": "Team", "bypass_mode": "always"},
]
# Cursor, CodeRabbit, Dependabot — keep when GitHub accepts them on the repo.
OPTIONAL_INTEGRATION_BYPASS = [29110, 347564, 1210556]
APPROVAL_POLICY = "all_external_contributors"


class GhError(RuntimeError):
    def __init__(self, args: list[str], code: int, stderr: str, stdout: str):
        super().__init__(stderr.strip() or stdout.strip() or f"gh exited {code}")
        self.args_list = args
        self.code = code
        self.stderr = stderr
        self.stdout = stdout


def token() -> str:
    for key in ("ORG_LOCKDOWN_TOKEN", "GH_TOKEN", "GITHUB_TOKEN"):
        value = os.environ.get(key, "").strip()
        if value:
            return value
    # Local operator runs can reuse the active gh keyring session. Never print it.
    proc = subprocess.run(
        ["gh", "auth", "token"],
        text=True,
        capture_output=True,
    )
    if proc.returncode == 0:
        return proc.stdout.strip()
    return ""


def gh(args: list[str], input_obj: Any | None = None, ok: tuple[int, ...] = (0,)) -> Any:
    env = os.environ.copy()
    tok = token()
    if tok:
        env["GH_TOKEN"] = tok
        env["GITHUB_TOKEN"] = tok
    cmd = ["gh", *args]
    proc = subprocess.run(
        cmd,
        input=None if input_obj is None else json.dumps(input_obj),
        text=True,
        capture_output=True,
        env=env,
    )
    if proc.returncode not in ok:
        raise GhError(args, proc.returncode, proc.stderr, proc.stdout)
    out = proc.stdout.strip()
    if not out:
        return None
    try:
        return json.loads(out)
    except json.JSONDecodeError:
        return out


def gh_ok(args: list[str], input_obj: Any | None = None) -> tuple[bool, Any, str]:
    try:
        return True, gh(args, input_obj=input_obj), ""
    except GhError as exc:
        return False, None, str(exc)


def list_repos(org: str) -> list[dict[str, Any]]:
    repos = gh(["api", "--paginate", f"orgs/{org}/repos?per_page=100&type=all"])
    if not isinstance(repos, list):
        raise RuntimeError("unexpected repo list payload")
    return repos


def graphql_policies(org: str, names: list[str]) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for i in range(0, len(names), 20):
        chunk = names[i : i + 20]
        parts = []
        for idx, name in enumerate(chunk):
            alias = f"r{idx}"
            parts.append(
                f'{alias}: repository(owner:{json.dumps(org)}, name:{json.dumps(name)}) {{'
                " name id issueCreationPolicy pullRequestCreationPolicy hasWikiEnabled"
                " isArchived isPrivate }"
            )
        query = "query { " + " ".join(parts) + " }"
        data = gh(["api", "graphql", "-f", f"query={query}"])
        payload = data.get("data") if isinstance(data, dict) else None
        if not payload:
            continue
        for value in payload.values():
            if value and value.get("id"):
                result[value["id"]] = value
    return result


def policy_for(repo: dict[str, Any], policies: dict[str, dict[str, Any]]) -> dict[str, Any]:
    node = repo.get("node_id")
    if not node:
        return {}
    value = policies.get(node) or {}
    if value.get("id") != node:
        return {}
    return value


def bypass_key(actor: dict[str, Any]) -> tuple[Any, Any, Any]:
    return (actor.get("actor_type"), actor.get("actor_id"), actor.get("bypass_mode") or "always")


def actor_identity(actor: dict[str, Any]) -> tuple[Any, Any]:
    return (actor.get("actor_type"), actor.get("actor_id"))


def required_bypass_present(actors: list[dict[str, Any]]) -> list[str]:
    have = {
        actor_identity(actor): (actor.get("bypass_mode") or "always") for actor in actors
    }
    missing = []
    for req in REQUIRED_BYPASS:
        mode = have.get(actor_identity(req))
        if mode != req["bypass_mode"]:
            missing.append(
                f"{req['actor_type']}:{req['actor_id']}:{req['bypass_mode']}"
            )
    return missing


def merge_bypass_actors(
    existing_actors: list[dict[str, Any]] | None,
    *,
    include_optional: bool,
) -> list[dict[str, Any]]:
    """Keep unrelated actors. Required actors use their intended bypass mode.

    Optional integrations are added only when creating a ruleset. A repair must
    not introduce an integration GitHub may reject and then fail the required
    update.
    """
    required_mode = {actor_identity(req): req["bypass_mode"] for req in REQUIRED_BYPASS}
    actors: list[dict[str, Any]] = []
    seen = set()
    for actor in existing_actors or []:
        key = actor_identity(actor)
        if key in seen:
            continue
        seen.add(key)
        actors.append(
            {
                "actor_id": actor.get("actor_id"),
                "actor_type": actor.get("actor_type"),
                "bypass_mode": required_mode.get(key, actor.get("bypass_mode") or "always"),
            }
        )
    for req in REQUIRED_BYPASS:
        key = actor_identity(req)
        if key in seen:
            continue
        seen.add(key)
        actors.append(
            {
                "actor_id": req.get("actor_id"),
                "actor_type": req.get("actor_type"),
                "bypass_mode": req.get("bypass_mode") or "always",
            }
        )
    if include_optional:
        for integration_id in OPTIONAL_INTEGRATION_BYPASS:
            key = ("Integration", integration_id)
            if key in seen:
                continue
            seen.add(key)
            actors.append(
                {
                    "actor_id": integration_id,
                    "actor_type": "Integration",
                    "bypass_mode": "always",
                }
            )
    return actors


def ruleset_create_body(existing_actors: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    return {
        "name": RULESET_NAME,
        "target": "branch",
        "enforcement": "active",
        "bypass_actors": merge_bypass_actors(existing_actors, include_optional=True),
        "conditions": {"ref_name": {"include": ["~ALL"], "exclude": []}},
        "rules": [{"type": "creation"}],
    }


def creation_covers_all_branches(detail: dict[str, Any]) -> bool:
    ref_name = (detail.get("conditions") or {}).get("ref_name") or {}
    include = ref_name.get("include") or []
    exclude = ref_name.get("exclude") or []
    return "~ALL" in include and not exclude


def dedicated_creation_ruleset(detail: dict[str, Any]) -> bool:
    others = [
        rule.get("type")
        for rule in (detail.get("rules") or [])
        if rule.get("type") and rule.get("type") != "creation"
    ]
    return not others


def ruleset_owned_by_repository(item: dict[str, Any]) -> bool:
    source_type = item.get("source_type")
    if not isinstance(source_type, str) or not source_type.strip():
        return False
    return source_type.lower() in {"repository", "repo"}


def owned_ruleset(items: list[dict[str, Any]], name: str) -> dict[str, Any] | None:
    for item in items:
        if item.get("name") == name and ruleset_owned_by_repository(item):
            return item
    return None


def list_repo_rulesets(full: str) -> tuple[bool, list[dict[str, Any]], str]:
    path = f"repos/{full}/rulesets?per_page=100&includes_parents=false"
    try:
        data = gh(["api", "--paginate", path])
    except GhError as exc:
        return False, [], str(exc)
    items = data if isinstance(data, list) else []
    owned = [item for item in items if isinstance(item, dict) and ruleset_owned_by_repository(item)]
    return True, owned, ""


def ruleset_repair_reasons(detail: dict[str, Any]) -> list[str]:
    if not dedicated_creation_ruleset(detail):
        return ["branch-creation ruleset is mixed with other rules"]
    reasons = []
    if detail.get("enforcement") != "active":
        reasons.append("branch-creation ruleset is not active")
    rule_types = [rule.get("type") for rule in detail.get("rules") or []]
    if "creation" not in rule_types:
        reasons.append("branch-creation ruleset missing creation rule")
    if not creation_covers_all_branches(detail):
        reasons.append("branch-creation ruleset does not cover all branches")
    missing_bypass = required_bypass_present(detail.get("bypass_actors") or [])
    if missing_bypass:
        reasons.append(
            "branch-creation ruleset missing bypass: " + ", ".join(missing_bypass)
        )
    return reasons


def repo_is_admin(repo: dict[str, Any]) -> bool:
    return (repo.get("permissions") or {}).get("admin") is True


def ruleset_drift(detail: dict[str, Any], *, admin: bool) -> tuple[list[str], list[str]]:
    """Empty/omitted bypass lists from GITHUB_TOKEN are unverified. A partial list is real drift."""
    reasons = ruleset_repair_reasons(detail)
    actors = detail["bypass_actors"] if "bypass_actors" in detail else None
    unreadable = actors is None or (isinstance(actors, list) and not actors)
    if admin or not unreadable:
        return reasons, []
    kept = [
        item
        for item in reasons
        if not item.startswith("branch-creation ruleset missing bypass:")
    ]
    notes = []
    if len(kept) < len(reasons):
        notes.append("ruleset bypass actors unverified without admin token")
    return kept, notes


def _scan_status(security: dict[str, Any] | None, key: str) -> str | None:
    if not security:
        return None
    block = security.get(key)
    if not isinstance(block, dict):
        return None
    status = block.get("status")
    return status if isinstance(status, str) and status else None


def secret_scanning_drift(
    security: dict[str, Any] | None, *, admin: bool
) -> tuple[list[str], list[str]]:
    """Explicit disabled is drift. Missing status is unverified, never 'is not enabled'."""
    pairs = (
        (_scan_status(security, "secret_scanning"), "secret scanning"),
        (
            _scan_status(security, "secret_scanning_push_protection"),
            "secret scanning push protection",
        ),
    )
    drift: list[str] = []
    notes: list[str] = []
    for status, label in pairs:
        if status == "enabled":
            continue
        if status == "disabled":
            drift.append(f"{label} is not enabled")
            continue
        notes.append(f"{label} unverified without admin token" if not admin else f"{label} status unverified")
    return drift, notes


def ruleset_repair_body(
    detail: dict[str, Any],
) -> tuple[dict[str, Any] | None, list[str]]:
    """Patch the creation rule and required bypass actors. Keep other rules.

    Coverage is widened to ~ALL only when every current rule is a creation rule.
    Widening a ruleset that also carries unrelated rules would apply those rules
    to every branch.
    """
    notes: list[str] = []
    if not dedicated_creation_ruleset(detail):
        return None, [
            "mixed ruleset left unchanged; split creation into a dedicated ruleset"
        ]
    rules = [dict(rule) for rule in (detail.get("rules") or [])]
    other_rules = [rule for rule in rules if rule.get("type") != "creation"]
    if not any(rule.get("type") == "creation" for rule in rules):
        rules.append({"type": "creation"})
    conditions = detail.get("conditions")
    if not creation_covers_all_branches(detail):
        if other_rules:
            notes.append(
                "creation coverage left unchanged so unrelated rules are not broadened"
            )
        else:
            conditions = {"ref_name": {"include": ["~ALL"], "exclude": []}}
    if not conditions:
        return None, notes or ["ruleset conditions missing; repair skipped"]
    return (
        {
            "name": detail.get("name") or RULESET_NAME,
            "target": detail.get("target") or "branch",
            "enforcement": "active",
            "bypass_actors": merge_bypass_actors(
                detail.get("bypass_actors") or [],
                include_optional=False,
            ),
            "conditions": conditions,
            "rules": rules,
        },
        notes,
    )


def status_check_app_id(check: dict[str, Any]) -> int:
    # GET uses null for "any app". PUT requires an integer; -1 keeps that meaning.
    app_id = check.get("app_id", -1)
    if app_id is None:
        return -1
    return int(app_id)


def protection_put_body(existing: dict[str, Any] | None) -> dict[str, Any]:
    reviews = {
        "dismiss_stale_reviews": True,
        "require_code_owner_reviews": False,
        "required_approving_review_count": 0,
    }
    rsc = None
    restrictions = None
    linear = True
    conversation = True
    block_creations = False
    lock_branch = False
    allow_fork_syncing = False
    if existing:
        current_reviews = existing.get("required_pull_request_reviews") or {}
        reviews["dismiss_stale_reviews"] = bool(
            current_reviews.get("dismiss_stale_reviews", True)
        )
        reviews["require_code_owner_reviews"] = bool(
            current_reviews.get("require_code_owner_reviews", False)
        )
        # Zero is the floor for new protection. An existing count stays, including
        # a deliberate stricter gate. Never raise a count that is already set.
        existing_count = current_reviews.get("required_approving_review_count")
        if isinstance(existing_count, int) and not isinstance(existing_count, bool):
            reviews["required_approving_review_count"] = existing_count
        if "require_last_push_approval" in current_reviews:
            reviews["require_last_push_approval"] = bool(
                current_reviews["require_last_push_approval"]
            )
        dismissal = named_actor_lists(
            current_reviews.get("dismissal_restrictions"), keys=("users", "teams")
        )
        if dismissal:
            reviews["dismissal_restrictions"] = dismissal
        review_bypass = named_actor_lists(
            current_reviews.get("bypass_pull_request_allowances"),
            keys=("users", "teams", "apps"),
        )
        if review_bypass:
            reviews["bypass_pull_request_allowances"] = review_bypass
        src = existing.get("required_status_checks")
        if src:
            contexts = src.get("contexts") or []
            checks = src.get("checks") or []
            if contexts or checks:
                rsc = {"strict": bool(src.get("strict")), "contexts": contexts}
                if checks:
                    rsc["checks"] = [
                        {"context": c["context"], "app_id": status_check_app_id(c)}
                        for c in checks
                    ]
        if existing.get("restrictions"):
            restrictions = {
                "users": [u["login"] for u in existing["restrictions"].get("users", [])],
                "teams": [t["slug"] for t in existing["restrictions"].get("teams", [])],
                "apps": [a["slug"] for a in existing["restrictions"].get("apps", [])],
            }
        linear = bool(existing.get("required_linear_history", {}).get("enabled", True))
        conversation = bool(
            existing.get("required_conversation_resolution", {}).get("enabled", True)
        )
        block_creations = bool(existing.get("block_creations", {}).get("enabled", False))
        lock_branch = bool(existing.get("lock_branch", {}).get("enabled", False))
        allow_fork_syncing = bool(
            existing.get("allow_fork_syncing", {}).get("enabled", False)
        )
    return {
        "required_status_checks": rsc,
        "enforce_admins": False,
        "required_pull_request_reviews": reviews,
        "restrictions": restrictions,
        "required_linear_history": linear,
        "allow_force_pushes": False,
        "allow_deletions": False,
        "block_creations": block_creations,
        "required_conversation_resolution": conversation,
        "lock_branch": lock_branch,
        "allow_fork_syncing": allow_fork_syncing,
    }


def protection_drift(existing: dict[str, Any] | None) -> list[str]:
    if not existing:
        return ["classic default-branch protection missing"]
    drift = []
    reviews = existing.get("required_pull_request_reviews")
    if not reviews:
        drift.append("pull request required before merge is off")
    if existing.get("enforce_admins", {}).get("enabled"):
        drift.append("enforce_admins is on, expected off for solo-dev")
    if existing.get("allow_force_pushes", {}).get("enabled"):
        drift.append("force pushes are allowed on the default branch")
    if existing.get("allow_deletions", {}).get("enabled"):
        drift.append("default branch deletion is allowed")
    return drift


def branch_protection_endpoint(full: str, branch: str) -> str:
    # One path segment. Reserved characters such as "#" must not truncate the URL.
    return f"repos/{full}/branches/{quote(branch, safe='')}/protection"


def endpoint_state(path: str) -> str:
    """Return enabled, disabled, or unreadable for a GitHub 204/404 toggle."""
    ok, _, err = gh_ok(["api", path])
    if ok:
        return "enabled"
    if "404" in err or "Not Found" in err:
        return "disabled"
    return "unreadable"


def created_recently(repo: dict[str, Any], days: int) -> bool:
    raw = repo.get("created_at")
    if not raw:
        return False
    created = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    return created >= datetime.now(timezone.utc) - timedelta(days=days)


def named_actor_lists(
    block: Any, keys: tuple[str, ...] = ("users", "teams", "apps")
) -> dict[str, list[str]] | None:
    if not isinstance(block, dict):
        return None
    names: dict[str, list[str]] = {}
    for key in keys:
        labels: list[str] = []
        for item in block.get(key) or []:
            if isinstance(item, str) and item:
                labels.append(item)
            elif isinstance(item, dict):
                label = item.get("login") or item.get("slug") or ""
                if label:
                    labels.append(label)
        if labels:
            names[key] = labels
    return names or None


def automated_security_fixes_state(body: Any) -> str:
    if not isinstance(body, dict):
        return "unreadable"
    if body.get("paused"):
        return "paused"
    if body.get("enabled"):
        return "enabled"
    return "disabled"


def resolve_live_repo(
    org: str, name: str, expected_id: Any
) -> tuple[dict[str, Any] | None, str]:
    ok, live, err = gh_ok(["api", f"repos/{org}/{name}"])
    if not ok or not isinstance(live, dict):
        return None, err or "repository unreadable"
    if expected_id is not None and live.get("id") != expected_id:
        return None, f"repository identity mismatch for {org}/{name}"
    return live, ""


PUBLIC_REPORT_KEYS = frozenset(
    {
        "name",
        "id",
        "private",
        "archived",
        "fork",
        "default_branch",
        "created_at",
        "drift",
        "plan_blocked",
        "notes",
        "applied",
        "failures",
        "has_wiki",
        "issue_creation_policy",
        "pull_request_creation_policy",
        "protection_state",
        "rulesets_readable",
        "ruleset_id",
        "secret_scanning",
        "secret_scanning_push_protection",
        "dependabot_alerts",
        "dependabot_security_updates",
        "default_workflow_permissions",
        "fork_pr_approval_policy",
        "actions_enabled",
    }
)


def public_report_view(report: dict[str, Any]) -> dict[str, Any]:
    return {key: report[key] for key in PUBLIC_REPORT_KEYS if key in report}


def merge_apply_into_reread(
    apply_report: dict[str, Any], latest: dict[str, Any]
) -> dict[str, Any]:
    merged = dict(latest)
    merged["applied"] = list(apply_report.get("applied") or [])
    merged["failures"] = list(apply_report.get("failures") or [])
    if apply_report.get("private") and not latest.get("private"):
        return merged
    notes = list(latest.get("notes") or [])
    for note in apply_report.get("notes") or []:
        if note not in notes:
            notes.append(note)
    merged["notes"] = notes
    blocked = list(latest.get("plan_blocked") or [])
    for item in apply_report.get("plan_blocked") or []:
        if item not in blocked:
            blocked.append(item)
    merged["plan_blocked"] = blocked
    return merged


def insufficient_scope(err: str) -> bool:
    text = (err or "").lower()
    return "resource not accessible" in text or "must have admin" in text


def record_unreadable(
    report: dict[str, Any],
    *,
    private: bool,
    kind: str,
    err: str,
) -> None:
    """Scope-limited reads are notes; other public read failures stay drift."""
    if private:
        report["plan_blocked"].append(f"{kind} unavailable: {err}")
        return
    if insufficient_scope(err):
        report["notes"].append(f"{kind} unreadable without admin token: {err}")
        return
    report["drift"].append(f"{kind} unreadable: {err}")


def protection_confirmed_missing(err: str) -> bool:
    return "Branch not protected" in err or "404" in err


def record_protection(
    report: dict[str, Any],
    private: bool,
    ok: bool,
    protection: Any,
    err: str,
) -> None:
    """Keep a failed read distinct from a branch GitHub says is unprotected."""
    if ok and isinstance(protection, dict):
        report["protection"] = protection
        report["protection_state"] = "present"
        if not private:
            report["drift"].extend(protection_drift(protection))
        else:
            blocked = protection_drift(protection)
            if blocked:
                report["notes"].append("private protection drift: " + "; ".join(blocked))
        return

    report["protection"] = None
    plan_limited = private or "Upgrade to GitHub Pro" in err or "403" in err
    if private and plan_limited:
        report["protection_state"] = "unavailable"
        report["plan_blocked"].append(f"classic protection unavailable: {err}")
        return
    if protection_confirmed_missing(err):
        report["protection_state"] = "missing"
        if not private:
            report["drift"].append("classic default-branch protection missing")
        return
    report["protection_state"] = "unreadable"
    record_unreadable(report, private=private, kind="classic protection", err=err)


def inspect_repo(org: str, repo: dict[str, Any], policies: dict[str, Any]) -> dict[str, Any]:
    name = repo["name"]
    full = f"{org}/{name}"
    archived = bool(repo.get("archived"))
    private = bool(repo.get("private"))
    report: dict[str, Any] = {
        "name": name,
        "id": repo.get("id"),
        "node_id": repo.get("node_id"),
        "private": private,
        "archived": archived,
        "fork": bool(repo.get("fork")),
        "default_branch": repo.get("default_branch") or "main",
        "created_at": repo.get("created_at"),
        "drift": [],
        "plan_blocked": [],
        "notes": [],
        "applied": [],
        "failures": [],
    }
    policy = policy_for(repo, policies)
    wiki = policy.get("hasWikiEnabled")
    if wiki is None:
        wiki = repo.get("has_wiki")
    report["has_wiki"] = wiki
    issue_policy = policy.get("issueCreationPolicy")
    pr_policy = policy.get("pullRequestCreationPolicy") or (
        (repo.get("pull_request_creation_policy") or "").upper() or None
    )
    report["issue_creation_policy"] = issue_policy
    report["pull_request_creation_policy"] = pr_policy

    if wiki:
        report["drift"].append("wiki is enabled")
    if not issue_policy:
        report["drift"].append("issue creation policy is unverified")
    elif issue_policy not in ("COLLABORATORS_ONLY", "collaborators_only"):
        report["drift"].append(f"issue creation policy is {issue_policy}")
    if not pr_policy:
        report["drift"].append("pull request creation policy is unverified")
    elif pr_policy not in ("COLLABORATORS_ONLY", "collaborators_only"):
        report["drift"].append(f"pull request creation policy is {pr_policy}")

    if archived:
        report["notes"].append("archived; writes skipped")
        return report

    if not repo_is_admin(repo) or repo.get("security_and_analysis") is None:
        ok_live, live, _err_live = gh_ok(["api", f"repos/{full}"])
        if ok_live and isinstance(live, dict):
            repo = dict(repo)
            if live.get("permissions"):
                repo["permissions"] = live["permissions"]
            if "security_and_analysis" in live:
                repo["security_and_analysis"] = live["security_and_analysis"]

    ok, rulesets, err = list_repo_rulesets(full)
    report["rulesets_readable"] = ok
    matching = None
    if not ok:
        record_unreadable(report, private=private, kind="rulesets", err=err)
    else:
        matching = owned_ruleset(rulesets, RULESET_NAME)
        if not matching:
            if private:
                report["plan_blocked"].append("branch-creation ruleset missing (private/Free)")
            else:
                report["drift"].append("branch-creation ruleset missing")
        else:
            ok_detail, detail, err_detail = gh_ok(
                ["api", f"repos/{full}/rulesets/{matching['id']}"]
            )
            if ok_detail and isinstance(detail, dict):
                report["ruleset_id"] = detail.get("id")
                report["ruleset"] = detail
                admin = repo_is_admin(repo)
                drift, notes = ruleset_drift(detail, admin=admin)
                report["drift"].extend(drift)
                report["notes"].extend(notes)
            else:
                record_unreadable(
                    report, private=private, kind="ruleset detail", err=err_detail
                )

    if repo.get("fork"):
        report["protection"] = None
        report["protection_state"] = "skipped"
        report["notes"].append(
            "fork; classic default-branch protection left unchanged"
        )
    else:
        branch = report["default_branch"]
        ok_prot, protection, err_prot = gh_ok(
            ["api", branch_protection_endpoint(full, branch)]
        )
        record_protection(report, private, ok_prot, protection, err_prot)

    security = repo.get("security_and_analysis")
    scan_drift, scan_notes = secret_scanning_drift(
        security if isinstance(security, dict) else None,
        admin=repo_is_admin(repo),
    )
    if isinstance(security, dict):
        report["secret_scanning"] = _scan_status(security, "secret_scanning")
        report["secret_scanning_push_protection"] = _scan_status(
            security, "secret_scanning_push_protection"
        )
    else:
        report["secret_scanning"] = None
        report["secret_scanning_push_protection"] = None
    report["notes"].extend(scan_notes)
    if not private:
        report["drift"].extend(scan_drift)

    alerts = endpoint_state(f"repos/{full}/vulnerability-alerts")
    ok_fix, fix_body, err_fix = gh_ok(["api", f"repos/{full}/automated-security-fixes"])
    if ok_fix:
        updates = automated_security_fixes_state(fix_body)
    elif "404" in err_fix or "Not Found" in err_fix:
        updates = "disabled"
    else:
        updates = "unreadable"
    report["dependabot_alerts"] = alerts
    report["dependabot_security_updates"] = updates
    if not private:
        if alerts == "disabled":
            report["drift"].append("Dependabot alerts are off")
        elif alerts == "unreadable":
            report["notes"].append("Dependabot alerts unverified without admin token")
        if updates == "paused":
            report["notes"].append(
                "Dependabot security updates are paused; resume them in repository settings"
            )
        elif updates == "disabled":
            report["drift"].append("Dependabot security updates are off")
        elif updates == "unreadable":
            report["notes"].append(
                "Dependabot security updates unverified without admin token"
            )

    ok_wf, workflow_perms, err_wf = gh_ok(
        ["api", f"repos/{full}/actions/permissions/workflow"]
    )
    if ok_wf and isinstance(workflow_perms, dict):
        report["default_workflow_permissions"] = workflow_perms.get(
            "default_workflow_permissions"
        )
        if workflow_perms.get("default_workflow_permissions") != "read":
            report["drift"].append("Actions default workflow permissions are not read")
    else:
        record_unreadable(
            report, private=private, kind="Actions workflow permissions", err=err_wf
        )

    ok_appr, approval, err_appr = gh_ok(
        ["api", f"repos/{full}/actions/permissions/fork-pr-contributor-approval"]
    )
    if ok_appr and isinstance(approval, dict):
        report["fork_pr_approval_policy"] = approval.get("approval_policy")
        if approval.get("approval_policy") not in (
            APPROVAL_POLICY,
            "first_time_contributors",
            "first_time_contributors_new_to_github",
        ):
            report["drift"].append(
                f"fork PR contributor approval is {approval.get('approval_policy')}"
            )
        elif approval.get("approval_policy") != APPROVAL_POLICY:
            report["notes"].append(
                f"fork PR approval is {approval.get('approval_policy')}; target {APPROVAL_POLICY}"
            )
    else:
        if private:
            report["plan_blocked"].append(f"fork PR approval unavailable: {err_appr}")
        else:
            report["notes"].append(f"fork PR approval unreadable: {err_appr}")

    ok_actions, actions_perms, err_actions = gh_ok(
        ["api", f"repos/{full}/actions/permissions"]
    )
    if ok_actions and isinstance(actions_perms, dict):
        report["actions_enabled"] = actions_perms.get("enabled")
        if actions_perms.get("enabled") is False:
            report["notes"].append("Actions are disabled; left unchanged")
    else:
        report["notes"].append(f"Actions permissions unreadable: {err_actions}")

    return report


def put_ruleset(
    full: str, ruleset_id: Any, body: dict[str, Any]
) -> tuple[bool, str, dict[str, Any]]:
    """PUT a ruleset. On 422, drop Integration bypass actors and retry once."""
    args = [
        "api",
        "-X",
        "PUT",
        f"repos/{full}/rulesets/{ruleset_id}",
        "--input",
        "-",
    ]
    ok, _, err = gh_ok(args, input_obj=body)
    if ok:
        return True, "", body
    actors = list(body.get("bypass_actors") or [])
    if "422" not in (err or "") or not any(
        actor.get("actor_type") == "Integration" for actor in actors
    ):
        return False, err, body
    retry = dict(body)
    retry["bypass_actors"] = [
        actor for actor in actors if actor.get("actor_type") != "Integration"
    ]
    ok_retry, _, err_retry = gh_ok(args, input_obj=retry)
    if ok_retry:
        return True, "", retry
    return False, err_retry or err, retry


def repair_branch_creation_ruleset(full: str, ruleset_id: Any, report: dict[str, Any]) -> None:
    """Re-read the ruleset being updated and patch it without dropping other rules."""
    ok_detail, detail, err_detail = gh_ok(["api", f"repos/{full}/rulesets/{ruleset_id}"])
    if not ok_detail or not isinstance(detail, dict):
        report["failures"].append(
            f"ruleset repair skipped: detail unreadable: {err_detail}"
        )
        return
    reasons = ruleset_repair_reasons(detail)
    if not reasons:
        return
    body, notes = ruleset_repair_body(detail)
    if body is None:
        report["failures"].extend(notes or ["ruleset repair skipped"])
        return
    coverage_only = reasons == ["branch-creation ruleset does not cover all branches"]
    if coverage_only and notes:
        report["failures"].extend(notes)
        return
    ok_upd, err_upd, _sent = put_ruleset(full, ruleset_id, body)
    if ok_upd:
        report["applied"].append("repaired branch-creation ruleset")
        report["notes"].extend(notes)
    else:
        report["failures"].append(f"ruleset repair failed: {err_upd}")


def apply_classic_protection(full: str, report: dict[str, Any]) -> None:
    state = report.get("protection_state")
    if state in {"skipped", "unavailable"}:
        return
    ok_live, live, err_live = gh_ok(
        ["api", branch_protection_endpoint(full, report["default_branch"])]
    )
    if ok_live and isinstance(live, dict):
        existing = live
        if not protection_drift(existing):
            return
    elif protection_confirmed_missing(err_live):
        existing = None
    else:
        report["failures"].append(
            f"protection update skipped: reread failed: {err_live}"
        )
        return
    body = protection_put_body(existing)
    ok_prot, _, err_prot = gh_ok(
        [
            "api",
            "-X",
            "PUT",
            branch_protection_endpoint(full, report["default_branch"]),
            "--input",
            "-",
        ],
        input_obj=body,
    )
    if ok_prot:
        report["applied"].append("solo-dev default-branch protection")
    else:
        report["failures"].append(f"protection update failed: {err_prot}")


def apply_dependabot(full: str, report: dict[str, Any], *, failure_bucket: str) -> None:
    """Enable Dependabot only when the dedicated status endpoint says it is off."""
    if report.get("dependabot_alerts") == "disabled":
        ok_dep, _, err_dep = gh_ok(
            ["api", "-X", "PUT", f"repos/{full}/vulnerability-alerts"]
        )
        if ok_dep:
            report["applied"].append("Dependabot alerts")
        else:
            report[failure_bucket].append(f"Dependabot alerts enable failed: {err_dep}")
    if report.get("dependabot_security_updates") in {"paused"}:
        report["notes"].append(
            "Dependabot security updates are paused; resume them in repository settings"
        )
    elif report.get("dependabot_security_updates") == "disabled":
        ok_fix, _, err_fix = gh_ok(
            ["api", "-X", "PUT", f"repos/{full}/automated-security-fixes"]
        )
        if ok_fix:
            report["applied"].append("Dependabot security updates")
        else:
            report["notes"].append(f"Dependabot security updates not enabled: {err_fix}")


def apply_repo(org: str, repo: dict[str, Any], report: dict[str, Any]) -> None:
    live, err = resolve_live_repo(org, repo["name"], report.get("id"))
    if live is None:
        report["failures"].append(f"apply skipped: {err}")
        return
    repo = live
    name = repo["name"]
    full = f"{org}/{name}"
    if repo.get("archived"):
        report["notes"].append("apply skipped: archived")
        return

    if report.get("has_wiki"):
        ok, _, err = gh_ok(["api", "-X", "PATCH", f"repos/{full}", "-F", "has_wiki=false"])
        if ok:
            report["applied"].append("wiki disabled")
            report["has_wiki"] = False
        else:
            report["failures"].append(f"wiki disable failed: {err}")

    node_id = repo.get("node_id")
    if node_id and (
        report.get("issue_creation_policy") != "COLLABORATORS_ONLY"
        or str(report.get("pull_request_creation_policy") or "").upper()
        not in ("COLLABORATORS_ONLY",)
    ):
        mutation = (
            "mutation($id:ID!){ updateRepository(input:{repositoryId:$id,"
            " issueCreationPolicy:COLLABORATORS_ONLY,"
            " pullRequestCreationPolicy:COLLABORATORS_ONLY})"
            " { repository { issueCreationPolicy pullRequestCreationPolicy } } }"
        )
        ok, _, err = gh_ok(
            ["api", "graphql", "-f", f"query={mutation}", "-f", f"id={node_id}"]
        )
        if ok:
            report["applied"].append("collaborator-only issue/PR policy")
        else:
            report["failures"].append(f"issue/PR policy update failed: {err}")

    if not repo.get("private"):
        matching = None
        ok, rulesets, err = list_repo_rulesets(full)
        if ok:
            matching = owned_ruleset(rulesets, RULESET_NAME)
            if not matching:
                body = ruleset_create_body()
                ok_create, _, err_create = gh_ok(
                    ["api", "-X", "POST", f"repos/{full}/rulesets", "--input", "-"],
                    input_obj=body,
                )
                if not ok_create:
                    # Retry without optional integration bypass actors.
                    body["bypass_actors"] = [
                        a
                        for a in body["bypass_actors"]
                        if a.get("actor_type") != "Integration"
                    ]
                    ok_create, _, err_create = gh_ok(
                        ["api", "-X", "POST", f"repos/{full}/rulesets", "--input", "-"],
                        input_obj=body,
                    )
                if ok_create:
                    report["applied"].append("created branch-creation ruleset")
                else:
                    report["failures"].append(f"ruleset create failed: {err_create}")
            else:
                repair_branch_creation_ruleset(full, matching["id"], report)
        else:
            report["failures"].append(f"ruleset list failed: {err}")

        if not repo.get("fork"):
            apply_classic_protection(full, report)

        security_body = {
            "security_and_analysis": {
                "secret_scanning": {"status": "enabled"},
                "secret_scanning_push_protection": {"status": "enabled"},
            }
        }
        if report.get("secret_scanning") != "enabled" or report.get(
            "secret_scanning_push_protection"
        ) != "enabled":
            ok_sec, _, err_sec = gh_ok(
                ["api", "-X", "PATCH", f"repos/{full}", "--input", "-"],
                input_obj=security_body,
            )
            if ok_sec:
                report["applied"].append("secret scanning and push protection")
            else:
                report["plan_blocked"].append(f"secret scanning not applied: {err_sec}")

        apply_dependabot(full, report, failure_bucket="failures")
    if repo.get("private"):
        apply_dependabot(full, report, failure_bucket="plan_blocked")
        if report.get("secret_scanning") != "enabled" or report.get(
            "secret_scanning_push_protection"
        ) != "enabled":
            ok_sec, _, err_sec = gh_ok(
                ["api", "-X", "PATCH", f"repos/{full}", "--input", "-"],
                input_obj={
                    "security_and_analysis": {
                        "secret_scanning": {"status": "enabled"},
                        "secret_scanning_push_protection": {"status": "enabled"},
                    }
                },
            )
            if ok_sec:
                report["applied"].append("secret scanning and push protection")
            else:
                report["plan_blocked"].append(f"secret scanning not applied: {err_sec}")

    if report.get("default_workflow_permissions") not in (None, "read"):
        ok_wf, _, err_wf = gh_ok(
            [
                "api",
                "-X",
                "PUT",
                f"repos/{full}/actions/permissions/workflow",
                "--input",
                "-",
            ],
            input_obj={
                "default_workflow_permissions": "read",
                "can_approve_pull_request_reviews": False,
            },
        )
        if ok_wf:
            report["applied"].append("Actions default workflow permissions read")
        else:
            report["failures"].append(f"workflow permissions update failed: {err_wf}")

    if report.get("fork_pr_approval_policy") and report.get(
        "fork_pr_approval_policy"
    ) != APPROVAL_POLICY:
        ok_appr, _, err_appr = gh_ok(
            [
                "api",
                "-X",
                "PUT",
                f"repos/{full}/actions/permissions/fork-pr-contributor-approval",
                "--input",
                "-",
            ],
            input_obj={"approval_policy": APPROVAL_POLICY},
        )
        if ok_appr:
            report["applied"].append(f"fork PR approval {APPROVAL_POLICY}")
        else:
            report["notes"].append(f"fork PR approval not updated: {err_appr}")


def summarize(reports: list[dict[str, Any]], mode: str) -> dict[str, Any]:
    public_required = [
        r for r in reports if not r["private"] and not r["archived"]
    ]
    blocking = []
    for report in public_required:
        remaining = list(report.get("drift") or [])
        if mode == "apply":
            # Recompute later; here collect remaining drift plus failures.
            remaining.extend(report.get("failures") or [])
        if remaining:
            blocking.append({"name": report["name"], "drift": remaining})
    wiki_on = [r["name"] for r in reports if r.get("has_wiki")]
    return {
        "mode": mode,
        "repos": len(reports),
        "wiki_still_enabled": wiki_on,
        "public_blocking": blocking,
        "archived": [r["name"] for r in reports if r["archived"]],
        "private": [r["name"] for r in reports if r["private"]],
        "private_count": sum(1 for r in reports if r["private"]),
    }


def private_output_redacted() -> bool:
    return os.environ.get("ORG_LOCKDOWN_REDACT_PRIVATE", "").strip().lower() in {
        "1",
        "true",
        "yes",
    }


def redact_private_reports(
    reports: list[dict[str, Any]], summary: dict[str, Any]
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Drop private repository names and settings from workflow-visible output."""
    if not private_output_redacted():
        return reports, summary
    private_names = {r["name"] for r in reports if r.get("private")}
    shown = dict(summary)
    shown["private"] = []
    shown["wiki_still_enabled"] = [
        name for name in summary.get("wiki_still_enabled") or [] if name not in private_names
    ]
    shown["archived"] = [
        name for name in summary.get("archived") or [] if name not in private_names
    ]
    shown["private_redacted"] = summary.get("private_count", len(private_names))
    return [r for r in reports if not r.get("private")], shown


def print_report(reports: list[dict[str, Any]], summary: dict[str, Any]) -> None:
    shown_reports, shown_summary = redact_private_reports(reports, summary)
    shown_reports = [public_report_view(report) for report in shown_reports]
    print(json.dumps({"summary": shown_summary, "repos": shown_reports}, indent=2, default=str))
    print("\n# lockdown summary", file=sys.stderr)
    redacted_note = ""
    if private_output_redacted():
        redacted_note = f" private_redacted={shown_summary.get('private_redacted', 0)}"
    print(
        f"mode={shown_summary['mode']} repos={shown_summary['repos']} "
        f"wiki_still_enabled={len(shown_summary['wiki_still_enabled'])} "
        f"public_blocking={len(shown_summary['public_blocking'])}{redacted_note}",
        file=sys.stderr,
    )
    for item in shown_summary["public_blocking"]:
        print(f"- {item['name']}: {'; '.join(item['drift'])}", file=sys.stderr)
    hidden_failures = 0
    for report in reports:
        if private_output_redacted() and report.get("private"):
            if report.get("failures"):
                hidden_failures += 1
            continue
        if report.get("applied"):
            print(f"applied {report['name']}: {', '.join(report['applied'])}", file=sys.stderr)
        if report.get("failures"):
            print(f"failures {report['name']}: {'; '.join(report['failures'])}", file=sys.stderr)
        if report.get("plan_blocked"):
            print(
                f"plan-blocked {report['name']}: {'; '.join(report['plan_blocked'])}",
                file=sys.stderr,
            )
    if hidden_failures:
        print(f"private_failures_redacted={hidden_failures}", file=sys.stderr)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--org", default=ORG_DEFAULT)
    parser.add_argument("--mode", choices=("audit", "apply"), default="audit")
    parser.add_argument(
        "--recent-days",
        type=int,
        default=0,
        help="If >0, only consider repos created in the last N days.",
    )
    parser.add_argument(
        "--repo",
        action="append",
        default=[],
        help="Limit to one or more repository names.",
    )
    parser.add_argument(
        "--fail-on-public-drift",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Exit 1 when public repos still have drift (audit default). Schedule apply uses --no-fail-on-public-drift so apply can run.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if not token():
        print(
            "No GH_TOKEN, GITHUB_TOKEN, ORG_LOCKDOWN_TOKEN, or gh auth session is available.",
            file=sys.stderr,
        )
        return 2

    repos = list_repos(args.org)
    if args.repo:
        wanted = set(args.repo)
        repos = [r for r in repos if r["name"] in wanted]
    if args.recent_days > 0:
        repos = [r for r in repos if created_recently(r, args.recent_days)]

    policies = graphql_policies(args.org, [r["name"] for r in repos])
    reports = [inspect_repo(args.org, repo, policies) for repo in repos]

    if args.mode == "apply":
        by_name = {r["name"]: r for r in repos}
        for report in reports:
            apply_repo(args.org, by_name[report["name"]], report)
        # Re-read after writes so remaining drift is accurate. Match the
        # repository that was written by id so a rename cannot attach those
        # writes to a different repository that reused the name.
        refreshed = list_repos(args.org)
        refreshed_by_id = {repo.get("id"): repo for repo in refreshed}
        paired: list[tuple[dict[str, Any], dict[str, Any] | None]] = []
        for report in reports:
            paired.append((report, refreshed_by_id.get(report.get("id"))))
        policies = graphql_policies(
            args.org,
            [repo["name"] for _, repo in paired if repo],
        )
        new_reports = []
        for report, latest_repo in paired:
            if latest_repo is None:
                kept = dict(report)
                kept["failures"] = list(report.get("failures") or []) + [
                    "post-apply verification could not finish: repository id missing"
                ]
                kept["notes"] = list(report.get("notes") or []) + [
                    "verification could not finish after apply"
                ]
                new_reports.append(kept)
                continue
            latest = inspect_repo(args.org, latest_repo, policies)
            new_reports.append(merge_apply_into_reread(report, latest))
        reports = new_reports

    summary = summarize(reports, args.mode)
    print_report(reports, summary)
    if args.fail_on_public_drift and summary["public_blocking"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
