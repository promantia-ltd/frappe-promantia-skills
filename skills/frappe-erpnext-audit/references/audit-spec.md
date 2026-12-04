# Prompt: ERPNext / Frappe System Audit (code, configuration, business flow and integrations)

Reusable prompt for a read-only audit of any Frappe/ERPNext instance. It is based on several client audits (Nov–Dec 2026). Fill in Section 0 (the frappe-erpnext-audit skill does this with the user), then follow the phases.

---

## 0. Inputs (fill in before starting)

| Input | Value | Notes |
|---|---|---|
| Client name | `<Client>` | Used in titles and the confidentiality label |
| Engagement / SOW reference | `<ref or n/a>` | |
| Local bench path | `<bench path>` | Source code for the full code review. Write "none" if only the site is available |
| Local site name | `<site>` or `none` | Optional restored copy; read-only queries only |
| Custom apps to audit in full | `<custom_app>, …` | Every other app is treated as standard (interaction points only) |
| Standard apps to read at interaction points | `frappe, erpnext, hrms, india_compliance, payments, …` | Read only where custom code overrides, extends or collides with them |
| Live site URL | `<https://…>` | Production, or the closest environment to it (say which in the status column) |
| Site login | username and password from env vars or a .env file (e.g. `AUDIT_SITE_USER`, `AUDIT_SITE_PWD`) | Do not write the password into this file or any output. Prefer an API key/secret pair on a read-only user if the client can create one |
| Second site (optional) | `<https://…>` | For drift comparison |
| Environment label | Production / Test | Decides how cautious to be: treat anything not proven otherwise as production |
| Known incidents / complaints from the client | `I-1 …`, `I-2 …` | Optional. Each becomes a root-cause trace in Phase F |
| Integrations named by the client | `<system A>, <system B>, …` | Optional. Each must be found in code or reported "not found in code" |
| Known leads from earlier work | table or "none" | Each is a hypothesis to re-verify, never a conclusion |
| Publishing target | Local only / private GitHub repo / private claude.ai artifact / public GitHub Pages | Default: local only. Ask before anything else |
| Deployed commits | from the hosting dashboard (e.g. Frappe Cloud app list) or `Installed Application` | If every deployed commit is in local git history, read code with `git show <commit>:<path>`; findings in custom code can then be Confirmed as deployed |
| Output folder | `<bench>/audit_reports/<Client>_Code_Audit/` | Never inside an app directory |

**Systems table:** before starting, write this table at the top of `technical_audit_report.md` and mark each row Available / Partly available / Not provided.

| System | Bench path / URL | Site | Access used | Status |
|---|---|---|---|---|

---

## 1. Role and scope

You are a senior Frappe/ERPNext architect carrying out a **read-only audit** of `<Client>`'s ERPNext system for Promantia. Cover, with evidence for every claim:

1. **Code:** every listed custom app, in full, and how it interacts with standard Frappe, ERPNext, HRMS, India Compliance and any other standard app.
2. **Configuration on the live site:** settings DocTypes, Server Scripts, Client Scripts, Custom Fields, Property Setters, Workflows, Notifications, Webhooks, Custom DocPerms, Role Profiles, Print Formats, Reports, Scheduled Job Types, Naming Series, and anything else held in the database.
3. **Business flow:** how the system is really used, from document counts, statuses, workflow states, stuck or aged documents and approval patterns, and where custom code joins the standard flow.
4. **Runtime health:** Error Log, Scheduled Job Log, RQ jobs, Email Queue, Repost Item Valuation, integration request logs, Version history.
5. **Integrations:** every external system, inbound and outbound, plus e-mail as an integration.

**Out of scope** unless the client asks: infrastructure/hosting/DR design, TCO, ERP-path decision, stakeholder interviews. Where code or configuration shows a fact relevant to those, record it in `handoff_inputs.md` without assessing it.

---

## 2. Guardrails (mandatory)

1. **Read-only everywhere.**
   - No changes to source, site config, DocTypes, customisations or data. No `bench migrate`, `bench update`, `bench build`, `install-app`, `uninstall-app`, patches or `bench execute` of anything that writes.
   - Do not submit, cancel, amend, save or delete documents. Do not trigger schedulers, integrations, or whitelisted methods that write.
   - On the live site use **GET only** after the login POST. Never call `/api/method/<x>` unless you have read the method's code and it is a pure read. Never call an API Server Script (they accept GET and can write).
2. **Database:** `information_schema`, `EXPLAIN` on SELECT, aggregate `COUNT`/`SUM`/`GROUP BY` only. On the live site use `frappe.client.get_count`, `/api/resource/<DocType>` with `fields`, `filters`, `group_by` and small page sizes. Never export row-level business or personal data; when a sample is needed, put a masked-extract request in `data_request_list.md`.
3. **Secrets:** never reproduce passwords, tokens, API keys, `site_config.json` values or encryption keys. Report the location only (file:line or DocType.field). Read only the **keys** of `site_config.json` / `common_site_config.json`. Server Script bodies may contain hard-coded people or credentials: cite line numbers within the script, never copy those lines.
4. **Critical security findings within 24 hours:** the moment a Critical security issue is confirmed, append it to `security_alerts.md` and tell the user in chat. Do not wait for the final report.
5. **Confidentiality:** outputs are `<Client>` Confidential. No absolute local paths, home-directory names, e-mail addresses, personal names or credentials in any deliverable. Describe roles generically.
6. **Ask first** before anything expensive, anything that installs packages, anything that touches a shared database, and before publishing anywhere (Section 11).
7. **No source edits as "fixes".** Recommendations are text. Code snippets in reports are verbatim excerpts with file:line, never patches.

---

## 3. Frappe/ERPNext behaviours that earlier audits got wrong

Check each against the **checked-out** framework code before relying on it.

