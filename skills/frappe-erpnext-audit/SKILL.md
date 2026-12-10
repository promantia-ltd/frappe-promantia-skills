---
name: frappe-erpnext-audit
description: Runs a full read-only audit of a Frappe / ERPNext system for Promantia — custom app code at the deployed commit, live configuration, DB-resident logic (Server Scripts, Workflows, Custom DocPerms), business flow from aggregates, runtime logs, integrations, and compliance with the Promantia coding standards — and delivers a deduplicated risk register, reports, security alerts and a client review page. Use it whenever someone asks to audit, assess, health-check or review an ERPNext/Frappe instance or custom app for a client, wants a "system audit", "code audit", "technical due diligence", "risk register" or "audit report" for an ERPNext site, hands over an audit prompt like erpnext_audit_prompt.md, or asks to re-run or extend an earlier audit (for example adding a standards check or rewriting the review page). Not for reviewing a single pull request (use promantia-frappe-standards for that).
---

# Frappe / ERPNext system audit

This skill runs the audit in `references/audit-spec.md` (the full spec: inputs, guardrails, framework behaviours, phases A–I, evidence rules, IDs, deliverables, final questions). Read the spec once at the start. This file gives the order of work and the practical lessons that make it go smoothly.

The audit is **read-only everywhere**. No source edits, no `bench migrate/build/update`, no document writes. On live sites, use GET only after login. Every Critical and High claim is re-verified by you before it goes into a deliverable.

## 1. Start

The only places you write are the scratchpad and the output folder `<bench>/audit_reports/<Client>_Code_Audit/` (never inside an app). Everything else is read-only.

1. **Check for an earlier audit.** Look in `<bench>/audit_reports/`. If a folder for this client exists, ask whether to re-run, extend (for example add the standards check) or start a new folder. Earlier findings are leads to re-verify, never conclusions.
2. **Find the credentials, by key name only.** Look for a `.env` in the bench root, in `apps/` and in the working folder. Read key names safely with `sed -E 's/=.*/=<redacted>/' <file>`. Key names vary (for example `PROD_URL`, `PROD_USERNAME`, `AUDIT_SITE_PWD`, `TEST_AUDIT_SITE_PWD`), so map them with `scripts/site.py --keys url=…,user=…,pwd=…`. Never print or copy the values.
3. **Log in and read the deployed versions.** Use `scripts/site.py` (it logs in once, sends GET only and refuses non-read methods). On each site, call `frappe.utils.change_log.get_versions` and read `Installed Application` (it may return 403; if so, record it). Neither gives commit hashes, so ask the user for the hosting dashboard's commit list (for example the Frappe Cloud app list, which shows app, branch and commit). A screenshot is fine.
4. **Check the deployed commits locally.** Run `python3 scripts/phase_a.py <bench> --custom <apps> --deployed app=commit,...`. For every app it shows the checked-out commit, whether the clone is shallow, and whether the deployed commit is in local history.
   - **If the commit is present,** read standard code only with `git show <commit>:<path>` or `git grep <pattern> <commit>`, and never check out or fetch.
   - **If a deployed commit is missing** (shallow clones often miss it), ask the user to fetch it. Otherwise rate the code findings for that app Likely, not Confirmed.
   - **If the custom app's checked-out commit is the deployed one,** its code findings count as Confirmed for production.
   - `sites/apps.json` is often stale. Trust git and the live site.
5. **Write the systems table** and the versions table at the top of `<out>/technical_audit_report.md`.
6. **Run Phase A.** The output of `phase_a.py` already gives most of it:
   - LOC, DocTypes (with the settings DocTypes);
   - reports, print formats and fixtures;
   - the hooks summary;
   - whitelisted, guest, commit, `ignore_permissions` and SQL counts;
   - `www/` pages;
   - collisions with every other app at its deployed commit.

   Of the collisions, `override_doctype_class` and `override_whitelisted_methods` replace (the last installed app wins). Dashboards chain, and doc_events run in install order. Then add the live inventory with `site.py`: Server Scripts, Client Scripts, Webhooks, Workflows and Notifications.
   - **Read every guest endpoint and every custom `*_query` search function now.** That is where a Critical is most likely.
   - **If Phase A turns up a Critical, alert now.** Confirm reachability against live roles (without calling the endpoint), write `<out>/security_alerts.md`, and tell the user in chat before going further.
