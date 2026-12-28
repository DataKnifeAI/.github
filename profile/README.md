<p align="center">
  <img src="https://raw.githubusercontent.com/DataKnifeAI/.github/main/profile/assets/dataknifeai-org-logo.png" alt="DataKnifeAI" width="240" height="240" />
</p>

# DataKnifeAI

**Learn and solve problems with AI tools—built to stay maintainable through automation, and aligned with software freedom.**

DataKnifeAI is an organization for learning and solving problems with AI tooling. We put AI to work in ways people can operate and evolve over time: automation carries the repeatable pieces, and we favor boring reliability over fragile cleverness. When it fits, we prefer open software that preserves user agency.

> **North star:** a fully autonomous agent pipeline that can hand off work to run in the background—leveraging API LLMs and local LLMs—so people set direction while agents execute, monitor, and iterate without constant babysitting.

The name nods lightly to a tool for getting into systems—applied here to AI development, not game fiction.

## What we're building toward

| Layer | Intent |
|-------|--------|
| **Agent control plane** | Fleet orchestration, sandboxes, and on-demand workers on Kubernetes |
| **Tooling surface** | MCP servers and skills so agents can act on real infrastructure and APIs |
| **GitOps + infra** | Repeatable cluster and platform delivery that agents (and humans) can trust |
| **Local + API models** | Run where it fits—self-hosted inference when you want agency, cloud APIs when you want reach |

## For new and existing projects

Before inventing project-local agent files or Cloud / Coder layouts, review the shared baselines:

- **[AGENTS.md](https://github.com/DataKnifeAI/.github/blob/main/AGENTS.md)** — generic agent instructions (no vendor-only copies)
- **[agent-skills](https://github.com/DataKnifeAI/agent-skills)** — shared skills for the org
- **[agent-workspace](https://github.com/DataKnifeAI/agent-workspace)** — Cloud / Coder workspace baseline (vendors `agent-skills`)

Short checklist: [PROJECT_SETUP.md](https://github.com/DataKnifeAI/.github/blob/main/docs/PROJECT_SETUP.md).

## Featured projects

Public site: **[dataknife.ai](https://dataknife.ai)**. Homelab hosts (`*.dataknife.net`) stay off this list.

### Agent pipeline & control plane

- **[bolster](https://github.com/DataKnifeAI/bolster)** — Kubernetes control plane for agent spaces (classes, sandboxes, on-demand workers)
- **[inferge](https://github.com/DataKnifeAI/inferge)** — RSI plane: work board, triage, warm workers
- **[hamon](https://github.com/DataKnifeAI/hamon)** — Agent fleet status board (k8s · issue backlog)
- **[billet](https://github.com/DataKnifeAI/billet)** — Local inference stock: Hermes Agent + vLLM on a GPU you own
- **[sayagaki](https://github.com/DataKnifeAI/sayagaki)** — Written appraisal of diffs and GitHub pull requests
- **[hadori](https://github.com/DataKnifeAI/hadori)** — Live UI/CLI sweep (daily user-side QA; not the review loop)
- **[tang](https://github.com/DataKnifeAI/tang)** — Verify spine for the fleet
- **[agent-workspace](https://github.com/DataKnifeAI/agent-workspace)** — Starting workspace for Cloud agents and Coder
- **[agent-skills](https://github.com/DataKnifeAI/agent-skills)** — Shared agent skills across DataKnifeAI projects

### MCP tools (agents ↔ infrastructure)

- **[rancher-manager-mcp](https://github.com/DataKnifeAI/rancher-manager-mcp)** — Rancher Manager API
- **[proxmox-ve-mcp](https://github.com/DataKnifeAI/proxmox-ve-mcp)** — Proxmox VE infrastructure
- **[unifi-network-mcp](https://github.com/DataKnifeAI/unifi-network-mcp)** / **[unifi-protect-mcp](https://github.com/DataKnifeAI/unifi-protect-mcp)** / **[unifi-manager-mcp](https://github.com/DataKnifeAI/unifi-manager-mcp)** — UniFi network, Protect, and site management
- **[gitops-mcp](https://github.com/DataKnifeAI/gitops-mcp)** — GitOps workflows via MCP
- **[high-command-mcp](https://github.com/DataKnifeAI/high-command-mcp)** / **[nojutsu-mcp](https://github.com/DataKnifeAI/nojutsu-mcp)** / **[deckprism](https://github.com/DataKnifeAI/deckprism)** — Game data, household board, read-only bank window

### GitOps & platform infra

- **[rancher-deploy](https://github.com/DataKnifeAI/rancher-deploy)** — IaC for Rancher Kubernetes on Proxmox
- **[gitops-core](https://github.com/DataKnifeAI/gitops-core)** / **[gitops-fleet](https://github.com/DataKnifeAI/gitops-fleet)** / **[gitops-tools](https://github.com/DataKnifeAI/gitops-tools)** / **[gitops-dev](https://github.com/DataKnifeAI/gitops-dev)** — Certificate, fleet, tools, and app GitOps
- **[coder-templates](https://github.com/DataKnifeAI/coder-templates)** — Custom Coder workspace templates
- **[sunobe](https://github.com/DataKnifeAI/sunobe)** — Reusable GitHub Actions and GitLab CI catalog
- **[pulseblade](https://github.com/DataKnifeAI/pulseblade)** — Agent-first infrastructure monitor (dashboard, API, MCP)
- **[github-workflows](https://github.com/DataKnifeAI/github-workflows)** — Frozen predecessor of sunobe (existing `uses:` stay until that family migrates)

### Operators, studio, household, apps

- **[freya-web](https://github.com/DataKnifeAI/freya-web)** — Freya Studio UI (featured home; `DataKnifeAI/freya` is archived) · [api](https://github.com/DataKnifeAI/freya-api) · [worker](https://github.com/DataKnifeAI/freya-worker) · [operator](https://github.com/DataKnifeAI/freya-operator) · [mcp](https://github.com/DataKnifeAI/freya-mcp)
- **[nojutsu](https://github.com/DataKnifeAI/nojutsu)** / **[dockfire](https://github.com/DataKnifeAI/dockfire)** / **[harlond](https://github.com/DataKnifeAI/harlond)** / **[fumibashi](https://github.com/DataKnifeAI/fumibashi)** — Household board, homelab health, room I/O, Proton mail bridge
- **[palworld-operator](https://github.com/DataKnifeAI/palworld-operator)** / **[windrose-operator](https://github.com/DataKnifeAI/windrose-operator)** / **[bedrock-operator](https://github.com/DataKnifeAI/bedrock-operator)** / **[stoat-operator](https://github.com/DataKnifeAI/stoat-operator)** — Game and chat operators on Kubernetes
- **[high-command-api](https://github.com/DataKnifeAI/high-command-api)** / **[high-command-ui](https://github.com/DataKnifeAI/high-command-ui)** — Helldivers 2 war data ([hc.dataknife.ai](https://hc.dataknife.ai/))
- **[dont-ship](https://github.com/DataKnifeAI/dont-ship)** — Browser game ([ds.dataknife.ai](https://ds.dataknife.ai/))

## Principles

- **Maintainable** — clear structure people can operate and evolve over time
- **Automated** — repeatable workflows over one-off heroics
- **Stable** — boring reliability over fragile cleverness
- **Freedom-respecting** — prefer open and free (as in freedom) software that preserves user agency when it fits

## Explore

Browse all repositories: **[github.com/DataKnifeAI](https://github.com/DataKnifeAI)**

Contributions and experiments welcome where they advance maintainable, automatable AI systems—especially pieces of the agent handoff pipeline.
