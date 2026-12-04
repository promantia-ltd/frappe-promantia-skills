# Frappe Skills

A collection of agent skills for building [Frappe Framework](https://frappeframework.com/) applications, plus general skills for code style, code review, writing, and UI design.

## Skills

| Skill | What it covers |
| ----- | -------------- |
| `frappe-app-dev` | Full-stack Frappe: DocTypes, controllers, APIs, database/ORM, hooks, permissions, jobs, realtime, caching, testing, app setup, frontend (Desk/Vue/portal), and the bench CLI + site management |
| `frappe-code-review` | Review checklist for Frappe applications: correctness, security, performance, concurrency, readability, API design, and testing |
| `promantia-frappe-code-review` | Review Frappe/ERPNext code against the team's Python, JavaScript and customization standards. Loads the three standards skills below, then reports findings by severity |
| `python-frappe-standards` | Python rules for controllers, DocEvent overrides and whitelisted APIs: section order, lifecycle order, helpers, translations, SQL, tabs |
| `javascript-frappe-standards` | JavaScript rules for client scripts: event order, `frm.events` helpers, translations, `set_query` in `setup`, no deprecated APIs |
| `erpnext-customization-guide` | Rules for customizing ERPNext: config-driven overrides, `hooks.py` hygiene, fixtures, no hardcoded client values |
| `code-style` | General code style rules |
| `technical-writing` | Write documentation, READMEs, commits, pull requests, and release notes in Simplified Technical English |
| `ui-design` | General UI/UX design principles |
| `draft-security-advisory` | Write a publication-ready GitHub Security Advisory (GHSA) from a vulnerability report — Impact + Workarounds body, CVSS, CWE, versions, credits. User-invoked only: run `/draft-security-advisory` |
| `deep-app-audit` | Multi-agent audit of a Frappe app for security, correctness, and customization defects. Every candidate is verified, and the result is one report. A script runs the tasks with any agent CLI. User-invoked only: run `/deep-app-audit <app path>` |
| `review-ui-states` | Map every screen and UI state of a web app as state machines, screenshot each state with Playwright, and publish a pan-and-zoom review canvas on claude.ai where people pin comments that the agent reads back and fixes in bulk |
| `guard-review` | Review a change with [Guard](https://github.com/frappe/guard): run `/guard-review`, or the agent runs it before every push. The agent does not push when the review has P0 findings. Needs the Guard MCP server |
| `ship-it` | Take finished work to a merge-ready PR: confirm the intent, review with fresh subagents, test the change live, fix docs and lint, open the PR with evidence, and watch CI and review bots. User-invoked only: run `/ship-it` |
| `promantia-frappe-standards` | Write, review and check Frappe/ERPNext code against the Promantia Frappe / ERPNext Coding Standards v1.2: all rule IDs (PY, JS, CUS, SQL, TX, SEC, LED, P1–P15 and more), the pull request checklist, review comments with rule IDs, and a read-only scanner for the rules a script can detect |
| `frappe-erpnext-audit` | Read-only audit of a live Frappe/ERPNext system: custom code at the deployed commit, live configuration, database-only customisations, business flow, logs, integrations and coding standards. Produces a risk register, reports, security alerts and a client review page |

## Install

Install all skills from the repo:

```bash
npx skills add frappe/skills
```

Install a single skill:

```bash
npx skills add frappe/skills --skill frappe-app-dev
```

Install several at once:

```bash
npx skills add frappe/skills \
  --skill frappe-app-dev --skill code-style --skill ui-design
```

Skills are matched by the `name` field in each `SKILL.md` frontmatter, and live under `skills/<name>/`.

## Usage

Most skills activate automatically when you ask your agent about a matching task. Examples: create a DocType, build a Vue SPA, or run `bench migrate` (`frappe-app-dev`), review a diff (`frappe-code-review`), write a commit message (`technical-writing`), or lay out a page (`ui-design`).

Some skills only run when you call them. Run `/draft-security-advisory`, `/deep-app-audit`, or `/ship-it` to start them. You can also run `/guard-review` to review a change with Guard at any time.
