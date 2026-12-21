# DataKnifeAI `.github`

Organization profile and community files for [DataKnifeAI](https://github.com/DataKnifeAI).

| Path | Purpose |
|------|---------|
| [`profile/README.md`](profile/README.md) | Public org landing page (rendered at https://github.com/DataKnifeAI) |
| [`profile/assets/`](profile/assets/) | Org logo assets (1024 header + 384/512 upload sizes) |
| [`docs/ORG_BRANDING.md`](docs/ORG_BRANDING.md) | Canonical mission, profile copy, and avatar guidance |
| [`docs/NAMING.md`](docs/NAMING.md) | Repository naming for the agent pipeline (descriptive vs evocative; upstream integrations) |
| [`AGENTS.md`](AGENTS.md) | Generic agent instructions (no vendor-only copies) |
| [`.github/workflows/ci.yml`](.github/workflows/ci.yml) | Catalog YAML lint + script unit tests (`yaml / lint`, `python / test`) |
| [`.github/workflows/sayagaki-review.yml`](.github/workflows/sayagaki-review.yml) | Hosted Sayagaki after those checks; squash-merge stamp is dkai-sayagaki |
| [`.github/workflows/sync-open-prs-board.yml`](.github/workflows/sync-open-prs-board.yml) | Hourly GitHub App sync of open org PRs onto the public [Open PRs](https://github.com/orgs/DataKnifeAI/projects/1) board |
| [`scripts/sync_open_prs_board.py`](scripts/sync_open_prs_board.py) | Board sync script (lanes + Family; archives closed PRs) |
| [`docs/PROJECT_SETUP.md`](docs/PROJECT_SETUP.md) | For new/existing projects: short product `AGENTS.md`; skills from [agent-skills](https://github.com/DataKnifeAI/agent-skills); workspace from [agent-workspace](https://github.com/DataKnifeAI/agent-workspace) |
| [`docs/REPO_PRESENTATION.md`](docs/REPO_PRESENTATION.md) | Product-repo checklist: GitHub description, topics, README lead, hero asset |
| [`docs/REPO_SETTINGS.md`](docs/REPO_SETTINGS.md) | Recommended repo settings, contribution lockdown, wiki-off / key-theft baseline, branch protection, and lockdown CI |
| [`docs/GITLAB_MIRROR.md`](docs/GITLAB_MIRROR.md) | GitHub → GitLab group-profile mirror (paths + secrets) |
| [`gitlab-profile/`](gitlab-profile/) | GitLab group README + GitLab-only docs (mirrored to GitLab) |
| [`docs/GITLAB_MIRROR.md`](docs/GITLAB_MIRROR.md) | Mirror workflow, path mapping, and required secrets |

The profile README displays the **1024×1024** logo only. Smaller PNGs are retained for GitHub/GitLab avatar upload—see the branding doc.

## CI and review

[`.github/workflows/ci.yml`](.github/workflows/ci.yml) wraps [sunobe](https://github.com/DataKnifeAI/sunobe) `yaml.yml` and `python.yml` (unittest discover under `scripts/`; no ruff/pytest package). There is no Harbor image, so this repo has no GitLab `publish.yml` / `deploy.yml`. The GitLab **group profile** push stays in [`.github/workflows/mirror-gitlab-profile.yml`](.github/workflows/mirror-gitlab-profile.yml).

[`.github/workflows/sayagaki-review.yml`](.github/workflows/sayagaki-review.yml) waits for `yaml / lint, python / test`, then hosted review on `dkai-nprd`. Merge after **dkai-sayagaki** APPROVE on HEAD.

## Open PRs board

Public org project: [Open PRs](https://github.com/orgs/DataKnifeAI/projects/1). Views split product work from Dependabot/lockfile noise.

[`.github/workflows/sync-open-prs-board.yml`](.github/workflows/sync-open-prs-board.yml) runs hourly (`17 * * * *`) and on **workflow_dispatch**. It mints a [dkai-sayagaki](https://github.com/apps/dkai-sayagaki) installation token (`vars.SAYAGAKI_GH_APP_ID` + `secrets.SAYAGAKI_GH_APP_PRIVATE_KEY`) because `GITHUB_TOKEN` cannot write organization projects.

Enable **Organization permissions → Projects: Read and write** on dkai-sayagaki, then **Accept** the new permission on the org installation. Pull request CI only runs the unit tests (no app token, no writes).

## GitLab group profile mirror

Pushes to `main` (and manual **workflow_dispatch**) sync a **mapped** tree to [`dk-raas/dkai/gitlab-profile`](https://gitlab.com/dk-raas/dkai/gitlab-profile) — the [dk-raas/dkai](https://gitlab.com/groups/dk-raas/dkai) group README project.

Workflow: [`.github/workflows/mirror-gitlab-profile.yml`](.github/workflows/mirror-gitlab-profile.yml)  
Push action: [`push-gitlab-mirror`](https://github.com/DataKnifeAI/github-workflows/tree/main/.github/actions/push-gitlab-mirror) on frozen `DataKnifeAI/github-workflows` (catalog home is [sunobe](https://github.com/DataKnifeAI/sunobe); this profile workflow still uses the frozen action until that family migrates). The workflow remaps paths first.

### Path mapping

GitHub org profile layout ≠ GitLab group README layout, so content is **not** mirrored as-is.

| GitHub (this repo) | GitLab (`gitlab-profile`) |
|--------------------|---------------------------|
| `gitlab-profile/README.md` | `README.md` (group overview) |
| `gitlab-profile/MANUAL_SETUP.md` | `MANUAL_SETUP.md` |
| `docs/*.md` | `docs/*.md` |
| `gitlab-profile/docs/*.md` | `docs/*.md` (overlay; e.g. `PROJECT_SETTINGS.md`) |
| `profile/assets/*` | `assets/*` |

**Not mirrored as the group README:** `profile/README.md` stays GitHub-only (org landing). Root `README.md` here is also GitHub meta and is not pushed to GitLab.

### Required secrets

| Name | Where | Purpose |
|------|--------|---------|
| `GITLAB_TOKEN` | Repo secret on `DataKnifeAI/.github`, **or** an org secret available to this repo | GitLab PAT / project token with `write_repository` (and usually `api`) on `dk-raas/dkai/gitlab-profile` |

Optional input (hardcoded default in the workflow): GitLab base URL `https://gitlab.com` (same as other mirrors; no `GITLAB_HOSTNAME` var required).

Set the secret (do not commit tokens):

```bash
# Reuse the same token used by other DataKnifeAI mirror repos (e.g. rancher-deploy)
gh secret set GITLAB_TOKEN -R DataKnifeAI/.github
# paste token when prompted
```

### GitLab branch protection

The push action **force-pushes** `main` (same as other DataKnifeAI mirrors). On `gitlab-profile`, protect `main` but allow Maintainers to force-push (see sibling projects such as `dk-raas/dkai/devops/rancher-deploy`). Keep required approvals at **0** for solo-dev; human edits should still prefer MRs when not relying on the mirror job.
