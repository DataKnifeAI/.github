#!/usr/bin/env python3
"""Sync DataKnifeAI org open PRs onto GitHub Project \"Open PRs\"."""
from __future__ import annotations

import json
import os
import subprocess
import sys

OWNER_DEFAULT = "DataKnifeAI"
NUMBER_DEFAULT = "1"

PR_QUERY = """
query($owner: String!, $cursor: String) {
  organization(login: $owner) {
    repositories(first: 100, after: $cursor, orderBy: {field: UPDATED_AT, direction: DESC}) {
      pageInfo { hasNextPage endCursor }
      nodes {
        name
        isArchived
        isFork
        pullRequests(first: 50, states: OPEN, orderBy: {field: UPDATED_AT, direction: DESC}) {
          pageInfo { hasNextPage }
          nodes {
            number
            title
            url
            isDraft
            mergeable
            reviewDecision
            author { login }
            labels(first: 8) { nodes { name } }
            commits(last: 1) {
              nodes {
                commit {
                  oid
                  statusCheckRollup { state }
                }
              }
            }
          }
        }
      }
    }
  }
}
"""

ITEMS_QUERY = """
query($owner: String!, $number: Int!, $cursor: String) {
  organization(login: $owner) {
    projectV2(number: $number) {
      id
      fields(first: 30) {
        nodes {
          __typename
          ... on ProjectV2SingleSelectField {
            id
            name
            options { id name }
          }
        }
      }
      items(first: 50, after: $cursor) {
        pageInfo { hasNextPage endCursor }
        nodes {
          id
          isArchived
          content {
            __typename
            ... on PullRequest { url }
          }
        }
      }
    }
  }
}
"""


def column(pr: dict) -> str:
    if pr.get("reviewDecision") == "CHANGES_REQUESTED":
        return "Changes requested"
    if pr.get("mergeable") == "CONFLICTING":
        return "Conflicts"
    if pr.get("checks") in ("FAILURE", "ERROR"):
        return "Checks failing"
    if (
        pr.get("reviewDecision") == "APPROVED"
        and pr.get("mergeable") == "MERGEABLE"
        and pr.get("checks") == "SUCCESS"
    ):
        return "Ready"
    return "In review"


def family(repo: str) -> str:
    if repo.startswith("high-command"):
        return "High Command"
    if repo.endswith("-mcp"):
        return "MCP"
    if repo == "bolster" or repo.startswith("agent-"):
        return "Fleet"
    return "Org"


def _gh(args: list[str], input_text: str | None = None) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    return subprocess.run(
        ["gh", *args],
        input=input_text,
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )


def gql(query: str, variables: dict | None = None) -> dict:
    body = {"query": query, "variables": variables or {}}
    r = _gh(["api", "graphql", "--input", "-"], input_text=json.dumps(body))
    if r.returncode != 0:
        err = (r.stderr or r.stdout or "").strip()
        if "Projects" in err or "INSUFFICIENT" in err or "Resource not accessible" in err:
            print(
                "Grant Organization permission Projects: Read and write on "
                "dkai-sayagaki, then Accept the new permission on the org "
                "installation. GITHUB_TOKEN cannot write org projects.",
                file=sys.stderr,
            )
        print(err[-2000:], file=sys.stderr)
        sys.exit(2)
    data = json.loads(r.stdout)
    errors = data.get("errors") or []
    if errors:
        msg = json.dumps(errors)
        if "Projects" in msg or "INSUFFICIENT" in msg or "Resource not accessible" in msg:
            print(
                "Grant Organization permission Projects: Read and write on "
                "dkai-sayagaki, then Accept the new permission on the org "
                "installation.",
                file=sys.stderr,
            )
        print(msg, file=sys.stderr)
        sys.exit(2)
    return data["data"]


def list_open_prs(owner: str) -> list[dict]:
    rows: list[dict] = []
    cursor = None
    while True:
        variables: dict = {"owner": owner}
        if cursor:
            variables["cursor"] = cursor
        data = gql(PR_QUERY, variables)
        repos = data["organization"]["repositories"]
        for repo in repos["nodes"]:
            if repo["isArchived"] or repo["isFork"]:
                continue
            prs = repo["pullRequests"]
            if prs["pageInfo"]["hasNextPage"]:
                print(
                    f"warn: {repo['name']} has more than 50 open PRs; extra rows skipped",
                    file=sys.stderr,
                )
            for pr in prs["nodes"]:
                oid = None
                checks = None
                commits = pr.get("commits", {}).get("nodes") or []
                if commits:
                    c = commits[0]["commit"]
                    oid = c.get("oid")
                    roll = c.get("statusCheckRollup")
                    checks = roll.get("state") if roll else None
                rows.append(
                    {
                        "repo": repo["name"],
                        "number": pr["number"],
                        "title": pr["title"],
                        "url": pr["url"],
                        "draft": pr["isDraft"],
                        "mergeable": pr["mergeable"],
                        "reviewDecision": pr["reviewDecision"],
                        "author": (pr.get("author") or {}).get("login"),
                        "labels": [
                            n["name"]
                            for n in (pr.get("labels") or {}).get("nodes") or []
                        ],
                        "headSha": oid,
                        "checks": checks,
                    }
                )
        if not repos["pageInfo"]["hasNextPage"]:
            break
        cursor = repos["pageInfo"]["endCursor"]
    return rows