7. **Ask the user everything still open in one message:**
   - the missing Section 0 inputs (deployed commit list, incidents, named integrations, earlier leads, SOW reference);
   - parallelism (recommend 4 reviewers; 5 hit the 5-hour spend limit before);
   - the publishing target: local only, private claude.ai artifact or private GitHub repo. The page lists open vulnerabilities, so never publish it publicly while a Critical is open.

## 2. Reviewers (phases B–I)

Write `COMMON_BRIEF.md` in the scratchpad with every established fact, the guardrails, the site helper usage and the output format. Launch the 4 reviewers in one message, in the background, using the templates in `references/briefs.md`:

| Reviewer | Phases | Prefixes |
|---|---|---|
| 1 Code health and quality | A details, lifecycle maps, F.6, F2 (P1–P15, DRY, standards matrix) | A-, H-, Q- |
| 2 Performance, concurrency, ledger | F.1, F.2, F.3, G | PF-, C-, D- |
| 3 Security, config, DB logic | F.4, C, D | S-, CF-, SA- |
| 4 Flow, logs, integrations | B, E, H, I | BF-, L-, I- |

While they run, do non-overlapping work: read the artifact publishing guide, and prepare the page builder.

## 3. Re-verify, then alert

- **When a reviewer reports a Critical,** check the code and the live reachability yourself at once. Then write `security_alerts.md` in the output folder and tell the user in chat: what it is, where it is, who can reach it, and the containment steps (recommended, not performed). Don't wait for the final report.
- **Re-check every High** with one fresh query or code read, and log it in a re-verification table, which goes into `technical_audit_report.md`. This audit corrected reviewers several times:
  - a permission that looked like misuse was what made the custom checkout code work;
  - a "200 cap" on the Error Log was really a 14-day retention window;
  - a rule-ID clash.
- **When reviewers give different counts,** settle each with one fresh query and use that figure everywhere.

## 4. Register first, then narratives

1. **One register writer** builds `risk_register.csv` (25 columns, written with Python csv) and `dedup_map.md` from the raw files plus your re-verification log. Your decisions override reviewer ratings.
2. **Three narrative writers** produce the reports in parallel from the register: writers A, B and C in `references/briefs.md`. They cite canonical IDs only.
3. **Check:** run `python3 scripts/check_deliverables.py <out-dir> --forbid <local-username>`. It checks:
   - that every deliverable exists;
   - that every cited ID is in the register;
   - that nothing leaks (local paths, e-mails, coordinates, scratch-file names, credentials);
   - that the register's columns and required fields are complete.

## 5. Coding standards check (Promantia v1.3)

If the promantia-frappe-standards skill is installed, add this phase. It turns the F2 matrix into a full rule-by-rule check.
- Run `<standards-skill>/scripts/scan_standards.py apps/<app> --json …` for mechanical candidates.
- Two standards reviewers split the sections (see `references/briefs.md`, section 8). Each gives every rule ID a verdict (Pass / Partial / Fail / N/A) with counts, examples and related findings, and raises new findings (Q-20 onwards) only where breaking a rule has a real effect.
- Add the new rows to the register. Write `standards_compliance.md` and `page_content/standards_map.json` (finding → rules broken). Update the totals in every report.
- Note the Frappe version first. Mark v15-only or v16-only rules N/A where they don't apply, but always check the v17 ⚠ rules (section 20.2), and list the v16 upgrade work from section 20.1.
- The standards' caching and profiling rules PF-01 to PF-08 clash with performance findings of the same name, so say so in both places. Call the five main rules MR-1 to MR-5 and the integration questions IQ-1 to IQ-12. Number integrations INT-n, not I-n.

## 6. Client review page

Build it from data, not by retyping:

```
python3 <skill-dir>/scripts/build_review_page.py --out-dir <out> --client "<Client>" --apps <app1,app2> \
    --commit "commit <sha>" --date "<Month YYYY>"
```

