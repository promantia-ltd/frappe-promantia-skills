---
name: promantia-frappe-standards
description: Applies the Promantia Frappe / ERPNext Coding Standards v1.3 (rule IDs such as PY-01, SQL-02, TX-01, SEC-30, CUS-12, TR-01, PERM-03, GIT-05, P1–P15, with v15 / v16 marks and v17-critical flags) when writing, reviewing or auditing Frappe/ERPNext code. Use it whenever you write or change a controller, DocEvent hook, extend_doctype_class mixin, hooks.py, whitelisted API, client script, report, patch, custom field, background job or integration in a custom Frappe app; whenever you name a repository or branch or add a changelog entry; whenever you review a pull request or diff of Frappe code; whenever someone asks to "check against our standards", "review this PR", "is this v16-safe", "will this break on v17", or wants a compliance report on an app; and whenever a review comment should cite a rule ID. It complements frappe-code-review and code-style: use this one when Promantia rule IDs, MUST/SHOULD levels, version differences or the PR checklist matter.
---

# Promantia Frappe / ERPNext coding standards (v1.3)

The full standards text, with every rule, is in `references/standards-v1.3.md`. This file tells you how to use it. Read the relevant section of the reference before you write or judge code in that area. The rule text is authoritative; the summaries here are only reminders.

Version 1.3 (10 December 2026) is still a draft for review. It adds 72 rules to v1.2 and keeps every v1.2 rule ID. Rules that are new or changed in 1.3 carry `NEW` or `CHANGED` in the reference.

## Before you start

1. **Project rules come first (rule 1.3).** Read the repository's `CLAUDE.md`, `.pre-commit-config.yaml`, `pyproject.toml`, `.eslintrc` and `.editorconfig`. Where they differ from the standards, follow the project and say so once ("N/A (project rule)"). For example, one project bans `_`-prefixed helpers, although PY-04 prefers them. If there is no `CLAUDE.md`, note WK-03 once (Low) and carry on with the standards alone.
   Before proposing a new off switch (CUS-01), look for a settings DocType the app already has. Search the app's DocType JSON files for `"issingle": 1`, then add the flag there.
2. **Know the Frappe version.** Use `git -C apps/frappe describe --tags`, or the deployed commit if you know it, and read the supported range in `pyproject.toml` (VER-01). Use only APIs that exist in that version (main rule 5). If unsure, read the code in `apps/frappe` or `apps/erpnext`. Don't guess.
   - A rule with no version mark applies to v15 and v16. A rule marked **v15** or **v16** applies to that version only. Section 20.1 lists every v15/v16 difference in one table.
   - A rule marked **v17 ⚠** applies now, on every v15 and v16 project, to every new or changed line (VER-04). Treat a v17 finding as a MUST, with High severity. Section 20.2 lists the searches.
   - If an app supports v15 and v16 from one branch, use the form that works on both (usually Query Builder, Frappe helpers or keyword arguments). Otherwise keep a protected maintenance branch (`version-15`) for the older major (VER-02).
3. **Never run anything on a production site (WK-01).** Ask before `reinstall`, `drop-site`, `restore` or `--force`.

## The five main rules (check these first)

| ID | Rule |
|---|---|
| MR-1 | Controller methods first, in the order Frappe runs them; helpers after; whitelisted methods last. |
| MR-2 | Business logic in Python, not JavaScript. JS only handles the screen. |
| MR-3 | Every customisation has an on/off setting. When off, standard behaviour runs. |
| MR-4 | Every message the user sees is translated by the 4.3 rules: `_("")` in Python, `__("")` in JS. |
| MR-5 | No deprecated APIs (`cur_frm`, `$c_obj`, `get_query`, `add_fetch`, the APIs deprecated in v16), and every v17 ⚠ rule followed. |

The standards number these 1–5. MR-1 to MR-5 are the names used in reviews.

Think in this order: **is it correct, is it secure, is it easy to maintain.** The worst bug quietly saves wrong stock or accounting data without any error.

## When you write code

Pick the simplest way to customise (section 5.2):
1. Settings only: Custom Field, Property Setter, Workflow, Notification. Ship them as 5.6 and 5.7 say.
2. `doc_events`.
3. **v16:** `extend_doctype_class` with a mixin (CUS-12). This is the first choice on v16, because Frappe combines the mixins of all apps.
4. `override_doctype_class`, on v15 or when a mixin is not possible: inherit the class that is actually in use, call `super()`, and check that no other app overrides the same DocType (CUS-07). On v16 the class must inherit from the original.
5. `override_whitelisted_methods`.

