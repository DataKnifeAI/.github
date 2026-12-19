# Project setup — agent skills & workspace

For **new and existing** DataKnifeAI repositories: review these shared
baselines before inventing project-local agent files or Cloud / Coder layouts.

Keep this page short. Skill content lives in the linked repos. Org agent
defaults live in [`AGENTS.md`](../AGENTS.md).

## Review checklist

| Resource | When to review | What you get |
|----------|----------------|--------------|
| Root [`AGENTS.md`](../AGENTS.md) (this org) and a short product `AGENTS.md` | Any product repo an agent will edit | Generic agent entry. Do **not** add vendor-only copies (`CLAUDE.md`, `.cursorrules`, Copilot instructions, Cursor rule forks) unless a tool cannot read `AGENTS.md`. |
| [`DataKnifeAI/agent-skills`](https://github.com/DataKnifeAI/agent-skills) | Adding a reusable skill, or before writing a one-off skill in a product repo | Shared CLI/workflow skills (`gh`, `glab`, `kubectl`, …) |
| [`DataKnifeAI/agent-workspace`](https://github.com/DataKnifeAI/agent-workspace) | Cloud agents (managed or self-hosted) or a Coder multi-repo workspace | Git baseline with `agent-skills` as a submodule, Coder layout |
| [`DataKnifeAI/sunobe`](https://github.com/DataKnifeAI/sunobe) | GitHub Actions / GitLab CI | Shared catalog. `DataKnifeAI/github-workflows` is frozen. |

## Product `AGENTS.md`

One screen: what this repo is, then point at org [`AGENTS.md`](../AGENTS.md)
and at `agent-skills`. Put stack-specific constraints in the product file.
Do not restate org branding. Do not fork a vendor-specific copy of the org
defaults.

## Guidance

1. **Prefer shared skills** — If a skill is useful beyond one repo, add or extend it in `agent-skills` instead of duplicating under a product repo.
2. **Cloud / Coder baseline** — Use `agent-workspace` as the git root when you need org skills + hooks without stuffing them into every application repo. Init submodules after clone.
3. **Product repos stay focused** — Application code stays in its own repo; optional project `AGENTS.md` lines only when they are truly product-specific.
4. **Align with org docs** — [ORG_BRANDING](./ORG_BRANDING.md), [NAMING](./NAMING.md), [REPO_SETTINGS](./REPO_SETTINGS.md), [REPO_PRESENTATION](./REPO_PRESENTATION.md).

## Out of scope here

- Full install commands, skill authoring, or Cloud pool ops — see each repo’s README.
- Bulk-replacing vendor instruction files in every product repo in one pass; adopt `AGENTS.md` when a project is touched.
- New hero graphics — mock locally and wait for approval before committing art.
