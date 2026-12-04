---
name: promantia-frappe-standards
description: Applies the Promantia Frappe / ERPNext Coding Standards v1.2 (rule IDs such as PY-01, SQL-02, TX-01, SEC-06, CUS-01, LED-08, P1–P15) when writing, reviewing or auditing Frappe/ERPNext code. Use it whenever you write or change a DocType controller, DocEvent hook, hooks.py, whitelisted API, client script, report, patch, background job or integration in any custom Frappe app; whenever you review a pull request or diff of Frappe code; whenever someone asks to "check against our standards", "review this PR", "is this code OK", or wants a compliance report on an existing app; and whenever a review comment should cite a rule ID. Prefer it over generic code-review advice for Frappe Python/JS. It covers the Python, JavaScript and customisation rules in one place, and complements frappe-code-review (general review checklist) and code-style: use this one when the Promantia rule IDs, MUST/SHOULD levels or the PR checklist matter.
---

# Promantia Frappe / ERPNext coding standards (v1.2)

The full standards text, with every rule, is in `references/standards-v1.2.md`. This file tells you how to use it. Read the relevant section of the reference before you write or judge code in that area. The rule text is authoritative; the summaries here are only reminders.

## Before you start

1. **Project rules come first (rule 1.3).** Read the repository's `CLAUDE.md`, `.pre-commit-config.yaml`, `pyproject.toml`, `.eslintrc` and `.editorconfig`. Where they differ from the standards, follow the project and say so once ("N/A (project rule)"). For example, one project bans `_`-prefixed helpers, although PY-04 prefers them. If there is no `CLAUDE.md`, note WK-03 once (Low) and carry on with the standards alone.
   Before proposing a new off switch (CUS-01), look for a settings DocType the app already has. Search the app's DocType JSON files for `"issingle": 1`, then add the flag there.
2. **Know the Frappe version.** Use `git -C apps/frappe describe --tags`, or the deployed commit if you know it. Use only APIs that exist in that version (main rule 5). If unsure, read the code in `apps/frappe` or `apps/erpnext`. Don't guess. For the test base class per version, see TST-04.
3. **Never run anything on a production site (WK-01).** Ask before `reinstall`, `drop-site`, `restore` or `--force`.

## The five main rules (check these first)

| ID | Rule |
|---|---|
| MR-1 | Controller methods first, in the order Frappe runs them; helpers after; whitelisted methods last. |
| MR-2 | Business logic in Python, not JavaScript. JS only handles the screen. |
| MR-3 | Every customisation has an on/off setting. When off, standard behaviour runs. |
| MR-4 | Every message the user sees is translated: `_("")` in Python, `__("")` in JS. |
| MR-5 | No deprecated APIs (`cur_frm`, `$c_obj`, `get_query`, `add_fetch`). |

The standards number these 1–5. MR-1 to MR-5 are the names used in reviews.

Think in this order: **is it correct, is it secure, is it easy to maintain.** The worst bug quietly saves wrong stock or accounting data without any error.

## When you write code

Pick the simplest way to customise (section 5.2): settings only (Custom Field, Property Setter, Workflow, Notification exported as filtered fixtures), then `doc_events`, then `override_doctype_class` (inherit, call `super()`, check that no other app overrides the same DocType), then `override_whitelisted_methods`. Never edit, monkey-patch or copy core code (CUS-11). Copied code stops getting Frappe's fixes.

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

**Whitelisted method (SEC-01, SEC-02, SEC-03, SEC-06, SEC-17).**
- Type-hint every parameter.
- Declare GET or POST.
- Check permission first.
- Read lists with `get_list`.
- Use `ignore_permissions` only for system records, with a comment saying why.

```python
@frappe.whitelist(methods=["POST"])
def update_item_quantities(material_request: str, updated_items: list):
	doc = frappe.get_doc("Material Request", material_request)
	doc.check_permission("write")
	...
```