Never edit, monkey-patch or copy core code (CUS-11). Copied code stops getting Frappe's fixes.

If an app already has monkey-patches that cannot move to a hook yet (CUS-09), put them in a core patch register: one `CorePatch` entry for each patch, a "Disable …" checkbox, rebinding of `from … import` copies, and a fingerprint check after `migrate` that reports upstream changes. Read `references/core-patch-register.md` before you add or review one. The register does not make a new monkey-patch acceptable when a hook can do the work.

Use these patterns. Each one exists because its opposite caused real bugs.

**Off switch (CUS-01, CUS-02).**
```python
def validate(doc, method=None):
	settings = frappe.get_cached_doc("Client XYZ Settings")
	if not settings.enable_custom_validation:
		return  # standard behaviour
	run_custom_validation(doc)
```

**v16 mixin (CUS-12).** A plain class with no base class. Call `super()` in each overridden lifecycle method, then the off switch. Prefix the mixin's own helpers with the app name, because all mixins share one class. Don't assume your mixin runs first or last.
```python
class PaymentEntryMixin:
	def validate(self):
		super().validate()
		if not is_enabled("custom_payment_validation"):
			return
		self.myapp_check_custom_rules()
```

**Custom fields (CF-01 to CF-05).** Create the custom fields that code depends on with `create_custom_fields()` from `after_install` and from a patch for each change. Don't ship them as fixtures: fixtures are imported again on every migrate and overwrite what the client changed in Customize Form. Don't ship Property Setters for things the client adjusts. Use fixtures only for records the client must not change, filtered by name (DB-06). Removing a field needs a patch.

**Whitelisted method (SEC-01 to SEC-30).**
- Type-hint every parameter.
- Declare GET or POST.
- Check permission first. `frm.call` on a controller method checks only read permission, so a controller method that changes data, sends messages or calls other systems starts with `self.check_permission("write")` (or `"submit"` / `"cancel"`) (SEC-30).
- Read lists with `get_list`.
- No mass assignment from `form_dict` or `**kwargs` (SEC-18).
- Use `ignore_permissions` only for system records, with a comment saying why. Never `frappe.set_user("Administrator")` (SEC-23).
- Add `@frappe.rate_limit` to OTP, login-like, password-reset and "does this exist" lookups (SEC-28).

```python
@frappe.whitelist(methods=["POST"])
def update_item_quantities(material_request: str, updated_items: list):
	doc = frappe.get_doc("Material Request", material_request)
	doc.check_permission("write")
	...
```

**Permissions (9.4).** Role permissions in the DocType JSON (PERM-01). Sensitive fields on permlevel 1 or higher (PERM-02). `permission_query_conditions` and `has_permission` agree (PERM-03). `read_only`, `hidden` and `depends_on` are not enforced on the server, so protect such fields in `validate` or with a permlevel (SEC-20). Script reports apply the user's permissions, including User Permissions (SEC-22). Never give permissions to the All role (SEC-24). A `has_permission` hook always ends with an explicit `return True` or `return False`: on v16, None denies access (HK-06).

**Queries (SQL-01 to SQL-15).** Use Query Builder for anything beyond a simple ORM call. Never build SQL text with f-strings, `.format()`, `%` or `+`. Never put user input into `Field()` or `DocType()`. A search function for a Link field must have `@frappe.validate_and_sanitize_search_inputs`, because a direct call to the method skips the framework's cleaning. Pass `order_by` whenever the result depends on order: when the DocType sets no sort field, the default is `modified desc` on v15 and `creation desc` on v16 (SQL-14). No SQL text such as `"sum(qty) as total"` in `get_all` / `get_list` fields; it fails on v16 (SQL-15).

**Saving data (TX-01 to TX-18).**
- No `frappe.db.commit()` or full rollback in controllers, hooks, whitelisted methods, reports or tests. On v16 a commit inside a `doc_events` handler is ignored with a warning, not an error; controller methods, mixins, whitelisted methods, reports, tests and all of v15 are unprotected.
- If writes are lost in a GET request, use `methods=["POST"]`, not a commit.
- In scheduler and enqueued jobs, a broad `except Exception` is allowed only with `frappe.db.rollback()` before `frappe.log_error()`.
- Send mail and call other systems after commit (`enqueue_after_commit=True` or `frappe.db.after_commit`).