- **Template:** `assets/review_page_template.html`, in the Promantia brand (royal blue #143E9F, orange #F47B2A, Montserrat and Inter). It has 15 tabs, keyboard-operable, with light and dark themes and phone layout. Every finding uses one card shape, and severity and confidence appear as text labels.
- **Inputs it reads:**
  - the register;
  - optional short tab texts in `page_content/<tab>.md`;
  - rewritten card text in `page_content/cards.json`;
  - rule maps in `page_content/standards_map.json`;
  - pinned code excerpts in `page_content/snippet_overrides.json`.
- **Card text:** the register's wording is technical. For client managers, have page writers produce `cards.json` and the short tab texts with short sentences, every figure kept and technical terms explained (`references/briefs.md`, section 9). Never write anything about the writing style itself on the page.
- **Code excerpts** are quoted verbatim from source by file:line and dropped automatically if they contain e-mails, coordinates or secrets. When an excerpt misses the key line (long ranges are cut to 14 lines), pin it in `snippet_overrides.json`.
- **Before publishing:** extract the page script and run `node --check`. Look at the page once in a browser if one is available. `file://` and local servers may be blocked, so say so if you couldn't look.

## 7. Publish

Ask first (spec Section 11).
- **Private claude.ai artifact:** the publish tool can only attach files from folders the session may read. If the output folder is outside them, copy the HTML to the scratchpad and publish that copy.
- **Republishing:** pass the live `base_version`. If the owner has shared the page, also pass `shared_live` with its current read value ("users", "org" or "public"). That only states the existing sharing; it changes nothing.
- **GitHub:** push to a private repo only, and follow the repo's commit conventions.

## 8. Finish

- Delete the cookie jars: `python3 scripts/site.py --cleanup`.
- Report in chat:
  - the output path;
  - counts by severity;
  - the Critical items;
  - what still needs runtime validation or a business answer;
  - the link;
  - anything that went wrong (for example, failed reads that may have added Error Log rows).

## Lessons that save time

- **Frappe v16 API:** aggregate fields need dict syntax: `fields=["status", {"COUNT": "*", "as": "n"}]`. The string `count(name)` is refused with HTTP 417. Use `frappe.client.get_count` with child-table filters (`[["Child DocType","field","is","set"]]`) for counts across child rows.
- **Error Log size:** check `Log Settings` and the oldest row before calling a low count a "cap". Retention is often 14 days.
- **Single DocTypes:** read them with `frappe.client.get_value`. Some (Server Script Settings, RQ Job/Worker) return HTTP 500 or 403. Record "access restricted" and add the item to the data request list.
- **Whitelisted search functions:** the framework cleans `searchfield` only through `search_link` or `@frappe.validate_and_sanitize_search_inputs`. A direct `/api/method/` call to a custom query function skips both. Always read custom `*_query` functions.
- **Permissions in custom flows:** before you recommend removing a broad Custom DocPerm, check whether custom code relies on it. HRMS `create_or_update_attendance`, for example, submits without `ignore_permissions`.
- **Fixtures overwrite live records on every migrate.** Compare the enabled state of Notifications in the fixtures and on live; a difference means the next deploy changes behaviour.
- **Reviewer outputs:** ask for full repo-relative paths. Shorthand prefixes (`AI/…`) must be expanded before anything reaches a deliverable. Raw IDs merged into another finding must be relabelled in later reports.
- **Spend limits:** if agents stop on a spend limit, resume each one with SendMessage after the reset; don't start new ones.
- **Account changes mid-session:** the artifact belongs to whoever is signed in when it is first published. Mention it if the account changed.

## Bundled files

- `references/audit-spec.md`: the full audit spec (Section 0 inputs, guardrails, 20 framework behaviours, phases A–I, evidence rules, ID scheme, deliverables, the 15 final questions, publishing).
- `references/briefs.md`: brief templates for every subagent, from reviewers to page writers, and how to resume an agent after a spend limit.
- `scripts/phase_a.py`: local Phase A inventory, deployed-commit check and override collisions.
- `scripts/site.py`: read-only live-site client (GET only, refuses non-read methods; `count` and `group` helpers; `--cleanup`).
- `scripts/check_deliverables.py`: final checks on deliverables, IDs and leaks before sharing.
- `scripts/build_review_page.py` and `assets/review_page_template.html`: the client review page builder.
- The rule-by-rule standards check uses the **promantia-frappe-standards** skill (its reference text and `scan_standards.py`).
