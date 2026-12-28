<p align="center">
  <img src="https://gitlab.com/dk-raas/dkai/gitlab-profile/-/raw/main/assets/dataknifeai-org-logo.png" alt="DataKnifeAI" width="320" height="320" />
</p>

# DataKnifeAI

**Learn and solve problems with AI tools—built to stay maintainable through automation, and aligned with software freedom.**

DataKnifeAI is an organization for learning and solving problems with AI tooling. We put AI to work in ways people can operate and evolve over time: automation carries the repeatable pieces, and we favor boring reliability over fragile cleverness. When it fits, we prefer open software that preserves user agency.

> **North star:** a fully autonomous agent pipeline that can hand off work to run in the background—leveraging API LLMs and local LLMs—so people set direction while agents execute, monitor, and iterate without constant babysitting.

This GitLab group (`dk-raas/dkai`) is the **mirror / secondary** home for DataKnifeAI projects. Canonical development and org profile live on GitHub: **[github.com/DataKnifeAI](https://github.com/DataKnifeAI)**.

## Group layout

| Subgroup | Purpose |
|----------|---------|
| [`mcp-servers`](https://gitlab.com/dk-raas/dkai/mcp-servers) | MCP servers (agents ↔ infrastructure) |
| [`devops`](https://gitlab.com/dk-raas/dkai/devops) | GitOps, Rancher deploy, infra |
| [`high-command`](https://gitlab.com/dk-raas/dkai/high-command) | High Command API / UI |
| [`tools`](https://gitlab.com/dk-raas/dkai/tools) | Shared tools (Pulseblade, Nojutsu, DockFire, Fumibashi, Deckprism) |
| [`freya`](https://gitlab.com/dk-raas/dkai/freya) | Freya Studio (web, api, worker, operator, mcp) |
| [`game-servers`](https://gitlab.com/dk-raas/dkai/game-servers) | Game dedicated-server operators (GitHub-canonical until mirrored) |
| [`agents`](https://gitlab.com/dk-raas/dkai/agents) | Agent control plane (Bolster, Sayagaki; Inferge/Hamon/Billet still GitHub-first) |

## Org docs (this project)

| Doc | Purpose |
|-----|---------|
| [`docs/ORG_BRANDING.md`](docs/ORG_BRANDING.md) | Mission, profile copy, avatar guidance |
| [`docs/NAMING.md`](docs/NAMING.md) | Project naming (same policy as GitHub) |
| [`docs/PROJECT_SETTINGS.md`](docs/PROJECT_SETTINGS.md) | GitLab solo-dev settings + GitHub→GitLab CI/mirror push exception |
| [`docs/PROJECT_SETUP.md`](docs/PROJECT_SETUP.md) | Pointers to shared agent baselines (GitHub-canonical) |

## Featured projects (live GitLab mirrors)

Only paths that exist as public projects. Prefer GitHub for source of truth. Catalog: **[dataknife.ai/projects](https://dataknife.ai/projects.html)**.

### Agents

- [bolster](https://gitlab.com/dk-raas/dkai/agents/bolster)
- [sayagaki](https://gitlab.com/dk-raas/dkai/agents/sayagaki)

### GitOps & platform

- [rancher-deploy](https://gitlab.com/dk-raas/dkai/devops/rancher-deploy)
- [gitops-tools](https://gitlab.com/dk-raas/dkai/devops/gitops-tools) / [gitops-mcp](https://gitlab.com/dk-raas/dkai/devops/gitops-mcp)
- [sunobe](https://gitlab.com/dk-raas/dkai/devops/sunobe) / [coder-templates](https://gitlab.com/dk-raas/dkai/devops/coder-templates)

### MCP tools

- [rancher-manager-mcp](https://gitlab.com/dk-raas/dkai/mcp-servers/rancher-manager-mcp)
- [proxmox-ve-mcp](https://gitlab.com/dk-raas/dkai/mcp-servers/proxmox-ve-mcp)
- [unifi-network-mcp](https://gitlab.com/dk-raas/dkai/mcp-servers/unifi-network-mcp) / [unifi-protect-mcp](https://gitlab.com/dk-raas/dkai/mcp-servers/unifi-protect-mcp) / [unifi-manager-mcp](https://gitlab.com/dk-raas/dkai/mcp-servers/unifi-manager-mcp)
- [high-command-mcp](https://gitlab.com/dk-raas/dkai/mcp-servers/high-command-mcp)

### Tools & apps

- [pulseblade](https://gitlab.com/dk-raas/dkai/tools/pulseblade) / [nojutsu](https://gitlab.com/dk-raas/dkai/tools/nojutsu) / [nojutsu-mcp](https://gitlab.com/dk-raas/dkai/tools/nojutsu-mcp)
- [dockfire](https://gitlab.com/dk-raas/dkai/tools/dockfire) / [fumibashi](https://gitlab.com/dk-raas/dkai/tools/fumibashi) / [deckprism](https://gitlab.com/dk-raas/dkai/tools/deckprism)
- [high-command-api](https://gitlab.com/dk-raas/dkai/high-command/high-command-api) / [high-command-ui](https://gitlab.com/dk-raas/dkai/high-command/high-command-ui)
- [freya-web](https://gitlab.com/dk-raas/dkai/freya/freya-web) / [freya-api](https://gitlab.com/dk-raas/dkai/freya/freya-api) / [freya-worker](https://gitlab.com/dk-raas/dkai/freya/freya-worker) / [freya-operator](https://gitlab.com/dk-raas/dkai/freya/freya-operator) / [freya-mcp](https://gitlab.com/dk-raas/dkai/freya/freya-mcp)

GitHub-only until mirrored: inferge, hamon, billet, hadori, tang, agent-skills, gitops-core/fleet/dev, game-server operators.

## Principles

- **Maintainable** — clear structure people can operate and evolve over time
- **Automated** — repeatable workflows over one-off heroics
- **Stable** — boring reliability over fragile cleverness
- **Freedom-respecting** — prefer open and free (as in freedom) software that preserves user agency when it fits

## Explore

- GitLab group: **[gitlab.com/dk-raas/dkai](https://gitlab.com/dk-raas/dkai)**
- GitHub org: **[github.com/DataKnifeAI](https://github.com/DataKnifeAI)**