**Caching (PF-01, PF-09 to PF-12).**
- Use Frappe's caches, never a home-made cache in `frappe.local` or `frappe.flags`. For settings and other data read often, use `frappe.cache.get_value` / `hget` with a `generator`, and key names that start with the app name.
- Clear the key with `hdel` / `delete_value` in `on_update`, `on_trash` and `after_rename`, inside `frappe.db.after_commit.add(...)`. Don't refresh it with `hset` from the hook: Redis is not rolled back, so a failed save leaves unsaved values in the cache (PF-10).
- Write `frappe.cache.hget(...)`, not `frappe.cache().hget(...)`: deprecated on v16, removed in v17 (PF-11, v17 ⚠). On v15 `hdel` takes one key.
- A whitelisted method that returns cached data checks permission first (PF-12).

**Hooks (PY-25 to PY-38, HK-02, HK-05).**
- Checks go in `validate`. Side effects go in `on_submit`/`on_update`.
- In `on_*`/`after_*` hooks, use `self.db_set`. Elsewhere, never use `db_set` or `frappe.db.set_value` for a status or state change (SQL-05).
- Set the name only in `before_naming` / `autoname` (PY-35). Block or clean up deletes in `on_trash` (PY-36). Fix names kept in Data fields or JSON in `after_rename` (PY-37). Undo what a draft created in `on_discard`, not `on_cancel` (PY-38).
- A `"*"` doc_event must check the DocType on its first line.
- No queries inside loops in hooks on busy DocTypes.

**Messages and translations (TR-01 to TR-03, SEC-21, ERR-04).**
- Fill placeholders outside the translation call: `_("Invoice {0} is overdue").format(name)`. Never put an f-string, `+`, `%` or `.format()` inside `_()` / `__()`.
- Translate whole sentences, and never compare translated text in logic.
- `frappe.throw`, `msgprint` and HTML fields render HTML. Escape user values with `escape_html`; `frappe.bold()` does not escape.
- Call `frappe.log_error` with keywords (`title=`, `message=`, `reference_doctype=`, `reference_name=`).

**User IDs (PY-34, NT-05, v17 ⚠).** `frappe.session.user`, `owner` and `modified_by` are user IDs, not e-mail addresses. From v17, new users get a random ID. Use `get_email_address(user)` for mail and `get_fullname(user)` for display.

**Stock and accounting (LED-01 to LED-11).**
- Never write GL Entry, Stock Ledger Entry or Payment Ledger Entry rows directly.
- Use `flt(x, precision)`, never `datetime.now()`, and never hard-code company, account, warehouse or naming series.
- Mapping one document from another re-applies pricing rules unless "Maintain Same Rate" is on.
- **v16:** `get_value` on a Single DocType returns typed values, so compare with `cint(...)`, never `== "1"` (PY-20).

**JS (JS-01 to JS-19).** A JS `validate` or `before_save` that *sets* field values (for example forcing currency or exchange rate) breaks JS-05 and MR-2 (MUST), not only JS-06 (AVOID). It silently changes saved data for desk users, and documents made by the API, data import or the mobile app skip it. Move it to the Python controller.
- Set filters with `frm.set_query` in `setup`.
- Use `frm`, never `cur_frm`.
- Never name a helper after a field or a standard event: every key in the object runs as an event handler (JS-17). In `doctype_js` for standard or other apps' DocTypes, prefix a helper with the app name only when the standard Frappe/ERPNext or another app's script for that DocType already has a helper or event with the same name; otherwise keep the plain name (JS-18).
- Never build Desk URLs by hand (`"/app/" + doctype`); v16 uses `/desk`. Use `frappe.set_route`, `get_url_to_form` or `get_form_link` (JS-19).
- Make one server call for all rows.
- Wrap every message in `__()`.
- Escape user text before it goes into HTML.

