# ATTRIBUTION / NOTICE

This skill (`browsing`) ships project-original content and one vendored upstream
engine, and it references one external project without including any of it.

---

## 1. insane-search engine (vendored upstream, modified)

`engine/**` originates from the **insane-search** project:
https://github.com/fivetaku/insane-search. `references/insane-search/**` documents
that engine.

The engine was synced to upstream v0.9.1 by commit `3399515`. Local modifications
include the `bias_check.py` path-tail exemption so the no-site-name gate works when
the skill lives under a different directory name.

---

## 2. Agent-Reach (external project, referenced only)

Tier 1.5 points to the external **Agent-Reach** project:
https://github.com/Panniantong/Agent-Reach

No local copy of Agent-Reach is included in this skill: no code, no documentation,
and no per-platform command reference. `SKILL.md` only tells the agent to read and
follow the upstream README and docs at that URL when a task needs Tier 1.5.
Agent-Reach is licensed and maintained by its upstream authors; see the upstream
repository for its license and notices.

---

## 3. Project-original content

`SKILL.md`, `references/agent-browser-setup.md`, `references/cloakbrowser-setup.md`,
`references/cookie-extraction.md`, `scripts/` and `tests/` are authored by this
project. They name external tools (yt-dlp, CloakBrowser, agent-browser, Jina Reader,
public platform APIs) that the user installs separately; this skill includes none of
their source.
