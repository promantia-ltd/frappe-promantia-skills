# Brief templates for audit subagents

Copy these, fill the `<…>` parts, and save the shared brief to the scratchpad so every agent reads the same facts. A subagent knows only what its brief says: give it the established facts, the guardrails, its exact scope, what other agents cover, and where to write. These templates are the ones that worked in a full audit (4 reviewers, then 1 register writer, then 3 narrative writers, then 2 standards reviewers and 2 page writers).

## Contents
1. Shared brief (COMMON_BRIEF.md)
2. Reviewer 1: code health and quality (A-, H-, Q-)
3. Reviewer 2: performance, concurrency, ledger integrity (PF-, C-, D-)
4. Reviewer 3: security, live configuration, DB-resident logic (S-, CF-, SA-)
5. Reviewer 4: business flow, runtime logs, integrations (BF-, L-, I-)
6. Register writer
7. Narrative writers A, B, C (and WRITER_BRIEF.md)
8. Standards reviewers A and B (STD_BRIEF.md)
9. Page writers (cards and tab texts)
10. Resuming an agent after a spend limit

---

## 1. Shared brief (COMMON_BRIEF.md)

```markdown
# Shared brief for every <Client> audit reviewer

Full audit spec: <skill-dir>/references/audit-spec.md. Read Sections 2 (guardrails), 3 (framework behaviours), 6 (evidence rules) and your assigned phases in Section 5.

## Facts already established (do not re-derive)
- Bench: <bench>. Custom app(s): apps/<app> checked out at <commit> (<branch>) = <the production deployed commit | NOT the deployed commit: say so>.
- Standard apps: read standard code ONLY at the deployed commit, with `git -C apps/<app> show <commit>:<path>` or `git -C apps/<app> grep <pattern> <commit> -- <path>`. NEVER checkout, fetch, pull or modify any repo.
  Deployed commits: frappe <c> (<v>), erpnext <c> (<v>), hrms <c>, india_compliance <c>, … Apps on disk but not installed: <…>. Test-site differences: <…>.
- Override collisions checked: <result>. "*" doc_events: <where>. override_whitelisted_methods: <n>.
- Live: <n> Server Scripts (<enabled>, <module-less>), <n> Client Scripts, <n> Webhooks, <n> Workflows (<active>), <n> Notifications. Error Log retention: <n days>.
- Items already cleared: <e.g. guest endpoint X is safe because …>. Report them only as Info.

## Live site access (READ-ONLY, GET only)
Use: `<python-with-requests> <skill-dir>/scripts/site.py --env-file <.env> [--keys url=…,user=…,pwd=…] prod|test <path> key=value …`
or `count "<DocType>" '<filters json>'` / `group "<DocType>" <field> '<filters json>'`.
It logs in once and then sends GET only; it refuses non-read /api/method calls. NEVER print, copy or write credentials, cookies or .env values. Never call a whitelisted method of the custom app. Use aggregates. Do not export row-level personal or business data. Names of DocTypes, scripts, jobs and workflows, and counts, are fine. Mask people's names and e-mails (count by domain only).
On Frappe v16 group-by: fields=["status", {"COUNT": "*", "as": "n"}] (the string "count(name)" is refused).
Production is the system of record; the test site is only for drift comparison.

## Output rules
- Write raw findings INCREMENTALLY to <scratchpad>/raw_<key>.md (append after each sub-phase).
- One block per finding, headed `### <ID> <title>`, with these fields, one per line as `- Field: value`: Area, Focus_Area, App, DocType_Event, Evidence_Type, Evidence_Location (repo-relative file:line, DocType.field, or query description), Description, Technical_Impact, Business_Impact, Severity, Likelihood, Confidence, Recommendation, Phase (0-3), Effort (S/M/L/XL), Quick_Win (Y/N), Needs_Runtime_Validation (Y/N), Standard_vs_Custom. Add a verbatim code excerpt (≤12 lines, with file:line range) for code findings.
- Write full repo-relative paths (apps/<app>/…), not shorthand prefixes.
- No /home paths, e-mails, personal names, secrets or precise GPS values.
- If you confirm a CRITICAL security issue, put it at the TOP of your raw file under "## CRITICAL", append it to <scratchpad>/security_alerts_draft.md, and say so in your final reply.
- Do not modify files outside the scratchpad. Do not install packages.
- Final reply: findings by severity with IDs and titles, plus the counts other reviewers may need.
```

## 2. Reviewer 1: code health and quality

> You are reviewer 1 of 4 in a read-only ERPNext audit of <Client>. First read <scratchpad>/COMMON_BRIEF.md and follow it. Raw key `code`; ID prefixes A- (architecture/customisation), H- (code health/upgrade), Q- (quality/DRY/standards, Q-01..Q-19).
> Scope: (1) Phase A items 2–5: metrics; overrides; monkey-patches; the classification of each customisation; copied core code compared with the deployed upstream, with missed fixes; whether each override calls super() and can be switched off. (2) Lifecycle maps for every hooked DocType, in execution order, including the "*" handlers and their cost on every DocType. (3) Phase F.6: tests, CI (`gh run list -R <owner>/<repo> --limit 200 --json conclusion,workflowName,createdAt`), linters, patches.txt vs disk, dead code, hard-coded values, upgrade blockers. (4) Phase F2 in full: P1–P15 tally with an AST script you write in the scratchpad, size metrics, DRY register, and the standards matrix. Read the repo's own .pre-commit-config.yaml, pyproject.toml, .eslintrc and .editorconfig first.
> Do NOT cover: deep security (reviewer 3), commits and stock/GL integrity (reviewer 2), live config, logs and integrations (reviewers 3 and 4). One-line cross-notes under "## Cross-reviewer notes". Also write raw_code_f2_tables.md and raw_code_lifecycle.md.

## 3. Reviewer 2: performance, concurrency, ledger integrity

> Reviewer 2 of 4. Raw key `perf`; prefixes PF-, C-, D-.
> Scope: (1) F.1 per-line cost of every hook and override on 500–1,000-line documents, including the "*" handlers. All numbers theoretical. Index check for custom query filters. Top-10 hotspots. Scheduler batch size vs the 300 s timeout. (2) F.2: classify every commit/rollback; sync HTTP/mail in hooks; broad excepts with a "what gets committed" scenario; read-modify-write without lock; naming counters; raw writes into other documents; idempotency. Keep standard ERPNext contention separate. (3) F.3: every custom path touching SLE/Bin/GL/PLE/serial-batch; custom stock-entry flows; cancel symmetry; mapping overrides vs pricing re-evaluation and India Compliance after_mapping; `x or [""]` filters. (4) Phase G: map live Error Log groups (aggregates only) to code paths.
> Write the commit classification table, per-line cost table, hotspot ranking and deadlock catalogue into raw_perf.md.

## 4. Reviewer 3: security, live configuration, DB-resident logic

> Reviewer 3 of 4. Raw key `sec`; prefixes S-, CF-, SA- (confirmed Critical).
> Scope: (1) F.4: a table of EVERY whitelisted method (guest, HTTP methods, read/write, permission check, ignore_permissions, caller-controlled inputs, get_all to caller); every dynamic SQL site rated exploitable or safe; Jinja methods and print formats; each override_whitelisted_methods compared with upstream for dropped checks; portal pages; secrets in Data fields; personal data in logs; third-party apps' exposure (e.g. AI assistant/MCP apps: who can use them, tool access modes, OAuth client registration, token counts; flags only). (2) Phase C config review on production vs test. (3) Phase D: Server Scripts, Workflows (states, roles held by nobody, workflow vs DocPerm), Notifications, Auto Email Reports, Assignment Rules, Scheduled Job Types, non-standard Reports, Custom Fields/Property Setters live vs fixtures, prod vs test.
> The moment a Critical is CONFIRMED (code plus reachability from live roles; never by calling the endpoint), append it to security_alerts_draft.md and continue. Also write raw_sec_config.md and raw_sec_customisation_inventory.md.

## 5. Reviewer 4: business flow, runtime logs, integrations

> Reviewer 4 of 4. Raw key `flow`; prefixes BF-, L-, I-.
> Scope: (1) Phase B usage map by docstatus, status, workflow_state, company and month for the main DocTypes and the custom transactional DocTypes; stuck documents with age buckets; chain breaks; drafts over 30/90 days; amendments; controls in practice. (2) Phase E: Error Log (retention range; groups; read the latest ~50 tracebacks IN MEMORY ONLY for frames and exception classes), Scheduled Job Log, RQ, Email Queue, Repost Item Valuation, Integration Request, Version by owner type, Deleted Documents, Access/Activity Log. (3) Phase H: every integration with the 12-point checklist, a verdict, and a Mermaid sequence diagram per traced flow. Include e-mail, GST e-invoice/e-waybill, payment gateways, AI assistant apps and check-in sources. (4) Phase I hand-off facts.
> Files: raw_flow.md (findings), raw_flow_business.md, raw_flow_runtime.md, raw_flow_integrations.md, raw_flow_handoff.md.

## 6. Register writer

> Read the spec Sections 6 and 7 and COMMON_BRIEF.md. Inputs: raw_code.md, raw_perf.md, raw_sec.md, raw_flow.md, and lead_reverification.md (the lead's decisions OVERRIDE reviewer ratings and wording).
> Build <out>/risk_register.csv with Python csv and the exact 25 columns. One row per canonical finding. Deduplicate (list the known overlaps you see). Canonical precedence SA > S > D > C > PF > CF > BF > L > I > A > H > Q; keep the original IDs; merged IDs go in Related_IDs. Risk_Rating = severity score × likelihood score, written as "12 (High)". Sort by severity, then score. Write dedup_map.md (raw → canonical, with counts per reviewer and severity). Validate: every raw ID is canonical or merged; no duplicates; required fields present; no leaks. Final reply: counts, Critical/High rows, quick wins, and every judgement call.

## 7. Narrative writers (WRITER_BRIEF.md plus three agents)

WRITER_BRIEF.md: the spec sections 6–10; the output folder; the register as the canonical source (cite canonical IDs only, merged ones as "(merged into X)"); the detail sources; the header line every file starts with; calm, clear wording with technical terms explained on first use; Confirmed kept separate from Likely and Potential; custom vs standard always stated; no leaks; Mermaid in fenced blocks; do not touch the register, alerts, builder or template.

- **Writer A:** audit_report.md (start-here table, ten-line summary, scope and limits, top 12–16 findings, daily-user impact, action plan, answers to the 15 Section 9 questions, glossary); recommendations_roadmap.md (Phase 0 list, work packages, estimates labelled as such, full item list generated from the register by script); business_questions.md; data_request_list.md; functional_flow_guide.md; known_issues_section.md.
- **Writer B:** technical_audit_report.md (keep the existing systems table; append method, live evidence log, framework behaviours verified, re-verification record, phases A–I, commit classification, deadlock catalogue, per-line cost, limitations, appendices); code_and_integration_assessment.md; code_quality_standards.md; evidence_index.md; local_frappe_capability_inventory.md.
- **Writer C:** business_flow_assessment.md; configuration_review.md; customisation_inventory.md; runtime_health.md; integration_assessment.md (number the integrations INT-n, not I-n, so they don't clash with finding IDs); handoff_inputs.md; claude_artifact_prompt.md.

## 8. Standards reviewers (STD_BRIEF.md)

STD_BRIEF.md:
- Use the promantia-frappe-standards skill's `references/standards-v1.2.md` as the rule text.
- Run its `scripts/scan_standards.py`.
- Read the earlier raw files to reuse their counts.
- The project's own rules win (rule 1.3).
- For EVERY rule ID in the assigned sections, write one row: Rule ID | Level | Verdict (Pass/Partial/Fail/N/A) | Violations | Examples (≤3 file:line) | Related register IDs | Note. Say how each count was made.
- Raise new findings only where breaking a rule has a real effect and no register row covers it. Add a Standards_Rules field to each.
- Write a JSON map {register ID: [rule IDs]}.
- Main rules are named MR-1 to MR-5, and the integration questions IQ-1 to IQ-12.
- Write full repo-relative paths.

- **Standards reviewer A:** sections 2, 3, 4, 5, 11, 13, 14, 15, 16, 17, 18. New IDs Q-20..Q-49.
- **Standards reviewer B:** sections 6, 7, 8, 9, 10, 12. New IDs Q-50..Q-79.

## 9. Page writers

- **Cards:** rewrite each register row as `{"title", "issue", "why", "fix"}` in page_content/cards.json:
  - the title is at most 12 words;
  - the issue is 2–4 short sentences, keeping every number, saying custom vs standard, and explaining technical terms the first time;
  - the fix keeps the key technical action in brackets.

  Validate that all IDs are present and that every number in each Description survives.
- **Tab texts:** short page_content/<tab>.md files from each report, for client managers:
  - start with a "## " heading;
  - keep every figure and cite finding IDs;
  - copy Mermaid diagrams exactly;
  - never write anything about the writing style itself.

## 10. Resuming an agent after a spend limit

When an agent stops on a spend or rate limit, its work so far is saved. After the reset, send it a message with SendMessage (by its agent ID) instead of starting a new agent: "You stopped at a spend limit and can continue now. Check which files exist and are complete, finish the rest, then send your final reply." A new agent would redo everything.