**Tests (TST-01 to TST-11).** Use the base class for the version: `FrappeTestCase` on v15; `IntegrationTestCase` / `UnitTestCase`, `EXTRA_TEST_RECORD_DEPENDENCIES` and `frappe.in_test` in v16 code (TST-04, TST-11). Rollback happens once per test class, so give per-test records unique names and don't assert on totals other tests in the class can change (TST-03). Every whitelisted method gets a negative permission test that expects `frappe.PermissionError` (TST-10). Test each customisation with its setting on and off (CUS-03, TST-07).

**Repositories, branches and changelog (GIT-01 to GIT-12).**
- Repository names: `<privacy>-<client>-<project>` or `<privacy>-frappe-<project>`, with `priv-` or `pub-`, lowercase and hyphens. A `pub-` repository holds no client data or credentials. The app inside keeps its underscore Python name.
- Branches: `develop` (default) → `preprod` → `master`, all protected, no direct pushes, never skip a stage. 1 approval to merge into `develop`; 2 into `preprod` or `master`.
- Work branches: `feature/<ticket-id>-<desc>` and `bugfix/<ticket-id>-<desc>` from `develop`; `hotfix/<version>-<desc>` from `master`, then merge `master` back into `preprod` and `develop`.
- Tag every production release `vMAJOR.MINOR.PATCH`, matching the `CHANGELOG.md` heading. Add a Keep a Changelog entry under `Unreleased` in the same PR as the change.

Done means `migrate` runs clean, tests pass, and pre-commit and semgrep pass (FMT-08, AUTO-01). Run them; don't assume. The author runs them. A reviewer checks the CI result (`gh run list`) and runs `pre-commit run --files <changed files>` when it is installed. If a tool is not installed (ruff, prettier, eslint, semgrep), say "not run: <tool> not installed" and report formatting issues found by reading, marked as such. Never claim a check passed that you did not run.

## When you review a pull request or diff

1. **Run the scanner** for mechanical candidates. It is read-only:
   `python3 <skill-dir>/scripts/scan_standards.py apps/<app> --max 20`
   For a pull request, point it at the folders of the changed files instead (any folder works), then keep only the hits in changed lines. App-level checks (hooks.py, `required_apps`, fixtures, `has_permission` hooks, `pyproject.toml`) run only when you pass the app root.
   Every hit is a candidate, not a verdict. A commit in a scheduler job can be allowed (TX-15, TX-17), and a whitelisted method may check permission in a helper in another module. TST-11 hits matter only in v16 code. Read the code before you report a hit. The scanner can't judge layout, business logic in JS, off switches, copied core code or tests; check those by reading.
2. **Use the Checked by column (section 1.6).** Rules checked by `semgrep`, `ruff` / `eslint` or `test` only need a look at the CI result. Spend review time on the `review` rules.
3. **Read the diff by area,** using the checklist in section 21 of the reference: layout, hooks, size, logic in JS, JS helpers and routes, old APIs and versions, messages and translations, customisation, hard-coded values, queries, saving data, performance, security, permissions, ERPNext, errors, Python habits, schema/patches/fixtures, tests, Git and CI, hooks.py, release.
4. **For each problem, write a comment that:**
   - names the rule ID and file:line;
   - says what can go wrong and for whom;
   - suggests a fix;
   - says whether the problem is in custom code or standard Frappe/ERPNext behaviour. Don't blame custom code for standard behaviour;
   - says which Frappe version it applies to, when that matters.

   Never copy passwords or keys into a comment.
5. **Grade each problem with section 22.1:**
   - **Critical:** security hole, wrong stock or accounting data, half-saved documents. Blocks the merge; tell the technical lead the same day (SEC-16).
   - **High:** frequent errors, deadlock risk, very slow saves, code that breaks on the project's next Frappe version (a v17 ⚠ finding). Blocks the merge.
   - **Medium:** fix in this PR, or a ticket the reviewer agrees to.
   - **Low:** fix if easy.
   - **Style:** does not block. Style issues block only when they cause a real problem (section 14.2 note).

   The rule level and the severity answer different questions. A **MUST** break blocks the merge whatever its severity (rule 1.2), unless the technical lead approves an exception in writing in the PR. The severity says how urgent and how harmful the problem is, so give both: "SEC-01 (MUST, Medium)".
6. **End with the Appendix A checklist,** ticked or unticked.

Review comment format:

```
SQL-02 at queries.py:48 (MUST, Critical)
What: the browser-supplied `searchfield` is pasted into the SQL text inside backticks.
Risk: any logged-in user can call this whitelisted method directly and read any table.
Fix: add @frappe.validate_and_sanitize_search_inputs, or allow only ("name", "item_name").
Source: custom code (not standard ERPNext). Versions: v15 and v16.
```

## When you check a whole app against the standards

Use this for compliance reports and audits.

1. Read the project's own rule files first (rule 1.3), and note the Frappe version and supported range.
2. Run the scanner with `--json`.
3. Give every rule ID one row: `Rule | Level | Verdict (Pass / Partial / Fail / N/A) | Violations | Examples (up to 3 file:line) | Related findings | Note`. Say how each count was made (scanner, AST, grep, reading). Mark version-specific rules N/A when they don't apply to the app's version, except v17 ⚠ rules, which always apply.
4. Answer the 12 integration questions (section 12) for each integration. Call them IQ-1 to IQ-12, because the standards number them without IDs.
5. Raise a separate finding only when breaking a rule has a real effect (security, wrong data, performance, an upgrade break, or a maintenance trap such as copies that have drifted apart). Pure style stays in the table.
6. Summarise as counts per section, the list of MUST rules broken, and the v16 upgrade and v17 ⚠ work (section 20).

Watch for clashing IDs. The standards' caching and profiling rules PF-01 to PF-12 share names with audit findings that use a PF- prefix. Say which one you mean.

## Frappe behaviours that cause real bugs

Section 19 of the reference lists 32 of them. The ones that most often decide a review:
- `override_doctype_class` replaces, it does not combine: the app installed last wins. On v16 use `extend_doctype_class`.
- `override_whitelisted_methods` changes only HTTP calls. Python callers still get the original.
- On submit, the document is marked submitted before `on_submit` runs.
- Saving a submitted document skips `validate`.
- GET requests roll back their writes.
- A job commits its work even after a caught error.
- `frappe.throw` inside `try/except Exception` is swallowed.
- `sendmail(now=True)` sends before the save finishes, and it also commits (on v16 the commit is ignored only inside a `doc_events` handler).
- `db.set_value`/`db_set` skip validation, hooks, permissions and Version history.
- `get_all`, `get_value`, `exists`, `count` and Query Builder skip permissions; `get_list` checks them. Report role permissions decide only who opens a report, not which rows it shows.
- `frm.call` on a controller method checks only read permission.
- `read_only`, `hidden` and `depends_on` are not enforced on the server.
- `frappe.throw` and `msgprint` render HTML.
- `frm.events` keeps the last function per name, and any key named like a field runs when that field changes.
- Fixtures overwrite the live records on every migrate. A Notification switched off on the live site comes back on if the fixture says enabled, and Customize Form changes to shipped Custom Fields are lost.
- Test rollback happens per test class, not per test.
- `log_error` arguments changed order in v14: positional calls put the traceback in the title.
- **v16:** a commit inside a `doc_events` handler is ignored with a warning (no error); `frappe.cache()` is deprecated, use `frappe.cache`; the classic print builder and wkhtmltopdf are deprecated; default sort is `creation desc`; Single values are typed; a `has_permission` hook returning None denies access.
- **v17 ⚠:** new users get a random ID, not their e-mail.

## Lessons from real audits

`references/audit-lessons.md` lists real rule breaks found in client apps, each with the rule ID, what went wrong and the fix. Read it when you review overrides, attendance or HR automation, stock entry overrides, `"*"` hooks, proforma or billing logic, fixtures, or AI-assistant apps. Those are where the expensive mistakes were.

## Reference files

- `references/standards-v1.3.md`: the full standards, with all 266 rule IDs:
  - sections 1–22 (section 17.3–17.8 has the repository, branch and changelog rules; section 20 is the v15 / v16 / v17 version table; the review checklist is section 21 and review comments are section 22);
  - Appendix A (pull request checklist);
  - Appendix B (glossary);
  - Appendix C (project CLAUDE.md template).
- `references/audit-lessons.md`: real breaks and fixes, by rule.
- `references/core-patch-register.md`: how to contain existing monkey-patches (CUS-09, CUS-11): register, off switches, rebinding and an upgrade fingerprint check.
- `scripts/scan_standards.py`: read-only static scanner (Python AST, DocType JSON, hooks.py and JS patterns) covering about 60 rules that a script can detect, including the v16 and v17 ⚠ checks.
