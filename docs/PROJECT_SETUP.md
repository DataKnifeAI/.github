# Project setup — agent skills & workspace

For **new and existing** DataKnifeAI repositories: review these shared
baselines before inventing project-local agent files or Cloud / Coder layouts.

Keep this page short. Skill content lives in the linked repos.

Product repos should use a repo-root `AGENTS.md` as the generic entry for coding
agents. Do **not** add vendor-only copies (`CLAUDE.md`, `.cursorrules`, Copilot
instructions, Cursor rule forks) unless a tool cannot read `AGENTS.md`. This
org-meta repo currently keeps the canonical text here until a root `AGENTS.md`
is added.

## Review checklist

| Resource | When to review | What you get |
|----------|----------------|--------------|
| This file + a short product `AGENTS.md` | Any product repo an agent will edit | Generic agent entry and org defaults |
| [`DataKnifeAI/agent-skills`](https://github.com/DataKnifeAI/agent-skills) | Adding a reusable skill, or before writing a one-off skill in a product repo | Shared CLI/workflow skills (`gh`, `glab`, `kubectl`, …) |
| [`DataKnifeAI/agent-workspace`](https://github.com/DataKnifeAI/agent-workspace) | Cloud agents (managed or self-hosted) or a Coder multi-repo workspace | Git baseline with `agent-skills` as a submodule, Coder layout |
| [`DataKnifeAI/sunobe`](https://github.com/DataKnifeAI/sunobe) | GitHub Actions / GitLab CI | Shared catalog. `DataKnifeAI/github-workflows` is frozen. |

## Shared defaults (every product repo)

- Prefer skills from `agent-skills` over one-off project skills when the workflow is reusable.
- Multi-repo Cloud / Coder layout: [agent-workspace](https://github.com/DataKnifeAI/agent-workspace) (`git/<project>/` for siblings).
- Branding and naming: [ORG_BRANDING](./ORG_BRANDING.md), [NAMING](./NAMING.md). Do not redefine org identity in product READMEs.
- Never commit secrets, tokens, or live `secret.yaml`. Use `.env.example` / `*.example`.
- Do not copy a key from another project, checkout, cluster secret, MCP config, or sibling `.env`. If a credentialed action needs a key and none is in this repo, stop and wait.
- Redact tokens in logs, paste, and replies. Do not print keys or fingerprints.
- Conventional commits: `feat`, `fix`, `chore`, `docs`, `refactor`, `test`. Small, focused PRs. Do not push, force-push, or amend published history unless asked.
- GitHub description: role + purpose, ≤ ~160 characters. Topics: capability and stack, not every dependency.
- README leads with what DataKnifeAI owns; integrations are secondary.
- Hero graphic: `docs/assets/<repo>-hero.jpg` (or `.png`) as the first image in the README when the repo has public-facing docs. Visuals still mock first.
- Reusable CI: [DataKnifeAI/sunobe](https://github.com/DataKnifeAI/sunobe) (`uses:` on GitHub; GitLab `include: project: dk-raas/dkai/devops/sunobe`). `DataKnifeAI/github-workflows` is frozen. Do not use Bitnami or other Broadcom locked images.
- GitHub is source of truth. GitLab under `dk-raas/dkai` is Harbor publish and kubectl deploy. Do not invent GitLab CI on gitops repos that only hold deploy state.

## Product `AGENTS.md`

One screen: what this repo is, then point at this file and at `agent-skills`.
Put stack-specific constraints in the product `AGENTS.md`. Do not restate org
branding. Do not fork a vendor-specific copy of these defaults.

## Guidance

1. **Prefer shared skills** — If a skill is useful beyond one repo, add or extend it in `agent-skills` instead of duplicating under a product repo.
2. **Cloud / Coder baseline** — Use `agent-workspace` as the git root when you need org skills + hooks without stuffing them into every application repo. Init submodules after clone.
3. **Product repos stay focused** — Application code stays in its own repo; optional project `AGENTS.md` lines only when they are truly product-specific.
4. **Align with org docs** — [ORG_BRANDING](./ORG_BRANDING.md), [NAMING](./NAMING.md), [REPO_SETTINGS](./REPO_SETTINGS.md), [REPO_PRESENTATION](./REPO_PRESENTATION.md).

## Out of scope here

- Full install commands, skill authoring, or Cloud pool ops — see each repo’s README.
- Bulk-replacing vendor instruction files in every product repo in one pass; adopt `AGENTS.md` when a project is touched.
- New hero graphics — mock locally and wait for approval before committing art.