**Queries (SQL-01, SQL-02, SQL-11, SQL-12).** Use Query Builder for anything beyond a simple ORM call. Never build SQL text with f-strings, `.format()`, `%` or `+`. Never put user input into `Field()` or `DocType()`. A search function for a Link field must have `@frappe.validate_and_sanitize_search_inputs`, because a direct call to the method skips the framework's cleaning.

**Saving data (TX-01 to TX-18).**
- No `frappe.db.commit()` or full rollback in controllers, hooks, whitelisted methods, reports or tests.
- If writes are lost in a GET request, use `methods=["POST"]`, not a commit.
- In scheduler and enqueued jobs, a broad `except Exception` is allowed only with `frappe.db.rollback()` before `frappe.log_error()`.
- Send mail and call other systems after commit (`enqueue_after_commit=True` or `frappe.db.after_commit`).

**Hooks (PY-25 to PY-29, HK-02, HK-05).**
- Checks go in `validate`. Side effects go in `on_submit`/`on_update`.
- In `on_*`/`after_*` hooks, use `self.db_set`. Elsewhere, never use `db_set` or `frappe.db.set_value` for a status or state change (SQL-05).
- A `"*"` doc_event must check the DocType on its first line.
- No queries inside loops in hooks on busy DocTypes.

**Stock and accounting (LED-01 to LED-11).**
- Never write GL Entry, Stock Ledger Entry or Payment Ledger Entry rows directly.
- Use `flt(x, precision)`, never `datetime.now()`, and never hard-code company, account, warehouse or naming series.
- Mapping one document from another re-applies pricing rules unless "Maintain Same Rate" is on.

**JS (JS-01 to JS-16).** A JS `validate` or `before_save` that *sets* field values (for example forcing currency or exchange rate) breaks JS-05 and MR-2 (MUST), not only JS-06 (AVOID). It silently changes saved data for desk users, and documents made by the API, data import or the mobile app skip it. Move it to the Python controller.
- Set filters with `frm.set_query` in `setup`.
- Use `frm`, never `cur_frm`.
- Make one server call for all rows.
- Wrap every message in `__()`.
- Escape user text before it goes into HTML.

Done means `migrate` runs clean, tests pass and pre-commit passes (FMT-08). Run them; don't assume. The author runs them. A reviewer checks the CI result (`gh run list`) and runs `pre-commit run --files <changed files>` when it is installed. If a tool is not installed (ruff, prettier, eslint), say "not run: <tool> not installed" and report formatting issues found by reading, marked as such. Never claim a check passed that you did not run. Write tests with the base class for the version, and test each customisation with its setting on and off (CUS-03, TST-07).

## When you review a pull request or diff

1. **Run the scanner** for mechanical candidates. It is read-only:
   `python3 <skill-dir>/scripts/scan_standards.py apps/<app> --max 20`
   For a pull request, point it at the folders of the changed files instead (any folder works), then keep only the hits in changed lines. App-level checks (hooks.py, `required_apps`) run only when you pass the app root.
   Every hit is a candidate, not a verdict. A commit in a scheduler job can be allowed (TX-15, TX-17), and a whitelisted method may check permission in a helper in another module. Read the code before you report a hit. The scanner can't judge layout, business logic in JS, off switches, copied core code or tests; check those by reading.
2. **Read the diff by area,** using the checklist in section 20 of the reference: layout, hooks, size, logic in JS, old APIs, messages, customisation, hard-coded values, queries, saving data, performance, security, ERPNext, errors, Python habits, schema/patches/fixtures, tests, Git, hooks.py.
3. **For each problem, write a comment that:**
   - names the rule ID and file:line;
   - says what can go wrong and for whom;
   - suggests a fix;
   - says whether the problem is in custom code or standard Frappe/ERPNext behaviour. Don't blame custom code for standard behaviour.

   Never copy passwords or keys into a comment.