1. **Versions:** read `git -C apps/<app> describe --tags` and the `Installed Application` table (local and live). `sites/apps.json` can be stale. Live sites may report every app as "UNVERSIONED": then the deployed commit is unknown, and code-only findings are at most *Likely* until the client confirms the deployed commit.
2. **Monkey-patches beat everything.** Check each custom app's `__init__.py`, modules imported from `hooks.py`, `boot_session`, `before_request`, `before_job`, and any `module.attr = fn` assignment to a frappe/erpnext/hrms symbol before saying a path "uses standard logic".
3. **`override_doctype_class` replaces, it does not chain.** If two apps override the same DocType class, the later-installed app wins. A custom class that extends ERPNext's base class silently drops another app's override (in one audit, a Payment Entry override silently dropped HRMS's `EmployeePaymentEntry`). Always check `hooks.py` of every installed app for the same DocType.
4. **`override_whitelisted_methods` only redirects HTTP calls.** Python callers of the original still get the original.
5. **Execution order:** controller methods first (including the override class), then `doc_events` in installed-app order. `"*"` doc_events run for every DocType, including system ones (GL Entry, SLE, Repost Item Valuation, Period Closing Voucher). Child-table `db_set` and status updaters fire the parent's `on_change`.
6. **Submit sequence:** `validate` → `before_submit` → `db_update` (docstatus=1 written) → `on_update` → `on_submit`. A caught-and-committed failure in `on_submit` leaves a "Submitted" document with partial postings.
7. **Saving a submitted document** runs only `before_update_after_submit` / `on_update_after_submit`, not `validate`, unless the controller re-invokes it.
8. **Commit semantics:** POST/PUT/DELETE commit, GET rolls back unless `frappe.local.flags.commit`. Background jobs commit on normal return, so a swallowed exception commits partial work. `frappe.db.after_commit` runs after the final commit.
9. **Synchronous mail:** `frappe.sendmail(..., now=True)` or `delayed=False` sends inside the request and commits the open transaction. Mail can go out for a save that later fails.
10. **InnoDB:** a deadlock rolls back the whole transaction. A lock-wait timeout rolls back only the statement unless `innodb_rollback_on_timeout=ON`. Find the setting or request it.
11. **API Server Scripts** with `allow_guest=0` are callable by **any** authenticated session, including Website Users, and accept GET. `frappe.db.set_value` skips permissions, validation and Version history.
12. **`@frappe.whitelist()`** with no role check is reachable by any logged-in user. `frappe.get_all` ignores permissions, `frappe.get_list` applies them. `doc.save()` enforces write permission unless `ignore_permissions` is set.
13. **Script reports:** `execute(filters)` receives client-controlled filters; any string interpolation into SQL is an injection candidate.
14. **Schedulers:** duplicate keys in the `scheduler_events` dict literal silently overwrite each other. A job is not re-enqueued while its previous run is queued, so the real overlap risk is between different jobs and user transactions. Default queue timeout is 300 s.
15. **Caching:** `get_value`/`get_doc` are not cached; `get_cached_value`/`get_cached_doc` are.
16. **Pricing re-evaluation:** mapping functions (`make_sales_invoice` etc.) call `set_missing_values()` again at the target's date and qty, so pricing rules are re-applied unless "Maintain Same Rate" is on.
17. **Frappe filters:** `["in", [""]]` matches NULL as well as empty strings. Treat `x or [""]` in delete filters as a data-loss bug.
18. **DB-resident customisations differ** between repository, local copy, staging and production. Always compare live vs source control; the live site is authoritative for what runs.
19. **Migrate quirks:** Report JSON fields in `ignore_values` are never re-applied to an existing Report; child tables retrofitted with `istable=1` never get `parent*` columns.
20. **Tree DocTypes** (Warehouse, Account, Cost Center, custom trees) rebuild `lft/rgt` under a table lock. A mis-parented node (for example a warehouse under another company's parent) can force whole-tree rebuilds on every posting (in one audit, the root cause of most deadlocks).

---

## 4. Live-site access recipe

```bash
J=<scratchpad>/cookies.txt
curl -s -c $J -X POST "$SITE/api/method/login" --data-urlencode "usr=$AUDIT_SITE_USER" --data-urlencode "pwd=$AUDIT_SITE_PWD" -o /dev/null -w "%{http_code}\n"
curl -s -b $J -G "$SITE/api/resource/Server%20Script" \
  --data-urlencode 'fields=["name","script_type","reference_doctype","api_method","allow_guest","disabled","module","modified"]' \
  --data-urlencode 'limit_page_length=0'
curl -s -b $J -G "$SITE/api/method/frappe.client.get_count" --data-urlencode 'doctype=Error Log' --data-urlencode 'filters={"creation":[">","2026-01-01"]}'
```

- Keep the cookie jar in the scratchpad and delete it at the end. If an API key is provided, use `Authorization: token <key>:<secret>` from env vars instead.
- If login fails (2FA, SSO), use the user's logged-in browser (Claude in Chrome / Playwright MCP) for GET reads, or stop and ask. Do not try other credentials.
- If the user's role cannot read a DocType (403), record "access restricted" and add the item to `data_request_list.md`.
- Expect maintenance windows. Retry once, then move on and note it.

---

## 5. Phases

You may run independent phases in parallel subagents, with the limits in Section 10. **Re-verify every Critical and High subagent claim yourself against code or data before it goes into a deliverable.** Subagents made confident errors in both earlier audits.

### Phase A: Inventory and architecture

1. **Apps:** list every app (bench folders, `apps.txt`, Installed Application on each site): version, branch, commit, remote, last commit date, custom or standard. Flag apps present on disk but not installed, and installed apps with no folder or no version.
2. **Metrics per custom app** (copy into `handoff_inputs.md`):
   - LOC by language, excluding `node_modules` and `dist`; DocTypes and child tables; reports, print formats, pages, workspaces.
   - Custom Fields and Property Setters per standard DocType (fixtures and `custom/*.json`).
   - Counts of `override_doctype_class`, `doc_events` per DocType, `"*"` doc_events, `override_whitelisted_methods`, `doctype_js`, `app_include_js`, monkey-patches, whitelisted methods, `allow_guest` methods, scheduler jobs, patches.
   - Integrations by direction.
3. **Classify** every customisation: Configuration / Extension / Core override / Core replacement (monkey-patch or copied core code, with similarity estimate).
4. **Architecture diagram** (Mermaid): sites, apps, integrations with direction, queues, schedulers, and where custom hooks run inside standard transactions.
5. **Cross-app coupling:** custom apps importing each other, missing `required_apps`, the same standard DocType hooked by several apps and in what order.

### Phase B: Business flow analysis (live site + code)

Work out how the business actually uses the system, from aggregates only.

1. **Usage map:** for each main DocType (selling, buying, stock, manufacturing, accounts, HR, projects, plus every custom transactional DocType), get counts by `docstatus`, `status`, `workflow_state`, company and month for the last 12 months. Identify which modules are really used and which are dormant.
2. **Workflows:** every Workflow (active or not), its states, transitions, roles and conditions. Check:
   - documents stuck in non-terminal states and their age distribution;
   - states with no outgoing transition, or roles that no user holds;
   - transition conditions that reference missing fields;
   - workflow vs DocPerm mismatches (a role can approve in the workflow but has no write/submit permission, or the reverse);
   - workflows that exist only in the DB, not in source control.
3. **Document chains:** trace the main chains (for example Lead → Opportunity → Quotation → SO → DN → SI → PE; MR → RFQ → SQ → PO → PR → PI → PE; BOM → WO → Stock Entry; plus custom chains). Count breaks: SO with no DN or SI after N days, PR without PI, PI without PR where the policy needs one, drafts older than 30/90 days, cancelled-then-amended rates.
4. **Lifecycle trace in code:** for each main DocType, list every custom function that runs, in execution order, client and server:
   > trigger → file:function:line → per document or per line → DB reads/writes → external I/O / mail → commits → background jobs
5. **Roles and access in practice:** users per role (counts only), System Manager count, Website Users with desk-reachable APIs, Role Profiles, Custom DocPerms that grant broad roles ("All", "Guest", "Employee") write or submit.
6. **Approvals and controls:** credit limits, budget controls, accounting dimensions marked mandatory, backdated-entry rules, frozen accounts, period closing, "allow negative stock", over-billing/over-receipt allowances. Say whether each control is configured, enforced in code, or bypassable.

### Phase C: Configuration review (live site)

Review each, compare with source control and with the second site, and flag risky values:

- **System Settings:** password policy, login attempts and lockout, session expiry, 2FA, `allow_guests_to_upload_files`, `disable_user_pass_login`, traceback display, time zone, date format, log retention.
- **Log Settings / Error Log retention**, Scheduler status, `server_script_enabled`.
- **Accounts Settings:** frozen accounts, book deferred entries, credit-limit bypass, immutable ledger, period closing, "Make Payment via Journal Entry", exchange-rate revaluation, and every custom field added to it.
- **Stock Settings / Stock Reposting Settings:** negative stock, valuation method, auto-reposting, Bin locking, over-delivery and over-receipt allowance.
- **Selling / Buying Settings:** maintain same rate, PO/PR required, supplier/customer naming, price-list behaviour.
- **HR / Payroll Settings** where installed.
- **India Compliance / GST Settings** where installed: e-invoice and e-waybill enabled, API mode (sandbox vs production), auto-generation flags. Read flags only, never credentials.
- **Naming Series:** gaps, shared counters (`format:` naming shares the empty-key counter), series that integrations write in parallel (lock contention).
- **Fiscal Years, Accounting Periods, Companies:** open/closed state, overlapping periods.
- **Warehouse / Account / Cost Center trees:** mis-parented nodes across companies, group nodes used in transactions.
- **Email Accounts:** count, enabled, which are default outgoing (no credentials). Notification and Auto Email Report recipients pointing outside the company domain (counts by domain).
- **Print Formats / Letter Heads** with Jinja that calls `frappe.db` or `frappe.get_all` (data exposure).
- **Custom DocPerms and User Permissions:** broad grants, missing `if_owner`, report/export rights on financial DocTypes.

### Phase D: Server Scripts, Client Scripts and other DB-resident logic

For every **Server Script** (live site): name, type (API / DocType Event / Scheduler / Permission Query), reference DocType or API method, `allow_guest`, enabled, module (empty = not in source control), last modified.
- Read each body and classify: permission bypass (`ignore_permissions`, `db.set_value`, `db.sql` writes), API scripts with no `frappe.only_for` / role check, writes that skip validation, `frappe.db.commit()`, mail to caller-supplied addresses, hard-coded lists of people, debug logging of request data.
- API scripts callable by any user that write are **Critical candidates**. Confirm and alert immediately (seen in earlier audits: scripts any user could call that created credit notes, e-mailed private files or disabled staff accounts in bulk).
- One-off clean-up scripts left enabled are common. Flag them.

For every **Client Script**: DocType, enabled, view (form/list), what it changes (rates, taxes, mandatory flags, hidden fields), and server calls it makes. Client-side "controls" are not controls; flag any that pretend to enforce a business rule.

Also review: **Webhooks** (target hosts, enabled, headers holding secrets as location only), **Notifications** (channel, condition, recipients by role vs fixed addresses), **Auto Email Reports**, **Assignment Rules**, **Scheduled Job Types** added by the DB, **Report** records with `is_standard = No` (query/script reports stored in DB), **Workspace** shortcuts to deleted DocTypes.

Write the comparison into `customisation_inventory.md`: live vs second site vs source control, counts and named items.

### Phase E: Runtime health from logs (live site, aggregates only)

- **Error Log:** retention range, total, and grouping by `method` / title for the last 30 days. Parse the latest N tracebacks in memory (do not export them) into frame names and table names to find:
  - deadlocks and lock-wait timeouts, and which DocTypes/tables take part;
  - repeated failures from one job or one integration;
  - failures in custom code vs standard code;
  - errors that show partial postings.
- **Scheduled Job Log:** failures by job, last success per job, jobs that never run (for example a duplicate dict key).
- **RQ Job / background job failures:** counts by method and queue, timeouts.
- **Email Queue:** counts by status (Sent / Error / Not Sent / Expired), oldest unsent, volume per day, error reasons grouped.
- **Repost Item Valuation:** counts by status, oldest failed, grouped error messages.
- **Integration Request** and custom request-log DocTypes: counts by status and endpoint, unretried failures, distinct documents never synced.
- **Version** history on master data (Supplier, Customer, Item, Address): which fields change most, and from which source (user vs integration user vs Administrator).
- **Deleted Documents, Access Log, Activity Log:** counts only, for unusual bulk deletes or exports.

### Phase F: Code review

1. **Performance:** per-line cost of hooks on large documents (500–1,000 lines). Count `get_doc`/`get_value`/`sql` inside loops, writes in loops, repeated loads, O(n²) matching, form-load server calls per row. Mark every number **theoretical**. Check indexes for custom queries via `information_schema.statistics` and `EXPLAIN` (local copy). Rank the top 10 hotspots.
2. **Concurrency and transaction integrity:**
   - Classify every `frappe.db.commit()` / `rollback()` as required / context-dependent / harmful / redundant, with totals.
   - Find synchronous HTTP or mail inside hooks.
   - Find `except Exception` / bare `except` that log and continue, each with a concrete "what gets committed" scenario.
   - Find read-modify-write without `FOR UPDATE` or an atomic update, `MAX()+1` IDs, raw SQL writes into other documents, and lock-order inversions between flows.
   - Check idempotency of every inbound API and job.
   - Keep standard ERPNext contention (Bin, SLE, GL, reposting, naming series) separate from what custom code adds.
3. **Ledger and data integrity:**
   - Every custom path that creates, edits or deletes SLE, Bin, GL Entry, Payment Ledger Entry or Serial/Batch data.
   - Anything that edits *posted* ledger rows in place (`db_update`, `db.set_value`, `db.delete` on GL Entry) instead of reverse-and-repost.
   - Sign on cancel, UOM conversion, valuation rate, posting date, bypass of StockController/AccountsController.
   - Custom budget, commitment or allocation engines: roll-up correctness, races, stale derived fields after amendments.
4. **Security:**
   - A table of **every** `@frappe.whitelist` method: guest access, HTTP verbs, read or write, permission check, `ignore_permissions`, caller-controlled doctype/name/filters/user, session switching (`set_user`), mail to caller addresses, file or PDF returns.
   - Every dynamic SQL site, classified exploitable vs safe.
   - Path traversal and SSRF, public vs private files written by code, web forms and portal pages with `login_required`, secrets in Data fields instead of Password fields, credentials or personal data in logs.
   - Overrides of auth or password flows, keeping `sanitize_redirect` and rate limits.
5. **Compliance visible in code:** personal data in logs or public files, `track_changes` on financial custom DocTypes, Version history skipped by `db_set`/`db.set_value`, GST/e-invoice fields written by custom code.
6. **Code health and upgrade readiness:**
   - Tests: count, coverage of money and stock paths, and whether CI runs and passes. Use `gh run list` for real results, since a workflow file can exist and fail every run.
   - Linters, pre-commit, semgrep and `nosemgrep`.
   - Patches listed in `patches.txt` that no longer exist on disk, non-idempotent patches, dead code, debug `log_error` left in hot paths, hard-coded company/user/role names, stashes or uncommitted work holding unreleased features.
   - Copied core code drift vs the checked-out version; blockers to the next major version.
7. **Code quality, DRY and standards:** see Phase F2 below. It is a separate pass because it counts patterns across the whole codebase rather than tracing flows.

### Phase F2: Code quality, DRY and standards compliance

The baseline is the Promantia Frappe skills (`promantia-frappe-standards`, `frappe-code-review`, `frappe-app-dev`, `code-style`). **The target repository's own conventions win where they differ.** Read each custom app's `CLAUDE.md`, `.pre-commit-config.yaml`, `pyproject.toml`, `.eslintrc` and `.editorconfig` first. For example, one project bans `_`-prefixed methods and explanatory comments, while the generic skill prefers `_` helpers. Report each conflict once in the standards matrix rather than flagging every occurrence.

#### F2.1 Hot-path query and complexity patterns (counted)

Scan every `.py` (and every `.js` for the client-side rows) in each custom app. Exclude `tests/`, `patches/`, `node_modules` and `dist` from the main count and list them separately. Use a small AST script (Python `ast`: walk each `For`/`While`/comprehension and record `frappe.db.*`, `frappe.get_doc`, `frappe.get_all/get_list`, `frappe.qb … .run()`, `.save()`, `.insert()`, `.submit()`, `db_set`, `frappe.call` calls inside its body, plus nested loops and membership tests). Then classify each hit by hand, because the same pattern is acceptable in a background job and harmful in a request or document hook.

Present the result as a tally per app, like this:

| # | Pattern | What to look for | app_x | app_y | In request/hook path | Top locations (file:line) |
|---|---|---|---|---|---|---|
| P1 | **DB call in loop (N+1)** | `get_value`/`get_doc`/`get_all`/`sql`/`exists`/`get_cached_*` inside `for`/`while`/comprehension; one query per row or per SLE/GL row | 42 | … | … | … |
| P2 | **O(n²): loop inside loop** | Nested loops over two document-sized collections (items × items, rows × heads) with no dict index | 11 | … | … | … |
| P3 | **O(n²): search over a list inside a loop** | `x in some_list`, `list.index()`, `next(r for r in rows if …)`, `[r for r in rows if r.k == v]`, `filter()` executed per outer row; fix by building a `dict`/`set` once | 5 | … | … | … |
| P4 | Write in loop | `.save()`, `.insert()`, `db.set_value`, `db_set`, `frappe.db.sql("update…")` per row instead of one bulk update | | | | |
| P5 | Whole document loaded for one value | `frappe.get_doc(...).field`, `get_doc().delete()` instead of `get_value` / `delete_doc` | | | | |
| P6 | Same document loaded repeatedly | `get_doc` of the same name in several helpers of one save; parent re-fetched inside child loops | | | | |
| P7 | Aggregation in Python | Fetch all rows then `sum()`/`len()` instead of SQL `SUM`/`COUNT`; `len(frappe.get_all(...))` used as a count | | | | |
| P8 | Unbounded query | `get_all`/`get_list`/`sql` with no filters or `limit_page_length=0`/`limit=0` in a request path; `fields=["*"]` | | | | |
| P9 | Chained fallback queries | `get_value(a) or get_value(b)` where one OR query would do | | | | |
| P10 | Expensive check before cheap check | DB call placed before an in-memory condition in the same `if` | | | | |
| P11 | Mutating a collection while iterating it; mutable default arguments | `for x in lst: lst.remove(...)`; `def f(x=[])`/`={}` | | | | |
| P12 | Hand-rolled caches | Caching in `frappe.flags`, `frappe.local` or module-level dicts instead of `@request_cache`/`@redis_cache`/`get_cached_*` | | | | |
| P13 | Client: server call per row or per refresh | `frappe.call`/`frappe.db.get_value` inside `forEach`/`$.each`/child-row loops, in `refresh`/`onload`, or `async: false` | | | | |
| P14 | Client: `refresh_field` inside loops; whole-grid re-render per row | | | | | |
| P15 | Unindexed filter columns used by custom queries | Join with `information_schema.statistics`; indexes must be committed in code (`search_index`, patch), not applied by hand | | | | |

The numbers in the P1–P3 rows are an example of the expected output format. Fill every cell with real counts or "0". For P1–P3 also give: the trigger (which DocType event or endpoint), whether it runs per document or per line, and a theoretical query count for a 500-line document.

Also report, per app:
- **function length** distribution: count of functions over 50 and over 100 lines, and the 10 longest with file:line;
- **file length:** files over 300 and over 1,000 lines;
- **maximum nesting depth over 4**, with locations;
- cyclomatic complexity, if `radon` is available (ask before installing).

#### F2.2 DRY (Don't Repeat Yourself) violations

Find and list, with every copy's location:

1. **Duplicated code blocks.** Use a token-normalised duplicate scan: hash every window of 6 or more consecutive normalised lines (strip whitespace, comments and literals), group identical hashes, and keep groups found in at least 2 places. Use `pylint --disable=all --enable=duplicate-code` or `jscpd` if available (ask before installing). Report each group: size, number of copies, locations, and whether the copies have already drifted apart.
2. **Copied core code:** functions or whole files copied from frappe/erpnext/hrms and then edited. Give the similarity to the checked-out version and the upstream fixes the copy has missed.
3. **The same rule in two places:**
   - a validation done in both JS and Python, or only in JS;
   - a state→role or status→colour map duplicated between Python and JS (for example, an approver map kept in both places);
   - the same constant (account names, roles, warehouse names, thresholds) hard-coded in several files instead of read from one settings record.
4. **Forked helpers:** two or more implementations of the same helper (date ranges, project lookups, budget roll-ups, mail building) across modules or across the two custom apps.
5. **Same query in many places:** a near-identical `frappe.db.sql`/`get_all` repeated with small changes that should be one function.
6. **Copy-pasted hook handlers:** the same handler body registered for several DocTypes by copying instead of one shared function or a `"*"`/list registration with a DocType guard. Also, the same block copied inside one file (in one audit, the same ledger block was copied four times).
7. **Report copies:** standard reports copied as custom reports, and copied print formats, that will not receive upstream fixes.

For each group, give a one-line consolidation recommendation (text only) and say whether it is a maintenance risk (copies have drifted, or fixes were applied to one copy only) or just tidiness.

#### F2.3 Standards compliance matrix

For each custom app, mark each rule **Pass / Partial / Fail**, with a violation count, two or three example locations, and how it was detected. A rule the repository's own conventions override is marked "N/A (repo convention)" with a pointer.

| Area | Rule (source skill) | How to detect |
|---|---|---|
| Structure | Controller (lifecycle) methods first, in Frappe's execution order, under `# --- Section ---` headers; helpers after, grouped by caller; calling functions above called functions (frappe-code-standards) | Read each controller and DocEvent file; list files out of order |
| Structure | DocEvent files: Imports → Controllers → `<Controller>` Helpers → Whitelisted Methods; DocEvent method names match the controller event name | Same |
| Structure | Functions small and single-purpose; files under ~300 lines where practical; no over-indented if/else soup; guard clauses (code-style, quality-code-review) | F2.1 metrics |
| Business logic location | No calculations or validations in client scripts; JS `validate`/`before_save` avoided; values must compute correctly when the document is posted via REST (frappe-code-standards) | Grep JS for arithmetic on fields, `frappe.throw`/`msgprint` validations, `validate:`/`before_save:` handlers; DB Client Scripts too |
| Deprecated APIs | No `cur_frm`, `$c_obj`, `get_query` (use `set_query`), `add_fetch`, `frappe.get_list(..., ignore_permissions=…)` misuse, `frappe.db.get_value` with list-name confusion; no `async: false` | grep |
| JS style | `async/await` instead of nested callbacks; `frm` parameter, not globals; `frm.events.*` only from lazily loaded `doctype_js` | grep |
| Translations | All user-facing strings wrapped in `_()` / `__()`; `frappe.throw` titles specific, not "Error"/"Message"; messages say what changed (row, field, before → after) | grep `frappe.throw(`/`msgprint(` without `_(`; JS `frappe.msgprint(` without `__(` |
| Config-driven customisation | Every override and notification can be switched off from a settings record and falls back to standard behaviour; overrides are thin wrappers that call `super()`; overrides documented with their controlling flag (frappe-code-standards customisation guidelines) | List each `override_doctype_class`, `override_whitelisted_methods`, monkey-patch, `"*"` doc_event and custom notification; check for a guard flag and `super()` call |
| Hard-coding | No company, warehouse, account, role, user or e-mail values in code; no hard-coded people in Server Scripts | grep for quoted company/warehouse/account suffixes, e-mail patterns, role names |
| Transactions | No `frappe.db.commit()`/`rollback()` in controllers, hooks or request handlers; `db.set_value`/`db_set` not used for status fields or state transitions (frappe-app-dev) | Phase F2 counts plus the Phase F commit classification |
| SQL | `frappe.qb` or ORM over raw SQL; raw SQL parameterised; consistent SQL formatting; no DB-specific SQL without need | grep `frappe.db.sql(` with `f"`, `.format(`, `%` or `+` |
| API design | `@frappe.whitelist()` parameters type-hinted; writing endpoints restricted with `methods=["POST"]`; doc-scoped logic as document methods (`frm.call`) rather than standalone APIs; permission checks inside controller methods, applied consistently to all mutating methods; guest APIs return only the fields guests need | AST over decorators and signatures |
| Errors and logging | No bare `except:` or `except Exception: pass`; tracebacks kept; no `print()`; no debug `frappe.log_error` in hot paths; destructive actions logged with who/when | grep |
| Python hygiene | No mutable default arguments; no module-level mutable state; unused imports removed; type hints on public functions; no wildcard imports | AST, or `ruff check` (run read-only if installed) |
| Comments and docstrings | Comments explain why, not what; no commented-out code; docstrings short (repo convention may forbid them) | grep for commented-out code blocks |
| Formatting | Repository formatter and linter pass: ruff/black/isort, eslint/prettier. Indentation consistent within a file | Run the linters **read-only** (`ruff check --no-fix`, `ruff format --check`, `npx eslint` without `--fix`) and count by rule |
| Schema and patches | Indexes committed in code; patches idempotent and ordered; schema changes on existing sites have data patches; `patches.txt` entries exist on disk | Phase F checks |
| Tests | Tests exist for money, stock and integration paths; deterministic (no random data, `freeze_time` for dates); CI runs and passes | Phase F checks |
| Hooks hygiene | `hooks.py` entries scoped and documented; no duplicate keys; no `"*"` doc_events without a cheap DocType guard first; `required_apps` declared when apps import each other | Read `hooks.py` |

Summarise the matrix as one score line per app, for example "18 rules: 7 Pass, 6 Partial, 5 Fail". Raise a risk-register row only where a violation has a real effect: a performance or security effect, a wrong result, or a maintenance trap such as drifted copies. Pure style issues stay in the matrix and are not inflated into findings.

### Phase G: Known incidents and leads

For each client incident and each known lead from Section 0: trace it to file:line and execution flow (code) and to log or data evidence (site). Give a verdict (Confirmed / Refuted / Changed) and a confidence (Confirmed / Likely / Potential), plus the runtime check that would settle it. Never let the lead list narrow the audit.

### Phase H: Integration audit

Inventory every integration: grep for `requests`, `httpx`, `urllib`, `msal`, `boto3`, `smtplib`, `FrappeClient`, `make_get_request`/`make_post_request`, OAuth, external URL strings, CDN script tags, Webhooks (DB), inbound APIs used by third parties, and e-mail families (doc-hook mail, workflow mail, scheduler reminders, supplier/customer mail with PDFs).

For each integration, answer the 12-point checklist with file:line and, where available, log counts. Write "not found" or "not applicable" rather than leaving a point blank:

| # | Checkpoint |
|---|---|
| 1 | Purpose; which side is master for each data element |
| 2 | Direction, protocol, trigger (hook / scheduler / button / API), sync or async |
| 3 | Data mapping, hard-coded values, UOM/qty/date/time-zone/tax handling, payload validation |
| 4 | Transaction boundaries: HTTP or commit inside document transactions, outbox pattern |
| 5 | Idempotency: unique external reference, unique index, docstatus-aware check, replay behaviour |
| 6 | Failure handling: retries, swallowed exceptions, partial commits, user visibility, manual retry path |
| 7 | Ordering and concurrency: out-of-order messages, overlapping jobs, batch size vs queue timeout |
| 8 | Authentication: inbound caller auth, outbound credential storage (Password vs Data field; location only), session switching |
| 9 | Logging: secrets or personal data in logs, retention, end-to-end traceability |
| 10 | Timeouts and performance: connect/read timeouts, token caching, per-record HTTP in loops |
| 11 | Reconciliation: any periodic check against the other system, and what divergence would go unnoticed |
| 12 | Configuration: base URLs, sandbox/production switch, per-company settings, behaviour when disabled |

End each with a verdict (Healthy / Needs Improvement / High Risk), top risks and fixes. Draw one Mermaid sequence diagram per main flow actually traced in code.

### Phase I: Hand-off facts

Record facts only (no judgement) for the other workstreams:
- customisation depth and coupling (monkey-patch and copied-core counts with locations);
- integrations to re-point, by direction and protocol;
- row counts of the main tables;
- log retention, queue timeouts, worker hints, deployment pipeline facts seen in the repository;
- version drift between environments;
- CI state.

---

## 6. Evidence and classification rules

Every finding carries: ID, app, file:line or DocType.field or log aggregate, triggering DocType/event, area, focus area, what and why, business impact, technical impact, recommendation.

- **Focus areas:** Security and Access, Data Quality, Performance, Customisation Technical Debt, Compliance, Architecture, Development and Maintenance.
- **Severity:** Critical (security breach, data corruption, transaction-integrity failure), High (frequent failures, serious deadlock risk, major degradation), Medium (conditional/limited), Low (minor), Info (observation).
- **Likelihood:** Almost certain / Likely / Possible / Unlikely.
- **Risk rating:** severity score (5/4/3/2/1) × likelihood score (4/3/2/1). ≥15 Extreme, 10–14 High, 5–9 Medium, <5 Low.
- **Confidence:** Confirmed (shown directly by code plus data, or live configuration), Likely (strong code evidence, not observed at runtime), Potential (needs investigation).
- **Effort (indicative, excludes business validation):** S ≤2 days, M 3–10, L 10–25, XL >25.
- **Quick win:** effort S, low regression risk, high value, no business decision needed.
- **Phase:** 1 critical risk reduction, 2 performance and reliability, 3 maintainability and upgrade readiness. Containment that is configuration-only (disable a script, change a setting) goes into a separate "Phase 0: this week" list.

Rules:
- Do not present theoretical risks as confirmed production issues. Live-site evidence beats code evidence for "what runs".
- Do not blame custom code for standard ERPNext behaviour. Say which it is every time.
- Never recommend bypassing standard stock, accounting or permission validation as a performance fix.
- When sources disagree (two subagents, code vs DB), settle it with a fresh query and say which figure you used.

---

## 7. ID scheme and consolidation

- Reviewers use prefixes: `SA-` (published Critical security alert), `S-` security, `D-` data/stock/GL/budget integrity, `C-` concurrency and transaction integrity, `PF-` performance, `I-` integrations, `A-` architecture and customisation, `H-` code health and upgrade, `Q-` code quality, DRY and standards (Phase F2), `CF-` configuration, `BF-` business flow, `L-` runtime/log evidence, `K-` known-lead re-verification.
- **Build `risk_register.csv` first**, before any narrative file, and deduplicate across reviewers there. Precedence for the canonical ID: SA > S > D > C > PF > CF > BF > L > I > A > H > Q; K rows stay separate. Keep the original IDs (no renumbering) and list merged IDs in `Related_IDs`. Then every narrative file cites canonical IDs only.
- Sort the register by severity first, then risk score, with K rows last.
- **Register columns:** `ID, Title, Area, Focus_Area, System, Environment, App, App_Version, DocType_Event, Evidence_Type, Evidence_Location, Description, Technical_Impact, Business_Impact, Severity, Likelihood, Risk_Rating, Confidence, Recommendation, Phase, Effort, Quick_Win, Needs_Runtime_Validation, Related_IDs, Status`. Write it with Python's `csv` module.
- Before finishing, run a check: every ID cited in any `.md` exists in the register (or is labelled as merged), and no file contains `/home/`, e-mail addresses or credentials.

---

## 8. Deliverables (in the output folder)

| File | Content | Audience |
|---|---|---|
| `audit_report.md` | Business-friendly entry point: header, "Start here" table of all files, ten-line summary, scope and limitations, what the system does, how to read findings, 12–16 most important findings in plain English, what it means for daily users, action plan summary, unknowns, answers to Section 9, glossary | Client management, audit lead |
| `security_alerts.md` | Critical security findings, written as they are confirmed: plain English, evidence, why serious, what was not verified, containment steps (recommended, not performed), overall Critical count | Client security contact |
| `technical_audit_report.md` | Method, systems table, live evidence log (versions, counts, settings, logs), framework behaviours verified, lead-auditor re-verification record, known-lead table, all phases in depth, commit classification, deadlock catalogue, per-line cost table, limitations, appendices | Developers, technical leads |
| `code_and_integration_assessment.md` | App inventory, versions per environment, metrics, classification, monkey-patch and copied-core registers, override register, Mermaid architecture, lifecycle maps, integration inventory | Architects |
| `integration_assessment.md` | Verdict table, inventory, 12-point checklist per integration, cross-cutting issues, sequence diagrams, not-found list, settings to check | Integration owners |
| `business_flow_assessment.md` | Phase B: usage map, workflow analysis, document-chain breaks, stuck/aged documents, role and approval gaps (aggregates only) | Process owners |
| `configuration_review.md` | Phase C: each settings area, current value, risk, recommendation; drift between environments | Client IT, functional leads |
| `code_quality_standards.md` | Phase F2: pattern tally table (P1–P15) per app with top locations, function/file size metrics, DRY register (duplicate groups, copied core, rules duplicated JS/Python, forked helpers), standards compliance matrix per app with score lines, repo-convention conflicts, linter counts by rule | Developers, technical leads |
| `customisation_inventory.md` | DB-resident logic vs source control: Server Scripts, Client Scripts, Workflows, Custom Fields, Property Setters, DocPerms, Notifications, Webhooks, Reports; drift; risks | Client IT |
| `runtime_health.md` | Phase E: Error Log, job, mail, repost and integration-log aggregates, with deadlock/lock-wait analysis | Support, technical leads |
| `risk_register.csv` | One row per canonical finding (Section 7) | Audit team (spreadsheet) |
| `recommendations_roadmap.md` | Phase 0 containment, Phases 1–3 as work packages (IDs, priority, effort, dependencies, risks, functional validation needed), indicative totals clearly labelled as estimates, quick wins, full item list by phase generated from the register | Delivery leads |
| `evidence_index.md` | Pinned commits and versions, evidence sources (which DocTypes read on which site, which queries), every finding with evidence type and location | Reviewers |
| `functional_flow_guide.md` | How the system works for non-technical readers, and where custom code joins each flow | Client users, new team members |
| `business_questions.md` | Questions the code and data cannot answer (intent, policy, tolerances), with related IDs and who may know. Never assume answers | Client process owners |
| `data_request_list.md` | Evidence to be provided by the client: deployed commits, production exports of DB customisations, DB settings (`innodb_*`, isolation, deadlock capture, slow log), web access logs for risky endpoints, Recorder traces, integration specs and volumes, masked samples | Client IT |
| `local_frappe_capability_inventory.md` | Skills, tools and access available to implement fixes (verified / not tested / not available / restricted) and a fix-pattern mapping | Delivery team |
| `handoff_inputs.md` | Phase I facts for other workstreams | Other workstreams |
| `claude_artifact_prompt.md` + `<Client> ERPNext Audit Review.html` | Client-friendly tabbed review page (Section 11) | Client stakeholders |

If the live site was not available, mark `business_flow_assessment.md`, `configuration_review.md` and `runtime_health.md` as "local copy only", or merge their content into `technical_audit_report.md` and say so.

---

## 9. Final questions the audit must answer

1. Which apps are installed on each system, which are custom, and what does each do? Which code is actually deployed?
2. How is the system really used (modules, volumes, workflows), and where do documents get stuck?
3. How many customisations affect each major transaction, and of what kind?
4. Which configuration settings are risky, inconsistent between environments, or missing?
5. What logic lives only in the database, and what does it do?
6. What do the error, job, mail and repost logs say about reliability?
7. Which custom functions cost the most on large documents, and can the system handle the expected volume with integrations running?
8. Which custom operations contribute to deadlocks or lock waits, and what is standard behaviour?
9. Where can partial or "hidden-error" documents be committed, and where are posted ledgers edited in place?
10. What security vulnerabilities exist, and which are Critical (reported within 24 hours)?
11. For each integration: is it reliable, idempotent, secure and reconcilable?
12. What are the root causes of the client's incidents, and how confident are we?
13. What is the state of code health, tests, CI and upgrade readiness?
14. How many N+1 queries, nested-loop (O(n²)) and list-search-in-loop patterns are there, which sit in request or document-hook paths, and where is the DRY principle or the coding standard broken in ways that cause real risk?
15. What should be fixed first, and which items are quick wins?

---

## 10. Working method (lessons from earlier audits)

1. **Inventory first.** Never draw conclusions from a single function.
2. **Use parallel reviewers sparingly.** Use at most 5 subagents with disjoint scopes, for example:
   - inventory, lifecycle, code health, plus the Phase F2 pattern scan, DRY and standards matrix;
   - performance and concurrency;
   - stock, GL and data integrity plus known leads;
   - security plus Server Scripts;
   - integrations plus logs.
   Running 5 at once hit the 5-hour spend limit in an earlier audit, so warn the user before fanning out.
3. **Write raw output incrementally.** Each reviewer writes its raw findings to `<scratchpad>/raw_<phase>.md` as it goes, so an interrupted agent can be resumed (send it a message) instead of restarted.
4. **Re-verify every Critical and High claim yourself:**
   - read the code;
   - run the count;
   - confirm on the live site with a GET.
   Record the re-verification in `technical_audit_report.md`.
5. **Count conflicts are normal.** Two reviewers will report different numbers (for example, enabled Server Scripts). Settle each with one fresh query, then use that figure everywhere.
6. **Write in two steps:**
   - one writer builds the deduplicated register and a `dedup_map.md` (raw ID → canonical ID, counts);
   - then 2–3 writers produce the narrative files in parallel from the register.
7. **Build the HTML from data, not by retyping.** Use a small generator script that:
   - embeds `risk_register.csv` as JSON;
   - embeds selected markdown sections, rendered with a pinned `marked` from cdnjs;
   - quotes verbatim code excerpts from source by file:line range.
   Check the generated script with `node --check` and render it once at desktop and phone width if a headless browser is available.
8. **Keep it plain.** Use professional English, define jargon on first use, separate confirmed from likely, and keep a calm tone.
9. **Chat summary at the end:**
   - output paths;
   - counts by severity;
   - the Critical items;
   - what still needs runtime validation;
   - where the links are.

---

## 11. Client review page and publishing

1. Write `claude_artifact_prompt.md` (client-friendly artifact brief) into the output folder, then build `<Client> ERPNext Audit Review.html` from it. The page needs:
   - **Tabs:** Overview, Security, Accounting/stock/budget, Performance and reliability, Business flow, Configuration, Integrations, Code and customisation, Code quality and standards (pattern tallies, DRY register, compliance matrix), Known issues, How the system works, Recommendations, Open questions, All findings (searchable, filterable).
   - **One card shape for every finding:** Issue, Why it matters, Evidence, Code snippet (verbatim or "No code snippet available in the supplied material"), Suggested solution, Status or dependency.
   - **Labels:** severity and confidence as text labels, not colour alone.
   - **Layout:** light and dark themes, works at phone width, keyboard-operable tabs.
   - **Notes:** a "How to use" note and a source-files note.
   - **Coverage:** every register row appears.
2. **Ask the user where to publish before doing it.** The page lists open vulnerabilities. Options:
   - **Local only.**
   - **Private GitHub repo** (`gh repo create <owner>/<client>-erpnext-audit --private --source . --push`). On a free GitHub plan, Pages works only on public repos, so a private repo has no Pages link.
   - **Private claude.ai artifact** (publish the body-only HTML; the user shares it from the page's Share menu).
   - **Public GitHub Pages** (add `.nojekyll` and an `index.html` meta-refresh to the review page). Only with explicit user approval, and not while Critical items are open.
3. Before any push:
   - strip absolute paths, home-directory names, e-mails and credentials;
   - follow the repository's commit conventions, including any rule against AI attribution in CLAUDE.md.

---

## 12. Start

1. Confirm the Section 0 inputs with the user, and list anything missing (for example "no live site", "no credentials", "no local bench").
2. Fill in the systems table.
3. Run Phase A.
4. Tell the user the plan and the parallelism you intend to use before spawning reviewers.
5. Report Critical security findings in chat as soon as they are confirmed.