def load_project(owner: str, number: int) -> tuple[dict, list[dict]]:
    fields: dict | None = None
    items: list[dict] = []
    cursor = None
    while True:
        data = gql(
            ITEMS_QUERY,
            {"owner": owner, "number": number, "cursor": cursor},
        )
        project = data["organization"]["projectV2"]
        if project is None:
            print(f"project {owner}/{number} not found", file=sys.stderr)
            sys.exit(2)
        if fields is None:
            fields = project
        for node in project["items"]["nodes"]:
            items.append(node)
        if not project["items"]["pageInfo"]["hasNextPage"]:
            break
        cursor = project["items"]["pageInfo"]["endCursor"]
    return fields, items


def _select_field(project: dict, name: str) -> dict | None:
    for node in project["fields"]["nodes"]:
        if node.get("name") == name and node.get("options"):
            return node
    return None


def _option_id(field: dict, name: str) -> str | None:
    for opt in field["options"]:
        if opt["name"] == name:
            return opt["id"]
    return None


def _run_write(args: list[str], dry_run: bool) -> dict | None:
    if dry_run:
        print("dry-run", " ".join(args))
        return {"id": "dry-run"}
    r = _gh(args)
    if r.returncode != 0:
        print((r.stderr or r.stdout or "")[-1500:], file=sys.stderr)
        sys.exit(2)
    text = (r.stdout or "").strip()
    if not text:
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None


def _set_select(
    project_id: str,
    item_id: str,
    field: dict,
    value: str,
    dry_run: bool,
) -> None:
    opt = _option_id(field, value)
    if opt is None:
        print(f"missing option {value!r} on field {field['name']!r}", file=sys.stderr)
        sys.exit(2)
    _run_write(
        [
            "project",
            "item-edit",
            "--id",
            item_id,
            "--project-id",
            project_id,
            "--field-id",
            field["id"],
            "--single-select-option-id",
            opt,
        ],
        dry_run,
    )


def sync(owner: str, number: str, dry_run: bool) -> dict:
    prs = list_open_prs(owner)
    project, items = load_project(owner, int(number))
    status_field = _select_field(project, "Status")
    family_field = _select_field(project, "Family")
    if status_field is None:
        print("Status single-select field missing on the project", file=sys.stderr)
        sys.exit(2)
    project_id = project["id"]

    by_url: dict[str, dict] = {}
    for item in items:
        content = item.get("content") or {}
        url = content.get("url")
        if url:
            by_url[url] = item

    added = updated = archived = unarchived = 0
    open_urls = {pr["url"] for pr in prs}

    for pr in prs:
        url = pr["url"]
        item = by_url.get(url)
        item_id: str | None = None
        if item is None:
            added_item = _run_write(
                [
                    "project",
                    "item-add",
                    number,
                    "--owner",
                    owner,
                    "--url",
                    url,
                    "--format",
                    "json",
                ],
                dry_run,
            )
            item_id = (added_item or {}).get("id")
            added += 1
        else:
            item_id = item["id"]
            if item.get("isArchived"):
                _run_write(
                    [
                        "project",
                        "item-archive",
                        number,
                        "--owner",
                        owner,
                        "--id",
                        item_id,
                        "--undo",
                    ],
                    dry_run,
                )
                unarchived += 1
        if not item_id:
            print(f"no project item id for {url}", file=sys.stderr)
            sys.exit(2)
        _set_select(project_id, item_id, status_field, column(pr), dry_run)
        if family_field is not None:
            _set_select(project_id, item_id, family_field, family(pr["repo"]), dry_run)
        updated += 1

    for url, item in by_url.items():
        if url in open_urls:
            continue
        if item.get("isArchived"):
            continue
        _run_write(
            [
                "project",
                "item-archive",
                number,
                "--owner",
                owner,
                "--id",
                item["id"],
            ],
            dry_run,
        )
        archived += 1

    summary = {
        "open_prs": len(prs),
        "added": added,
        "updated": updated,
        "unarchived": unarchived,
        "archived": archived,
    }
    print(json.dumps(summary))
    return summary


def main() -> int:
    owner = os.environ.get("BOARD_OWNER", OWNER_DEFAULT)
    number = os.environ.get("BOARD_NUMBER", NUMBER_DEFAULT)
    dry_run = os.environ.get("DRY_RUN", "") in ("1", "true", "yes")
    sync(owner, number, dry_run)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
