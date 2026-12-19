# DataKnifeAI repository settings

Recommended **common pattern** for first-party (non-fork) repositories in the [DataKnifeAI](https://github.com/DataKnifeAI) organization.

Aligned with the org mission: keep work **maintainable**, **automated**, and **stable**, and prefer setups that stay operable without one-off heroics. See [`ORG_BRANDING.md`](ORG_BRANDING.md) for identity and principles.

Branch protection defaults assume a **solo maintainer** — safe and automatable, not multi-reviewer gates. Adjust when the org grows ([details](#default-branch-protection--rulesets)).

Related: [`PROJECT_SETUP.md`](PROJECT_SETUP.md) (agent skills / `AGENTS.md` / Cloud workspace), [`REPO_PRESENTATION.md`](REPO_PRESENTATION.md) (description, topics, README hero), [`NAMING.md`](NAMING.md), [`ORG_BRANDING.md`](ORG_BRANDING.md), [`GITLAB_MIRROR.md`](GITLAB_MIRROR.md).

**GitLab mirrors:** first-party repos under [`dk-raas/dkai`](https://gitlab.com/groups/dk-raas/dkai) follow the same solo-dev intent, with an explicit **CI/Mirror exception** so GitHub Actions can force-push with `GITLAB_TOKEN`. See GitLab [`PROJECT_SETTINGS.md`](https://gitlab.com/dk-raas/dkai/gitlab-profile/-/blob/main/docs/PROJECT_SETTINGS.md) (source overlay: [`gitlab-profile/docs/PROJECT_SETTINGS.md`](../gitlab-profile/docs/PROJECT_SETTINGS.md)).

This document describes the **target** state. Existing repos may drift; prefer fixing settings intentionally (new repos first, then high-traffic product repos) rather than bulk-changing everything at once. Contribution lockdown ([below](#contribution-lockdown)) and the [key-theft baseline](#key-theft-baseline) are the exceptions: they are applied org-wide so public repos stay readable while wiki pages, stray branches, and leaked tokens are harder to abuse. A scheduled audit/apply workflow keeps existing and new public repos on that baseline.

## Scope

| Kind | Apply this pattern? |
|------|---------------------|
| First-party product / infra / tooling repos | Yes |
| Org meta repo (`.github`) | Yes (docs live in-repo; keep the surface small) |
| Private repos on free GitHub plans | Apply what the plan allows; classic branch protection / rulesets may be unavailable |
| Forks of upstream projects | Partial — see [Forks](#forks) |

Org-level rulesets (if enabled later) should encode the same defaults so new repos inherit them. Organization rulesets need the `admin:org` token scope, and GitHub documents org rulesets for Team and Enterprise plans. DataKnifeAI is on GitHub Free; contribution lockdown therefore uses per-repository settings and rulesets.

## New repository defaults

Use these when creating a repo (UI or `gh repo create` / `gh repo edit`).

| Setting | Recommended | Notes |
|---------|-------------|--------|
| Default branch | `main` | Already universal across first-party repos |
| Issues | **On** | Track work in the owning repo unless there is a deliberate hub |
| Issue creation | **Collaborators only** | See [Contribution lockdown](#contribution-lockdown) |
| Pull request creation | **Collaborators only** | See [Contribution lockdown](#contribution-lockdown) |
| Projects | On (optional) | Harmless default; use org/user projects if preferred |
| Wiki | **Off** | Prefer Markdown in the repo (`README` / `docs/`) so docs version with code |
| Downloads | Off | Legacy “Downloads” tab; unused |
| Squash merge | **On** (preferred path) | Keeps `main` readable; matches linear-history protection |
| Merge commit | On or off | Optional; squash is the default contributor path |
| Rebase merge | On or off | Optional |
| Delete branch on merge | **On** | Avoids stale head branches |
| Auto-merge | Optional | Useful once required checks exist; not required |
| Allow force push / branch deletion on default | **Off** | Enforced via protection / rulesets |

Example:

```bash
gh repo edit DataKnifeAI/<repo> \
  --default-branch main \
  --enable-issues \
  --enable-projects \
  --enable-squash-merge \
  --delete-branch-on-merge \
  --allow-update-branch \
  --enable-wiki=false
```

## Contribution lockdown

Only DataKnifeAI collaborators may open issues, create branches, and open pull requests. Public read access stays on. Issues stay enabled. Solo maintainers and org admins keep write access so they can still branch, open PRs, and merge under the [solo-dev protection](#default-branch-protection--rulesets) model (PR required, **0** required reviews).

GitHub expresses “org members only” as **collaborators only**. The org default repository permission is **write**, both current members (`surrealwolf`, `majorblue7`) are collaborators, and there are no outside collaborators. Adding an outside collaborator later would also grant that person collaborator contribution rights.

| Control | Setting | How |
|---------|---------|-----|
| Issues | Collaborators only | GraphQL `updateRepository` → `issueCreationPolicy: COLLABORATORS_ONLY` |
| Pull requests | Collaborators only | REST `pull_request_creation_policy=collaborators_only` (also GraphQL `pullRequestCreationPolicy`) |
| Branch creation | Bypass list only | Repository ruleset **Restrict branch creation to collaborators**: `creation` on `~ALL` |

### Branch-creation ruleset bypass

Keep these actors on the ruleset so members and automation can still create branches:

- Organization admin
- Repository roles: admin (`5`), maintain (`2`), write (`4`)
- Team `contributors`
- GitHub Apps GitHub accepts on that repo: Cursor, CodeRabbit, and Dependabot when the repo allows Dependabot as a bypass actor

GitHub rejected GitHub Actions and the ARC runner app as ruleset bypass actors (`must be part of the ruleset source or owner organization`). Workflows that create branches with `GITHUB_TOKEN` may need a UI check if GitHub later allows adding Actions.

### Plan and permission limits

- **Org rulesets:** not created. Current `gh` token scopes are `repo`, `read:org`, `workflow`, and `gist`. Listing or creating org rulesets requires `admin:org`.
- **Private repos** (`gitops-fleet`, `workstation-setup`, `ripknife-configs`): issue and PR collaborator-only policies are set. Branch rulesets stay unavailable on GitHub Free private repositories until the plan includes that feature.
- **Archived repos** (`democratic-csi`, `freya`, `windrose-server-k8s`, `satisfactory-server-k8s`): GitHub rejects setting writes while archived.
- New repositories do **not** inherit this lockdown until an org ruleset exists or the same per-repo settings are applied at creation.

Apply the same three controls on every new public repo. After `gh auth refresh -h github.com -s admin:org` and a plan that supports org rulesets, encode the branch-creation ruleset once at org level so new repos inherit it.

## Key-theft baseline

Public read access stays on: clone, browse, and release download. Repositories stay public. Issues, pull requests, and Actions stay enabled. The goal is to reduce key and inference theft from writable or unmonitored surfaces.

| Control | Target | Notes |
|---------|--------|--------|
| Wiki | **Off** on every org repo the API allows | Prefer Markdown in the repo (`README` / `docs/`). Wiki pages are a common place for stray tokens and are not reviewed like git history |
| Secret scanning | **On** for public repos | GitHub Free allows this on public repositories |
| Secret scanning push protection | **On** for public repos | Blocks pushes that contain known secret patterns |
| Dependabot alerts | **On** where the API allows | Includes private Free repos when GitHub accepts the call |
| Dependabot security updates | **On** when alerts can be enabled | Does not add version-update ecosystems by itself |
| Actions default token | **Read** | Workflows that need write must request it explicitly |
| Fork PR workflows | Require approval for **all external contributors** | First-time approval is the minimum; public repos accept the stricter policy |
| Visibility | Unchanged | Do not make public repos private as part of this baseline |

Private Free repos (`gitops-fleet`, `workstation-setup`, `ripknife-configs`): wiki off and collaborator issue/PR policy where the API allows. Secret scanning is not available on those private Free repos. Rulesets and classic protection stay blocked until the plan includes them.

Archived repos (`democratic-csi`, `freya`, `windrose-server-k8s`, `satisfactory-server-k8s`) already have wiki off. GitHub rejects setting writes while archived.

### Lockdown CI

After the lockdown CI change lands on `main`, [`DataKnifeAI/.github`](https://github.com/DataKnifeAI/.github) runs `.github/workflows/org-lockdown.yml` daily and on `workflow_dispatch`. The matching script is `scripts/org_lockdown.py`.

- **Audit** (default dispatch, and the first scheduled job) reports drift and fails when a public non-archived repo is missing wiki-off, collaborator issue/PR policy, the branch-creation ruleset, solo-dev default-branch protection, secret scanning/push protection, Dependabot alerts, or Actions read tokens.
- **Apply** (scheduled after audit, or dispatch `mode=apply`) adds missing per-repo controls only. It never changes visibility, never sets required reviews to 1+, and never adds `pull_request_target` auto-merge.
- New repos are covered by the daily sweep. Org webhooks are unavailable without `admin:org_hook`, so the schedule is the create-time backstop.

`GITHUB_TOKEN` can list some public metadata. Reading protection, rulesets, and security settings across the org, and applying changes, needs a dedicated secret:

```bash
# Create a PAT with repo + read:org (admin:org optional). Paste it when prompted.
gh secret set ORG_LOCKDOWN_TOKEN -R DataKnifeAI/.github
```

`ADMIN_ORG_TOKEN` is accepted as an alias. Do not commit the token or print it in logs.

Local dry run:

```bash
python3 scripts/org_lockdown.py --mode audit --org DataKnifeAI
python3 scripts/org_lockdown.py --mode apply --org DataKnifeAI --repo sayagaki
```

### Org-level settings still blocked

Current operator token scopes are `repo`, `read:org`, `workflow`, and `gist`. Org writes need `admin:org`. Until that scope is refreshed, apply these in the GitHub UI as an org owner:

1. Add `sayagaki` to the `contributors` team with **Write** if it is still missing. The team already has write on the other org repos.
2. Settings → Member privileges → Base permissions: **Read**. Owners keep admin. Confirm `surrealwolf` can still administer repos and `majorblue7` still has write through `contributors`.
3. Disable members deleting repositories, changing visibility, and inviting outside collaborators, if those toggles are safe for the two-person org.
4. Settings → Code security: enable secret scanning, push protection, Dependabot alerts, and dependency graph for **new** repositories. Set a security configuration as the default for new repos if the UI offers it.
5. Do **not** require org 2FA yet. `majorblue7` still has 2FA disabled; requiring it would lock that member out. Enable 2FA on that account first, then turn on the org requirement.
6. Org rulesets: skip on GitHub Free unless the API or UI actually accepts them.

## Default branch protection / rulesets

**Assumption:** DataKnifeAI is operated as a **solo developer** org today (and has been for a long time). Protection should keep `main` safe and automation-friendly without locking the sole maintainer behind review gates that nobody can fulfill. When the org grows, tighten—see [When the org grows](#when-the-org-grows).

Protect `main` (the default branch) on every **public** first-party repo that accepts contributions or automation.

### Classic branch protection (solo-dev defaults)

Target shape:

| Rule | Recommended (solo) | Notes |
|------|--------------------|--------|
| Require a pull request before merging | **Yes** | Keeps history reviewable and CI attachable even without a second person |
| Required approving reviews | **0** | Reviews are optional for solo; do not require 1+ until there is someone to approve |
| Dismiss stale reviews | **Yes** | Harmless if approvals are unused; useful if informal reviews happen |
| Require review from Code Owners | **Off** | Add only with a real `CODEOWNERS` file and more than one reviewer |
| Require conversation resolution | **Optional / Yes** | Useful so open threads are not forgotten; does not block solo merges by itself |
| Require linear history | **Yes** (preferred) | Pairs with squash (or rebase) as the contributor path |
| Require status checks to pass | **Only when CI exists and is reliable** | Name real check contexts; never invent empty required lists |
| Require branches to be up to date | **Yes** (`strict`) **only with real checks** | Skip until required checks are configured |
| Do not allow force pushes | **Yes** (deny) | Protect default branch history |
| Do not allow deletions | **Yes** (deny) | Protect default branch |
| Include administrators (`enforce_admins`) | **Off** (soft) for solo | Avoid locking the sole maintainer out when checks flake; tradeoff is admins can bypass. Turn on when a second person (or stable CI) makes self-bypass less necessary |

Empty required-check lists with “strict” up-to-date only are a weak gate and noise. Prefer either real check names or omitting required checks until CI is wired.

### Rulesets (optional overlay)

Repository rulesets are fine for additive policy (for example Copilot code review on the default branch, block force-push / deletion, or [restrict branch creation](#contribution-lockdown)). Prefer **one clear story**: either classic protection plus a small ruleset overlay, or a single ruleset that encodes the same intent. Avoid duplicating conflicting review requirements—especially do not layer a “1 approval” ruleset on top of solo classic protection. The branch-creation ruleset is additive and does not change required reviews.

### When the org grows

Bump protection when there is more than one active maintainer or external contributors who need a real review gate:

| Change | Target |
|--------|--------|
| Required approving reviews | **1** (or more for sensitive repos) |
| `CODEOWNERS` | Add and keep accurate; optionally require code-owner review |
| Include administrators | **On** so admins follow the same path |
| Org rulesets | Encode the shared defaults, including contribution lockdown, so new repos inherit them |
| Required status checks | Keep requiring only checks that actually run and stay green |

Do not bulk-tighten every repo overnight; raise the floor on high-traffic product repos first, then new repos by default.

## Dependabot and security basics

| Control | Recommended |
|---------|-------------|
| Dependabot version updates | Enable `.github/dependabot.yml` for ecosystems the repo actually uses (`gomod`, `pip`, `npm`, `docker`, `github-actions`, `terraform`, …) on a weekly cadence |
| Vulnerability alerts / Dependabot security updates | **On** for first-party repos |
| Secret scanning / push protection | **On** for public repos; private Free repos cannot enable secret scanning |
| `CODEOWNERS` | Optional for solo; add when multiple maintainers make review routing useful |

Do not add Dependabot ecosystems “for completeness” in repos with no lockfile or package manifest.

## Forks

Forks exist to track or contribute upstream. They intentionally differ:

- **Issues off** (typical) — avoid splitting reports away from upstream
- Issue and pull request creation still use **collaborators only**, matching the org lockdown
- Public forks also get the branch-creation ruleset when the plan allows
- Default branch may remain upstream’s (`main` or `master`)
- Do **not** force org branding, org issue templates, or full product protection onto forks unless the fork is permanently diverged into a first-party product
- Merge / delete-branch settings may stay loose; treat the fork as a mirror or contribution staging area

When a fork becomes a long-lived DataKnifeAI product, graduate it: enable issues, adopt `main` if needed, and apply this document’s first-party pattern.

## Relation to `sunobe`

Reusable CI lives in [`DataKnifeAI/sunobe`](https://github.com/DataKnifeAI/sunobe) (`workflow_call` workflows, composite actions, and GitLab `include:` templates). [`DataKnifeAI/github-workflows`](https://github.com/DataKnifeAI/github-workflows) is a **frozen** second repo — existing `uses:` stay valid until that family migrates.

- Callers stay `@main` until a family tag exists (`go-v1`, `harbor-v1`). Do not reuse game-server `v1` for a new family.
- After a consumer wires reusable workflows, add those job/check names to **required status checks** on `main` so automation actually gates merges.
- Mirror / security reusable workflows (GitLab push, Trivy, game-server verify) are opt-in per repo; protection should only require checks that the repo runs.
- GitLab side: mirrored projects must allow Maintainer push **and** force-push on `main` so `push-gitlab-mirror` succeeds—documented under GitLab [PROJECT_SETTINGS — CI/Mirror exception](https://gitlab.com/dk-raas/dkai/gitlab-profile/-/blob/main/docs/PROJECT_SETTINGS.md#cimirror-exception-github--gitlab-direct-push). That is intentionally looser than “no force push” on GitHub `main`.

Settings keep the branch **stable**; reusable workflows keep verification **automated** and consistent across consumers.

## Alignment snapshot (review notes)

Observed across org-owned non-fork repos (representative audit; not a live dashboard):

**Mostly aligned (with solo-dev assumption)**

- Default branch `main`
- Issues and projects enabled
- All three merge strategies enabled; downloads off
- Where classic protection exists: PR required, often **0** required approvals, dismiss stale reviews, linear history, conversation resolution, no force push / no branch deletion
- No `CODEOWNERS` files in sampled repos (appropriate for solo)

**Common drift (fix toward this doc)**

| Area | Drift |
|------|--------|
| Wiki | **Off** on every org repo the API allowed, including public forks |
| Delete branch on merge | On for an older core set (and `.github`); **off** on many newer repos |
| Auto-merge | Enabled only on an outlier (`high-command-mcp`) |
| Branch protection | Solo-dev classic protection on public non-archived repos, including `sayagaki` |
| Enforce admins | Often **on** on older protected repos; solo default prefers **off** (document tradeoff if leaving on) |
| Required status checks | Strict up-to-date with **empty** check lists on some protected repos — clear or wire real CI |
| Rulesets | High Command keeps Copilot-review rulesets; public repos also have **Restrict branch creation to collaborators** |
| Contribution lockdown | Collaborator-only issues and PRs on writable repos; archived repos stay read-only |
| Dependabot config | Present on a small minority |
| Vulnerability alerts | On for public repos; private Free repos accept Dependabot alerts |
| Secret scanning | On with push protection for public repos; unavailable on private Free repos |
| Private repos | Branch protection / rulesets blocked without a paid plan feature |

Forks (separate): issues disabled; some default to `master`; not held to the first-party checklist.

## Applying changes safely

1. Set **new** repos to this pattern at creation time, including wiki off, collaborator-only issue/PR creation, and the branch-creation ruleset on public repos.
2. Rely on the [lockdown CI](#lockdown-ci) daily sweep to catch new repos and remaining drift.
3. For other settings, change existing repos in small batches; verify CI check names before requiring them.
4. Private repos: enable whatever the plan allows; consider public + careful secrets hygiene, or a plan that includes protection, for repos that need hard gates.

```bash
# Example: align merge hygiene on one repo
gh repo edit DataKnifeAI/<repo> --enable-squash-merge --delete-branch-on-merge

# Example: disable wiki and enable vulnerability alerts
gh repo edit DataKnifeAI/<repo> --enable-wiki=false
gh api -X PUT "repos/DataKnifeAI/<repo>/vulnerability-alerts" -H "Accept: application/vnd.github+json"
```