4. **Grade each problem with section 21.1:**
   - **Critical:** security hole, wrong stock or accounting data, half-saved documents. Blocks the merge; tell the technical lead the same day (SEC-16).
   - **High:** frequent errors, deadlock risk, very slow saves. Blocks the merge.
   - **Medium:** fix in this PR, or a ticket the reviewer agrees to.
   - **Low:** fix if easy.
   - **Style:** does not block. Style issues block only when they cause a real problem (section 14.2 note).

   The rule level and the severity answer different questions. A **MUST** break blocks the merge whatever its severity (rule 1.2), unless the technical lead approves an exception in writing in the PR. The severity says how urgent and how harmful the problem is, so give both: "SEC-01 (MUST, Medium)".
5. **End with the Appendix A checklist,** ticked or unticked.

Review comment format:

```
SQL-02 at queries.py:48 (MUST, Critical)
What: the browser-supplied `searchfield` is pasted into the SQL text inside backticks.
Risk: any logged-in user can call this whitelisted method directly and read any table.
Fix: add @frappe.validate_and_sanitize_search_inputs, or allow only ("name", "item_name").
Source: custom code (not standard ERPNext).
```

## When you check a whole app against the standards

Use this for compliance reports and audits.

1. Read the project's own rule files first (rule 1.3).
2. Run the scanner with `--json`.
3. Give every rule ID one row: `Rule | Level | Verdict (Pass / Partial / Fail / N/A) | Violations | Examples (up to 3 file:line) | Related findings | Note`. Say how each count was made (scanner, AST, grep, reading).
4. Answer the 12 integration questions (section 12) for each integration. Call them IQ-1 to IQ-12, because the standards number them without IDs.
5. Raise a separate finding only when breaking a rule has a real effect (security, wrong data, performance, or a maintenance trap such as copies that have drifted apart). Pure style stays in the table.
6. Summarise as counts per section plus the list of MUST rules broken.

Watch for clashing IDs. The standards' caching rules PF-01 to PF-04 share names with audit findings that use a PF- prefix. Say which one you mean.

## Frappe behaviours that cause real bugs

Section 19 of the reference lists 20 of them. The ones that most often decide a review:
- `override_doctype_class` replaces, it does not combine: the app installed last wins.
- `override_whitelisted_methods` changes only HTTP calls. Python callers still get the original.
- On submit, the document is marked submitted before `on_submit` runs.
- Saving a submitted document skips `validate`.
- GET requests roll back their writes.
- A job commits its work even after a caught error.
- `frappe.throw` inside `try/except Exception` is swallowed.
- `sendmail(now=True)` commits.
- `db.set_value`/`db_set` skip validation, hooks, permissions and Version history.
- `get_all`, `get_value`, `exists`, `count` and Query Builder skip permissions; `get_list` checks them.
- Fixtures overwrite the live records on every migrate. A Notification switched off on the live site comes back on if the fixture says enabled.
- In recent Frappe versions, `frappe.db.commit()` inside a doc_event handler is a no-op, but it still commits in whitelisted methods and jobs.

## Lessons from real audits

`references/audit-lessons.md` lists real rule breaks found in client apps, each with the rule ID, what went wrong and the fix. Read it when you review overrides, attendance or HR automation, stock entry overrides, `"*"` hooks, proforma or billing logic, fixtures, or AI-assistant apps. Those are where the expensive mistakes were.

## Reference files

- `references/standards-v1.2.md`: the full standards, with all 194 rule IDs:
  - sections 1–21;
  - Appendix A (pull request checklist);
  - Appendix B (glossary);
  - Appendix C (project CLAUDE.md template).
- `references/audit-lessons.md`: real breaks and fixes, by rule.
- `references/core-patch-register.md`: how to contain existing monkey-patches (CUS-09, CUS-11): register, off switches, rebinding and an upgrade fingerprint check.
- `scripts/scan_standards.py`: read-only static scanner (Python AST plus JS patterns) covering about 40 rules that a script can detect.
