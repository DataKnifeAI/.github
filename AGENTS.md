# Agent instructions

DataKnifeAI uses a repo-root `AGENTS.md` as the generic entry for coding agents.
Do not add vendor-only instruction files (`CLAUDE.md`, `.cursorrules`, Copilot
instruction copies, Cursor rule forks) unless a tool cannot read `AGENTS.md`.

Shared skills: [DataKnifeAI/agent-skills](https://github.com/DataKnifeAI/agent-skills).
Branding and naming: [ORG_BRANDING](docs/ORG_BRANDING.md), [NAMING](docs/NAMING.md).
Do not redefine org identity in product READMEs.

## This repository

Organization profile and community files for DataKnifeAI. Product code lives in
sibling repos. Keep this surface small.

## Shared defaults (every product repo)

- Prefer skills from `agent-skills` over one-off project skills when the workflow is reusable.
- Multi-repo Cloud / Coder layout: [agent-workspace](https://github.com/DataKnifeAI/agent-workspace) (`git/<project>/` for siblings).
- Never commit secrets, tokens, or live `secret.yaml`. Use `.env.example` / `*.example`.
- Do not copy a key from another project, checkout, cluster secret, MCP config, or sibling `.env`. If a credentialed action needs a key and none is in this repo, stop and wait.
- Redact tokens in logs, paste, and replies. Do not print keys or fingerprints.
- Conventional commits: `feat`, `fix`, `chore`, `docs`, `refactor`, `test`. Small, focused PRs. Do not push, force-push, or amend published history unless asked.
- GitHub description: role + purpose, ≤ ~160 characters. Topics: capability and stack, not every dependency.
- README leads with what DataKnifeAI owns; integrations are secondary.
- Hero graphic: `docs/assets/<repo>-hero.jpg` (or `.png`) as the first image in the README when the repo has public-facing docs.
- Reusable CI: [DataKnifeAI/sunobe](https://github.com/DataKnifeAI/sunobe) (`uses:` on GitHub; GitLab `include: project: dk-raas/dkai/devops/sunobe`). `DataKnifeAI/github-workflows` is frozen. Do not use Bitnami or other Broadcom locked images.
- GitHub is source of truth. GitLab under `dk-raas/dkai` is Harbor publish and kubectl deploy. Do not invent GitLab CI on gitops repos that only hold deploy state.

## Product `AGENTS.md`

One screen: what this repo is, then point here and at `agent-skills`. Put
project-only constraints in that file. Do not restate org branding.
