# Promantia Frappe / ERPNext Coding Standards, version 1.3 (10 December 2026, draft for review)

Full text of the standards, converted from the PDF original. Owner: Promantia ERPNext team. Applies to all custom Frappe apps, DocEvent overrides, client scripts and Server Scripts that Promantia builds or maintains, on Frappe / ERPNext v15 and v16.

Search this file by rule ID (for example `SEC-06`) or by section number. Rules new or changed in 1.3 carry `NEW` or `CHANGED` after the ID. Version marks: `v15`, `v16`, and `v17 ⚠` for v17-critical rules (section 1.5). The last column of each rule table says who checks the rule (section 1.6).

Status: draft. The v16 notes were checked on 10 December 2026 against the Frappe 16.24.2 and 16.54.0 source and a live v16 site, and compared with Frappe 15.129. The v17 notes are not yet checked on a v17 bench.

Changes in 1.3: version marks for v15 / v16 and v17-critical flags; new Section 20 (version differences) and a "Checked by" column on every rule; v16 changes: `extend_doctype_class` mixins, commits ignored in doc_events handlers, aggregate dicts in `fields`, default sort, typed Single values, `has_permission` return, `/desk` routes, classic print builder and wkhtmltopdf deprecated, test class names; v17: user IDs are not e-mails; lifecycle table with naming, rename, delete and discard; JS helper naming; translation rules (4.3); custom fields in code (5.7); permissions design (9.4) and ten new security rules; `order_by`; `log_error` keywords; patch sections; per-class test rollback and negative permission tests; naming guidelines (15.2); automatic checks (17.2); performance tools and DuckDB for very large reports (8.4); version support and release checklist (18.4, 18.5); repository naming, branch structure and workflow, branch protection, repository checklist and changelog (17.3–17.8); Redis cache rules for settings and other data read often (PF-09 to PF-12), with `frappe.cache()` deprecated in v16.

Changes in 1.2: Query Builder required for queries; when a commit is allowed; mass assignment and GET/POST rules; stricter `ignore_permissions`; monkey-patching banned; `db_set` allowed in a document's own post-save hooks; ERPNext number and date rules; test base class per version; project workflow, Git and AI assistant setup (Section 18).

## Contents
- 1. About this document (1.1–1.6)
- 2. The five main rules
- 3. Python controllers and DocEvents
- 4. JavaScript client scripts (4.3 Translations)
- 5. Customisations (5.7 Custom fields: code or fixtures)
- 6. Database and queries
- 7. Saving data safely (transactions)
- 8. Performance (8.4 Finding slow code)
- 9. Security (9.4 Permissions design)
- 10. ERPNext: stock, accounting and numbers
- 11. Function design and keeping old code working
- 12. Integrations
- 13. Error messages and logging
- 14. Code quality and repeated code
- 15. DocTypes, schema changes and patches (15.2 DocType and field naming)
- 16. Testing
- 17. Formatting, Git, repositories and pull requests (17.2 Automatic checks, 17.3 Repository names, 17.4 Branches, 17.5 Branch workflow, 17.6 Branch protection and reviews, 17.7 New repository checklist, 17.8 Changelog)
- 18. Working on a project (18.4 Version support, 18.5 Release and deployment)
- 19. Frappe behaviours that often cause bugs
- 20. Version differences: v15, v16 and v17
- 21. Review checklist by area
- 22. Writing review comments
- Appendix A. Pull request checklist
- Appendix B. Glossary
- Appendix C. Project CLAUDE.md template

Section numbers moved in 1.3: the review checklist is now section 21 (was 20) and review comments are section 22 (was 21).

## 1. About this document

This document lists the rules we follow when we write and review Frappe and ERPNext code. Developers use it while coding. Reviewers use it to check pull requests.

### 1.1 What it covers

- Custom Frappe apps: DocTypes, controllers, hooks.py, DocEvent overrides, whitelisted APIs, reports, patches and background jobs.
- Client-side code: DocType .js files and Client Scripts.
- Things stored in the database: Server Scripts, Custom Fields, Property Setters, Workflows, Notifications and Print Formats.
- Integrations with other systems, including e-mail.
- How we work on a project: commands, Git, versions, releases and AI coding assistants (Section 18).

### 1.2 Rule levels

| Level | Meaning | In a pull request |
|---|---|---|
| MUST | Always follow. Breaking it causes wrong data, a security hole or code that is hard to maintain. | Blocks the merge. An exception needs written approval from the technical lead in the PR. |
| SHOULD | Follow unless you have a good reason. | Reviewer comments. Fix it, or explain why not. |
| AVOID | A bad pattern. Only allowed in the case named in the rule (for example, a background job). | Explain in the PR why it is needed. |

### 1.3 The project's own rules come first

Some client repositories have their own coding rules (in CLAUDE.md, .pre-commit-config.yaml, pyproject.toml, .eslintrc or .editorconfig). If a project rule differs from this document, follow the project rule. Read those files before you start. For example, one project does not allow helper names that start with `_`, even though this document prefers them.

### 1.4 Rule IDs

Every rule has an ID, such as PY-03 or SEC-07. Use the ID in review comments so the author can look up the rule and the reason behind it. Rules that are new or changed in version 1.3 are marked NEW or CHANGED under their ID.

### 1.5 Frappe versions and the v17 flag

This edition covers Frappe / ERPNext v15 and v16. A rule with no version mark applies to both. Where the two versions behave differently, the rule says what to do on each, and Section 20 lists every difference in one table.

| Mark | Meaning |
|---|---|
| v15 | Behaviour or API of v15 (and older). Only relevant on v15 projects or v15 branches. |
| v16 | Behaviour or API from v16. On v16 projects this is how Frappe works. |
| v17 ⚠ | v17-critical. Code written this way will break on v17. Follow these rules now, on v15 and v16 projects, in every new or changed line, so the upgrade does not break the app. Reviewers treat a v17 finding as a MUST. |

> Write for both versions. If an app supports v15 and v16 from one branch, use the form that works on both (usually Query Builder, Frappe's helper functions, or keyword arguments). If no common form exists, keep one branch per Frappe major version (VER-02).

### 1.6 How each rule is checked

The Checked by column in each rule table says who checks the rule, so reviewers can spend their time on the rules only a person can check.

| Value | Meaning |
|---|---|
| semgrep | Frappe's frappe/semgrep-rules or Promantia's own rules, run in CI on every PR (Section 17.2). Reviewers do not check it by hand. |
| ruff / eslint | The project's linters, run by pre-commit and CI. |
| test | Caught by a required test, for example the negative permission tests (TST-10) or on/off tests (CUS-03). |
| review | Needs a reviewer. The checklist in Section 21 lists these. |

## 2. The five main rules

These apply to every change. Reviewers check them first.

| # | Rule | Why |
|---|---|---|
| 1 | Controller methods first. Write lifecycle methods (Python) and standard events (JS) first, in the order Frappe runs them. Put helper functions after them. | Anyone can see what runs, and in what order, without jumping around the file. |
| 2 | Business logic goes in Python, not JavaScript. JS only handles the screen: showing or hiding fields, filters, buttons and calling server methods. | Documents created through the API, data import or integrations never run JS. A rule that lives only in JS does not protect anything. |
| 3 | Every customisation can be switched off. Each override and notification has an on/off setting. When it is off, the system works like standard Frappe/ERPNext. | Users can turn off a broken customisation without a new release, and upgrades stay safe. |
| 4 | Translate every message the user sees: `_("")` in Python, `__("")` in JS, following the rules in 4.3. | Works on sites in other languages, and messages stay consistent. |
| 5 | Do not use old (deprecated) APIs: no `cur_frm`, `$c_obj()`, `get_query` (use `set_query`) or `add_fetch`, and none of the APIs deprecated in v16 (Section 20). Use only APIs that exist in the project's Frappe version, and follow every v17 ⚠ rule. | Old APIs break after upgrades. APIs from a newer version fail on the client's site. |

When reviewing, think in this order: is it correct, is it secure, is it easy to maintain. The worst bug is one that quietly saves wrong stock or accounting data without any error. Be extra careful with accounting, stock and tax code.

## 3. Python controllers and DocEvents

### 3.1 How to lay out a DocType class

| ID | Level | Rule | Checked by |
|---|---|---|---|
| PY-01 | MUST | Write controller (lifecycle) methods first, in the order Frappe runs them (see 3.2), under `# --- Controller Methods ---`. No helper goes above them. | review |
| PY-02 | MUST | Put helpers after the controller methods. Group them by the controller that calls them, under `# --- <Controller> Utils ---`. | review |
| PY-03 | MUST | Put `@frappe.whitelist()` methods at the end, under `# --- Whitelisted Methods ---`. | review |
| PY-04 | SHOULD | Start helper names with `_` when only this class uses them. Leave out the `_` when JS, other modules or a whitelisted method call them. | review |
| PY-05 | SHOULD | Keep controller methods short. They should mostly call well-named helpers. | review |
| PY-06 | MUST | A function that calls another function sits above it, so the file reads from top to bottom. | review |

```python
class PurchaseOrderAmendment(Document):
    # --- Controller Methods ---
    def before_validate(self):
        self._set_purchase_order_doc()
        self._update_total()

    def validate(self):
        self._prepare_changes()
        self._apply_changes_to_purchase_order()

    # --- Before Validate Utils ---
    def _set_purchase_order_doc(self):
        self.purchase_order_doc = frappe.get_doc(PURCHASE_ORDER, self.purchase_order)

    def _update_total(self):
        self.total = sum(flt(item.rate) * flt(item.qty) for item in self.items)

    # --- Validate Utils ---
    def _prepare_changes(self): ...
    def _apply_changes_to_purchase_order(self): ...

    # --- Whitelisted Methods ---
    @frappe.whitelist(methods=["GET"])
    def get_purchase_order_details(self):
        self.check_permission("read")
        return frappe.get_doc(PURCHASE_ORDER, self.purchase_order)
```

### 3.2 The order Frappe runs controller methods

| Action | Before saving to the database | After saving to the database |
|---|---|---|
| New document (first save) | before_insert → before_naming → autoname → before_validate → validate → before_save | after_insert → on_update → on_change |
| Save an existing document | before_validate → validate → before_save | on_update → on_change |
| Submit | before_validate → validate → before_submit | on_update → on_submit → on_change |
| Cancel | before_cancel | on_cancel → on_change |
| Update after submit | before_update_after_submit | on_update_after_submit → on_change |
| Discard (draft only) NEW | before_discard | on_discard |
| Rename NEW | before_rename(old, new, merge) | after_rename(old, new, merge) |
| Delete NEW | on_trash | after_delete |

> Watch out: On submit, the document is already marked as submitted before `on_submit` runs. If your `on_submit` code catches an error and carries on, the document stays submitted with only part of its work done. Saving a submitted document does not run `validate`. Bulk deletes with `frappe.db.delete` or Query Builder skip `on_trash` and `after_delete` (SQL-13). Discard exists only in Frappe versions that support it; check the project's version.

### 3.3 What to do in each hook

| ID | Level | Rule | Checked by |
|---|---|---|---|
| PY-25 | MUST | Checks go in `validate`. Side effects (creating other documents, sending messages) go in `on_submit` / `on_update`. | review |
| PY-26 | MUST | In `validate` and `before_*` hooks, just set `self.field = value`; Frappe saves it. In `on_*` and `after_*` hooks, the row is already saved, so use `self.db_set("field", value)`. | review |
| PY-27 | MUST | Never call `doc.save()` on the same document inside its own hooks. It runs all the hooks again. | review |
| PY-28 | MUST | Use the doc passed into the hook. Don't load the same document again from the database. | review |
| PY-29 | MUST | Keep `validate` light: no database calls inside loops there. | review |
| PY-35 NEW | MUST | Set the document name only in `before_naming` / `autoname`. `self.name` is not set yet in `before_insert`. Naming series and prefixes come from settings (CUS-06). | review |
| PY-36 NEW | MUST | Use `on_trash` to block a delete (`frappe.throw`) or clean up linked custom records. Use `after_delete` only for side effects such as logs or queued notifications; the row is gone, so don't load it again. | review |
| PY-37 NEW | MUST | Frappe updates Link fields when a document is renamed, but not names kept in Data fields, JSON or other systems. Fix those in `after_rename`. | review |
| PY-38 NEW | MUST | Discard sets a draft to cancelled without running cancel logic. If a draft created something (a reservation, a linked record), undo it in `on_discard`; don't rely on `on_cancel`. | review |

### 3.4 DocEvent files (hooks on standard DocTypes)

| ID | Level | Rule | Checked by |
|---|---|---|---|
| PY-07 CHANGED | MUST | Name each handler after its event (`validate`, `on_submit`, `before_save` …) and use `def <event>(doc, method=None):`. Rename events have extra arguments: `def after_rename(doc, method, old, new, merge):`. | review |
| PY-08 | MUST | Lay out the file as: `# --- Imports ---`, `# --- Controllers ---` (events in run order), `# --- <Event> Helpers ---`, `# --- Whitelisted Methods ---`. | review |
| PY-09 | SHOULD | Use one file per standard DocType, in a folder such as `overrides/` or `doc_events/`, and register it in hooks.py. | review |

```python
# --- Imports ---
import frappe
from frappe import _

# --- Controllers ---
def validate(doc, method=None):
    validate_budget_not_exceeded(doc)

def on_submit(doc, method=None):
    notify_insufficient_stock(doc)

# --- On Submit Helpers ---
def notify_insufficient_stock(doc):
    if not is_notification_enabled("insufficient_stock"):
        return
    ...

# --- Whitelisted Methods ---
@frappe.whitelist(methods=["POST"])
def update_item_quantities(material_request: str, updated_items: list): ...
```

### 3.5 Functions and good Python habits

| ID | Level | Rule | Checked by |
|---|---|---|---|
| PY-10 | SHOULD | A function does one job. If it is longer than about 10 lines or has many indent levels, split it. Over 50 lines needs a reason. Over 100 lines must be split. | ruff |
| PY-11 | SHOULD | Keep files under about 300 lines. Split by purpose. Files over 1,000 lines must be split. | review |
| PY-12 | MUST | Do not nest more than 4 levels deep. Return early instead of stacking if / else blocks. | ruff |
| PY-13 | SHOULD | Put long and / or conditions on separate lines. Use variable names that say what they mean. | review |
| PY-14 | MUST | Never use a list or dict as a default argument (`def f(x=[])`). Use None and create it inside. | ruff |
| PY-15 | MUST | Do not add or remove items from a list or dict while looping over it. Loop over a copy instead. | review |
| PY-16 | MUST | No `global` and no changeable data stored at module or class level. It is shared by every request. | review |
| PY-17 | SHOULD | Add type hints to public and whitelisted functions. No `import *`. Remove unused imports, functions, classes and unreachable code. | ruff |
| PY-18 | SHOULD | Prefer functions that return a value over functions that change what you pass in. If a function changes its input, its name should say so. | review |
| PY-19 | SHOULD | Write simple code. A plain 4-line loop is better than a clever one-liner. Don't create a shared helper until you need the same code in at least two places. | review |
| PY-20 CHANGED | MUST | Convert values before comparing them (`cint`, `flt`, `getdate`). Comparing a string with a date or number silently gives the wrong answer. Example: **v16** `frappe.db.get_value` on a Single DocType returns typed values (a Check gives `1`, not `"1"`), so `== "1"` quietly stops matching. Use `cint(...)`, or read settings with `frappe.get_cached_doc(...)`; both work on v15 and v16. | semgrep |
| PY-21 | MUST | Never assume a database read found something. Check for None or empty before using the result. | review |
| PY-30 | SHOULD | A function takes at most about 5 parameters. Add new ones at the end as keyword arguments with a None default. | ruff |
| PY-31 | MUST | Don't use built-in names as variable names (`list`, `filter`, `type`, `id`, …). | ruff |
| PY-32 | SHOULD | Build long strings with `"".join()` or a list, not `+=` inside a loop. | review |
| PY-33 | MUST | DocType names in Title Case (`Delivery Handover`); field names in snake_case (`delivery_date`). More naming guidance in 15.2. | review |
| PY-34 NEW | MUST | **v17 ⚠** Treat `frappe.session.user`, `owner` and `modified_by` as user IDs, never as e-mail addresses. Use `get_email_address(user)` (available from v15) when you need an e-mail, and `frappe.utils.get_fullname(user)` for display. From v17, new users get a random ID instead of their e-mail. | review |

### 3.6 Comments

| ID | Level | Rule | Checked by |
|---|---|---|---|
| PY-22 | SHOULD | Comments explain why, not what. Keep them short. Don't describe code that is already clear. | review |
| PY-23 | MUST | Don't leave commented-out code. Git already keeps the history. | ruff |
| PY-24 | SHOULD | Keep docstrings short. Use type hints instead of describing types in words. | review |

## 4. JavaScript client scripts

### 4.1 How to lay out a form script

| ID | Level | Rule | Checked by |
|---|---|---|---|
| JS-01 | MUST | Order: constants, then `frappe.ui.form.on("DocType", {…})` with `// --- Standard Events ---`, `// --- Field Change Events ---`, `// --- Helper Functions ---`, then child table events. | review |
| JS-02 | MUST | Standard events in run order: setup → onload → onload_post_render → refresh. | review |
| JS-03 CHANGED | MUST | Put helpers inside the parent form's `frm.events` and call them with `frm.events.helper(frm, …)`, also from child table events. `frm.events` is shared by every app that adds code to the form and keeps only the last function with a given name (see JS-17, JS-18). | review |
| JS-04 | MUST | Use the `frm` parameter. Never use `cur_frm`. | semgrep |
| JS-17 NEW | MUST | Never give a helper the name of a field or a standard event. Every key in the object runs as an event handler, so a helper called `customer` also runs (with only `frm`) whenever the customer field changes. | review |
| JS-18 NEW | MUST | In `doctype_js` for standard or other apps' DocTypes, check each helper name against the standard Frappe/ERPNext and other apps' scripts for that DocType. Prefix it with the app name (`myapp_update_buttons`) only when a helper or event with the same name already exists there, so it cannot replace, or be replaced by, that one. A name that exists nowhere else keeps its plain, descriptive form: do not prefix by default. | review |

```javascript
const CHECKLIST_TABLES = ["check_list_contracts", "check_list_scope"];

frappe.ui.form.on("Delivery Handover", {
    // --- Standard Events ---
    setup(frm) {
        frm.set_query("customer", () => ({ filters: { disabled: 0 } }));
    },
    refresh(frm) {
        frm.events.update_buttons(frm);
    },

    // --- Field Change Events ---
    po_available(frm) {
        frm.events.update_work_type(frm, true);
    },

    // --- Helper Functions ---
    update_buttons(frm) { ... },
    update_work_type(frm, set_value) { ... },
});

// --- Child Table Events ---
frappe.ui.form.on("Milestone Item", {
    end_date(frm, cdt, cdn) { frm.events.update_duration(frm, cdt, cdn); },
});

// In doctype_js for a standard DocType: prefix a helper only when ERPNext already has one with that name (JS-18)
frappe.ui.form.on("Sales Invoice", {
    refresh(frm) { frm.events.myapp_update_buttons(frm); },
    myapp_update_buttons(frm) { ... },
});
```

### 4.2 What JS may and may not do

| ID | Level | Rule | Checked by |
|---|---|---|---|
| JS-05 | MUST | No business logic in JS: no calculations that save values, no validations, no tax or rate logic. Call a server method instead. | review |
| JS-06 | AVOID | `validate` and `before_save` events in JS. Put the check in the Python controller. | review |
| JS-07 | MUST | If a rule protects data, it must also be checked on the server. A JS check alone is not enough. The same goes for `read_only` and `hidden` (SEC-20). | review |
| JS-08 | MUST | Set link filters with `frm.set_query` inside `setup`. Do not use `get_query`. | semgrep |
| JS-09 | MUST | When you set default values in `onload`, check `frm.is_new()` first. `onload` also runs after a reload and would overwrite saved values. | review |
| JS-10 | SHOULD | Use `async` / `await` for server calls instead of nested callbacks. Never use `async: false`. | semgrep |
| JS-11 | MUST | Do not call the server once per row (`frappe.call` or `frappe.db.get_value` inside `forEach`). Fetch the data for all rows in one call. | review |
| JS-12 | SHOULD | Call `frm.refresh_field` once after a loop, not inside it. | review |
| JS-13 | SHOULD | Use `set_df_property` to hide fields or make them read-only, mandatory or change options. Keep each field handler to one job. | review |
| JS-14 | MUST | Wrap every message in `__()`, with placeholders: `__("Cannot delete Milestone {0}", [no])`. Follow 4.3. | semgrep |
| JS-15 | MUST | Never put user-typed text straight into the page HTML. Escape it first, to prevent script injection (XSS). Don't "fix" it by stripping characters. This includes messages (SEC-21). | review |
| JS-16 | MUST | Call a document's own method with `frm.call("method")`. Use `frappe.call` with a dotted path only for module-level functions. Every call must point to a real whitelisted method. | review |
| JS-19 NEW | MUST | Never build Desk URLs by hand (`"/app/" + doctype`), in JS, e-mail templates, Notifications, print formats or integration payloads. **v16** Desk routes move from `/app` to `/desk`. Old `/app/...` links still redirect, but don't rely on that. Use `frappe.set_route(...)` / `frappe.utils.get_form_link(...)` in JS and `frappe.utils.get_url_to_form(...)` / `get_url_to_list(...)` in Python; they return the right route on both versions. | review |

### 4.3 Translations

These rules apply to `_()` in Python and Jinja and `__()` in JS. A message that breaks them shows up in English on every site, because the translation is looked up by the exact source text.

| ID | Level | Rule | Checked by |
|---|---|---|---|
| TR-01 NEW | MUST | Use placeholders and fill them outside the translation call: `_("Invoice {0} is overdue").format(name)` / `__("Invoice {0} is overdue", [name])`. Never put an f-string, template literal, `+`, `%` or `.format()` inside `_()` / `__()`. | semgrep |
| TR-02 NEW | MUST | Translate whole sentences. Don't build a message from translated pieces; word order differs between languages. | review |
| TR-03 NEW | MUST | Never compare translated text in logic (`if doc.status == _("Approved")`). Compare the stored, untranslated value, and translate only for display. | review |

```python
# Wrong: looks up "Invoice SINV-0001 is overdue", which no translation file has
frappe.throw(_(f"Invoice {doc.name} is overdue"))

# Wrong: translators get fragments they cannot reorder
msg = _("Row") + f" {idx}: " + _("Qty cannot be more than") + f" {max_qty}"

# Right
frappe.throw(_("Row {0}: Qty cannot be more than {1}").format(idx, max_qty))
```

## 5. Customisations

### 5.1 Every customisation must have an off switch

| ID | Level | Rule | Checked by |
|---|---|---|---|
| CUS-01 | MUST | Every override, every hook that changes standard behaviour, and every custom notification has an on/off setting, in a client Settings DocType or an existing settings page. | review |
| CUS-02 | MUST | When the setting is off or missing, the code stops early and standard behaviour runs. | review |
| CUS-03 | MUST | Test each customisation twice: with the setting on, and with it off. | test |
| CUS-04 | SHOULD | Where it makes sense, allow the setting per company instead of for the whole site. | review |
| CUS-05 | MUST | List every override in one place (for example CUSTOMIZATIONS.md): what it changes, why, which setting controls it, and what happens when it is off. | review |
| CUS-06 | MUST | Do not write company, warehouse, account, naming series, role, user names or email addresses in code. Read them from settings. | review |

```python
def validate(doc, method=None):
    settings = frappe.get_cached_doc("Client XYZ Settings")
    if not settings.enable_custom_validation:
        return  # standard behaviour
    run_custom_validation(doc)
```

### 5.2 Which way to customise

Use the simplest option that works. The list goes from best to worst. Never edit, monkey-patch or copy Frappe/ERPNext core files.

| Option | Use it when | Rules |
|---|---|---|
| Settings only (Custom Field, Property Setter, Workflow, Notification) | No code is needed. | Ship them as described in 5.6 and 5.7, so they are in Git. |
| doc_events hook | You want to add steps when a standard document is saved, submitted or cancelled. | Best choice when code is needed. |
| extend_doctype_class **v16** NEW | You must change a standard controller method, on v16. | Add a mixin class (5.3, CUS-12). Mixins from all apps are combined, so another app's changes are kept. First choice on v16. |
| override_doctype_class | You must change a standard controller method, on v15 (or on v16 when a mixin is not possible). Use sparingly. | Inherit the class that is actually in use and call `super()`. Never replace a whole core controller. **v16** The class must inherit from the original, or Frappe rejects it. Check if another app already overrides the same DocType (CUS-07). |
| override_whitelisted_methods | You must change a standard API endpoint. | Keep it small and fall back to the original. |
| Editing, monkey-patching or copying core code | Never. | Copied code stops getting Frappe's bug fixes, and patches break silently on upgrade. |

### 5.3 Override mistakes that have caused real bugs

| ID | Level | Rule | Checked by |
|---|---|---|---|
| CUS-07 CHANGED | MUST | `override_doctype_class` replaces, it does not combine. If two apps override the same DocType, only the app installed last wins. Example: a custom Payment Entry class silently removed the HRMS one. On v15, always extend the class that is actually in use. On v16, use `extend_doctype_class` instead, which keeps every app's changes. | review |
| CUS-08 | MUST | `override_whitelisted_methods` only changes API calls from the browser. Python code that calls the original function still gets the original. | review |
| CUS-09 | MUST | When working on an existing app, check for monkey-patches already there (in each app's `__init__.py` and files loaded by hooks.py) before you say "this uses standard code". Plan to remove them. | review |
| CUS-10 | MUST | If one custom app imports another, list it in `required_apps`. | review |
| CUS-11 | MUST | Never edit, monkey-patch or copy core files. Use doc_events, `extend_doctype_class` (v16), `override_doctype_class` (sparingly), Custom Fields, Property Setters and fixtures. | semgrep |
| CUS-12 NEW | MUST | **v16** Mixins for `extend_doctype_class`: (1) a mixin is a plain class with no base class; Frappe puts it in front of the standard controller at runtime; (2) always call `super()` in overridden lifecycle methods, but only for methods that exist further down, or guard with `getattr(super(), "name", None)`; (3) keep the off switch, returning early after `super()`; (4) don't assume your mixin runs first or last; (5) prefix the mixin's own helper methods with the app name, since all mixins share one class. | review |

```python
# hooks.py (v16)
extend_doctype_class = {
    "Payment Entry": ["my_app.overrides.payment_entry.PaymentEntryMixin"],
}

# my_app/overrides/payment_entry.py
class PaymentEntryMixin:  # plain class: Frappe adds the standard controller
    def validate(self):
        super().validate()  # standard validate and other apps' mixins
        if not is_enabled("custom_payment_validation"):
            return
        self.myapp_check_custom_rules()

    def myapp_check_custom_rules(self): ...
```

> Editor support for mixins: linters don't know what `self` is in a plain class. If that matters, use `if TYPE_CHECKING:` to give the mixin the real controller as a base for type checkers only; it changes nothing at runtime.

### 5.4 hooks.py

| ID | Level | Rule | Checked by |
|---|---|---|---|
| HK-01 | MUST | No duplicate keys in `scheduler_events` (or any other dictionary). The second one silently replaces the first, and that job never runs. | semgrep |
| HK-02 | MUST | Avoid `"*"` doc_events: they run for every DocType, including GL Entry and Stock Ledger Entry. If you must use one, check the DocType on the first line and return early. | review |
| HK-03 | SHOULD | Keep entries grouped, with a short comment naming the setting that controls each override. Put hook code in its own files (`overrides/`, `tasks.py`). | review |
| HK-04 | SHOULD | Load form code with `doctype_js`, not `app_include_js`, so it only loads where needed. | review |
| HK-05 | MUST | Hooks on busy core DocTypes (Sales Invoice, Stock Entry, GL/Stock Ledger Entry, `"*"`) run on every save. Keep them light, with no queries in loops. Move heavy work to `frappe.enqueue`. | review |
| HK-06 NEW | MUST | Every `has_permission` hook ends with an explicit `return True` or `return False`. **v15** `None` meant "no objection"; **v16** `None` denies access, so a hook that only returns `False` locks every other user out. | test |

```python
def has_permission(doc, ptype, user):
    if doc.owner != user and not is_manager(user):
        return False
    return True  # required on v16; harmless on v15
```

### 5.5 Notifications

| ID | Level | Rule | Checked by |
|---|---|---|---|
| NT-01 | MUST | Use the standard Notification DocType when you can. It already has an on/off switch. | review |
| NT-02 | MUST | A notification written in code has its own on/off setting with a clear label. Turning it off stops it completely. | review |
| NT-03 | MUST | Get recipients from roles, document fields or settings. Never type e-mail addresses into code, and never send to an address that an API caller gives you. Never use `owner` or `session.user` as an address (NT-05). | review |
| NT-04 CHANGED | MUST | Let e-mails go through the queue. `frappe.sendmail(..., now=True)` inside a hook sends the mail before the save finishes, so it goes out even if the save later fails. **v15** It also saves (commits) everything done so far. | semgrep |
| NT-05 NEW | MUST | **v17 ⚠** Turn a user into an address with `get_email_address(user)`, not by using the user ID (PY-34). | review |

### 5.6 Customisations stored in the database

| ID | Level | Rule | Checked by |
|---|---|---|---|
| DB-01 CHANGED | MUST | Export Server Scripts, Client Scripts, Workflows, Notifications and Reports that a feature needs into the app (fixtures), so they are in Git. Custom Fields and Property Setters follow 5.7. | review |
| DB-06 | MUST | Always filter fixtures by module or name. Never export all Custom Fields or all Property Setters: you would ship other apps' and the client's changes too. | review |
| DB-02 | MUST | An API Server Script can be called by any logged-in user, including portal users. It must check the user's role (`frappe.only_for`) before doing anything. | review |
| DB-03 | MUST | No passwords or lists of people written inside Server Scripts. | review |
| DB-04 | MUST | Disable or delete one-time clean-up scripts after they have run. | review |
| DB-05 | SHOULD | If a Server Script grows beyond a few lines, move it into the app, where it can be reviewed and tested. | review |

### 5.7 Custom fields: code or fixtures

Fixtures are imported again on every `migrate`. Anything the client changed in Customize Form on a shipped Custom Field or Property Setter (a label, a default, hidden or mandatory) is overwritten on the next deploy. ERPNext and India Compliance therefore create their custom fields in code.

| ID | Level | Rule | Checked by |
|---|---|---|---|
| CF-01 NEW | MUST | Custom fields that the app's code depends on are created in code with `create_custom_fields()`, called from `after_install` and from a patch for every change. Not as fixtures. | review |
| CF-02 NEW | MUST | Don't ship Property Setters for things the client is expected to adjust (labels, hidden, mandatory, defaults, option order). If a starting value is needed, set it once in `after_install` or a patch. | review |
| CF-03 NEW | MUST | Use fixtures only for records the client should not change (your own Roles, Workflows, specific Property Setters you own), filtered by name (DB-06). | review |
| CF-04 NEW | MUST | Removing a field from fixtures or from the field list does not delete it from sites. Delete it with a patch. | review |
| CF-05 NEW | SHOULD | Keep the field definitions in one module (for example `setup/custom_fields.py`) used by both `after_install` and patches. Prefix field names on standard DocTypes with the app name. | review |

```python
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

CUSTOM_FIELDS = {
    "Sales Invoice": [
        {"fieldname": "myapp_approval_status", "label": "Approval Status",
         "fieldtype": "Select", "options": "\nPending\nApproved",
         "insert_after": "customer", "read_only": 1},
    ],
}

def after_install():
    create_custom_fields(CUSTOM_FIELDS, update=True)
```

## 6. Database and queries

### 6.1 Which function to use

| You need | Use |
|---|---|
| One full document with its tables | `frappe.get_doc` |
| One or a few fields | `frappe.db.get_value` (`get_cached_value` for masters that rarely change). Pass `order_by` if more than one row can match (SQL-14). |
| A value from a Single DocType (settings) | `frappe.get_cached_doc(...)` or `frappe.db.get_single_value`, converted with `cint` / `flt` (PY-20) |
| Check if a record exists / count records | `frappe.db.exists` / `frappe.db.count` |
| A list in a user-facing API or report | `frappe.get_list` (checks permissions) |
| A list in server-side logic only | `frappe.get_all` (no permission check) |
| Anything more: joins, totals, OR conditions, sub-queries, updates, deletes | `frappe.qb` (Query Builder): `frappe.qb.get_query(...)` where the project's Frappe version has it, otherwise `frappe.qb.DocType(...)` |
| Update a field after the document is saved | `self.db_set` in the document's own post-save hooks (see SQL-05) |
| Delete one document | `frappe.delete_doc`, not `get_doc().delete()` |

### 6.2 Always use Query Builder

| ID | Level | Rule | Checked by |
|---|---|---|---|
| SQL-01 | MUST | Every query beyond a simple ORM call goes through `frappe.qb`. No new `frappe.db.sql`, unless Query Builder truly cannot express it (for example a CTE). Then use `%s` parameters and add a comment explaining why. | review |
| SQL-02 | MUST | Never build SQL with f-strings, `.format()`, `%` or `+`. That allows SQL injection. | semgrep |
| SQL-11 | MUST | Use functions from `frappe.query_builder.functions` (`Sum`, `Count`, `IfNull`, `Coalesce`) and `Case` from `frappe.query_builder`, not SQL text. No raw strings in `.where()`, and never put user input into `Field()` or `DocType()`. | review |
| SQL-15 NEW | MUST | No SQL text in the `fields` of `get_all` / `get_list`. **v16** They are built on Query Builder, so `"sum(qty) as total"` is rejected ("SQL functions are not allowed as strings in SELECT"); the v16 form is `{"SUM": "qty", "as": "total"}`. **v15** The dict form does not exist. For code that must run on both, write aggregates with `frappe.qb`. | semgrep |
| SQL-04 | SHOULD | If you are already changing lines with raw SQL, convert them to Query Builder. Don't rewrite untouched code in the same PR. | review |
| SQL-03 | MUST | In script reports, filters come from the user. Never paste them into SQL text. Reports must also apply permissions (SEC-22). | review |
| SQL-12 | MUST | Query Builder, `get_all`, `get_value`, `exists` and `count` all skip permissions. In user-facing APIs and reports, check permission first and read lists with `get_list`. | review |

```python
from frappe.query_builder.functions import Sum

si = frappe.qb.DocType("Sales Invoice")
rows = (
    frappe.qb.from_(si)
    .select(si.customer, Sum(si.grand_total).as_("total"))
    .where((si.docstatus == 1) & (si.company == company))
    .groupby(si.customer)
    .orderby(si.customer)
).run(as_dict=True)  # works on v15 and v16

# v16 only: aggregate in get_all fields
frappe.get_all("Stock Ledger Entry", fields=["item_code", {"SUM": "actual_qty", "as": "total"}],
               group_by="item_code", order_by="item_code")
```

### 6.3 Other database rules

| ID | Level | Rule | Checked by |
|---|---|---|---|
| SQL-05 | MUST | `frappe.db.set_value` and `db_set` skip validation and hooks. Use `self.db_set()` only inside the document's own `on_*` / `after_*` hooks. Anywhere else, never use them for a status or state change: load the document and save it. | review |
| SQL-06 | MUST | Never pass a name or filter that could be None or empty to `set_value` or `db.delete`. It changes or deletes every row, and `get_value` returns an arbitrary row. Note: `["in", [""]]` also matches empty (NULL) values. | review |
| SQL-13 | MUST | Bulk delete with Query Builder or `frappe.db.delete` only when the DocType has no `on_trash` / `after_delete` hooks, child tables or links to clean up. Bulk delete skips all of them. | review |
| SQL-07 | MUST | Add indexes in code (`search_index` or a patch), never by hand on the server. Every column you filter on in a big table needs one. | review |
| SQL-08 | MUST | Let the database do totals and counts (Query Builder `Sum`, `Count`). Don't fetch all rows to add them up in Python. Never use `len(frappe.get_all(...))` to count. | review |
| SQL-09 | MUST | In user requests, always limit queries: no `limit=0`, no `fields=["*"]`. Add a date range for tables that keep growing. | review |
| SQL-10 | SHOULD | Replace `get_value(a) or get_value(b)` with one query where possible. | review |
| SQL-14 NEW | MUST | When the result depends on order (`get_value` with filters that can match several rows, `limit`, "latest" or "first" lookups, ordered lists), always pass `order_by`. Don't rely on the default sort. It is the DocType's own sort field, and when the DocType sets none: **v15** `modified desc`, **v16** `creation desc`. This applies to `get_all`, `get_list`, `get_value` and `qb.get_query`. | review |

## 7. Saving data safely (transactions)

### 7.1 When Frappe saves (commits) your changes

| Where the code runs | What happens |
|---|---|
| POST / PUT request | Saved if it finishes. Undone if an error is raised. |
| GET request | Undone at the end. Any writes in a GET request are lost. |
| Background or scheduled job | Saved if it finishes. If you catch an error and carry on, half-done work is saved. |
| Patch | Saved after it finishes. |
| Test CHANGED | Undone at the end of each test class, not after each test. Tests in the same class see each other's data (TST-03). |
| Document hooks **v16** NEW | Inside a `doc_events` handler, Frappe ignores `frappe.db.commit()` and `frappe.db.rollback()` and only issues a Python warning; it does not raise an error. Controller methods and `extend_doctype_class` mixins are not covered. On v15 nothing stops it. |
| `frappe.db.after_commit` | Runs only after the save succeeds. Good place for e-mails and API calls. |

### 7.2 Don't commit or roll back yourself

A commit in the middle of the work makes everything before it permanent. If a later step fails, you are left with half-saved data, for example a voucher without its GL entries.

| ID | Level | Rule | Checked by |
|---|---|---|---|
| TX-01 CHANGED | MUST | Don't call `frappe.db.commit()` or a full `frappe.db.rollback()` in controllers, doc_events, `validate` / `on_submit` hooks, whitelisted methods, reports or tests (it breaks the test rollback). Frappe commits and rolls back for you. **v16** Inside a `doc_events` handler Frappe ignores the commit and only issues a warning, so the code silently does not do what it says. Controller methods, mixins, whitelisted methods, reports, tests and all of v15 are not protected, so reviewers and semgrep still check it. | semgrep |
| TX-11 | MUST | Writes lost in a GET request? Use `@frappe.whitelist(methods=["POST"])`, not a commit. | review |
| TX-12 | MUST | A background job needs data written in this request? Use `frappe.enqueue(..., enqueue_after_commit=True)`, not a commit. | review |
| TX-13 | MUST | Need to undo only part of the work? Use `frappe.db.savepoint()` and `frappe.db.rollback(save_point=...)`, not a full rollback. | review |
| TX-02 | MUST | No bare `except:`, no `except: pass`, and no broad `except Exception` outside the entry points in 7.3. Catch specific errors and log them. | ruff |
| TX-14 | MUST | Don't put `frappe.throw` inside a `try` / `except Exception`. The except swallows the error and the save carries on. | review |
| TX-03 | MUST | No calls to other systems and no instant e-mails while a document is being saved. Use `frappe.enqueue(..., enqueue_after_commit=True)` or `frappe.db.after_commit`. | review |
| TX-04 | MUST | Never submit a document with its checks skipped. A submitted document with no stock or accounting entries is a serious bug. | review |

### 7.3 When a commit is allowed

Only in background jobs, patches and the entry points below. Always add a comment saying why.

| ID | Level | Rule | Checked by |
|---|---|---|---|
| TX-15 | MUST | Big batch work: commit every N records, so one failure doesn't lose everything and locks stay short. Wrap each batch in `try` / `except`: on failure `rollback()`, then `frappe.log_error()`, then continue or stop on purpose. | review |
| TX-16 | MUST | External calls that move money or can't be undone (bank payments, e-invoice, GST): run them in a background job. Commit an "initiated" state first and check it before sending, so a retry can never send twice. | review |
| TX-17 | MUST | Scheduler and enqueued jobs: these are the only place for a broad `except Exception`. Call `frappe.db.rollback()` first (a caught error is not rolled back automatically, so the partial work would be saved), then `frappe.log_error()`. | review |
| TX-18 | MUST | `after_install` / `after_migrate`: catch the error, add context to the message, and raise it again, so install or migrate fails loudly. | review |

### 7.4 Locking and duplicates

| ID | Level | Rule | Checked by |
|---|---|---|---|
| TX-05 | MUST | "Check if it exists, then insert" is not safe: two users can both insert. Use a unique index in the database. | review |
| TX-06 | MUST | When you read a value, change it and write it back, lock it first (`for_update=True`) or update it in one statement (`x = x + 1`). Never make IDs with `MAX()+1`. | review |
| TX-07 | MUST | A locking query must filter on an indexed column. Otherwise it locks the whole table. | review |
| TX-08 | SHOULD | Lock records in the same order everywhere (for example parent before child). Different orders cause deadlocks. | review |
| TX-09 | MUST | Do not change another document's table with raw queries. Use that document's own functions. | review |

### 7.5 Background and scheduled jobs

| ID | Level | Rule | Checked by |
|---|---|---|---|
| BG-01 | MUST | Move any work that may take more than a few seconds to `frappe.enqueue(..., queue="long")` or `frappe.enqueue_doc`. The short and default queues stop a job after 300 seconds; long allows 1,500. | review |
| BG-02 | MUST | Make batches small enough to finish well before the time limit. A job that runs out of time is stopped halfway. | review |
| BG-03 | MUST | Running a job or API call twice with the same data must not create duplicates. Store the external reference with a unique index and check it. | review |
| BG-04 | SHOULD | Pass the data a job needs as arguments. | review |

> Note: Stock balances (Bin), stock ledger, GL entries and naming series are busy tables in standard ERPNext. Don't add extra load to them, for example by saving Bins inside a loop. Warehouse, Account and Cost Center are tree DocTypes. A record placed under the wrong parent (for example another company's) can make every posting slow and has caused deadlocks in production.

## 8. Performance

### 8.1 Speed targets

| Request | Target |
|---|---|
| Common reads (open a form, list, link search) | under 0.1 second |
| Other reads | under 1 second |
| Most saves and submits | under 5 seconds |
| Anything the user waits for | never more than 10 seconds. Use a background job instead |

Write hooks so they still work fast on documents with 500 to 1,000 rows. In user requests, never call the database inside a loop: fetch everything with one query, for example with `["in", names]`. Background jobs may loop, but in batches.

### 8.2 Slow code patterns to avoid (P1–P15)

These are fine in a background job with a known, small amount of data. In a user request or a save/submit hook, fix them.

| ID | Pattern | Example | Fix |
|---|---|---|---|
| P1 | Database call inside a loop | `get_doc`, `get_value`, `set_value`, `get_all`, `sql`, `exists` inside a for loop | One query with `["in", names]`, then look up in a dict |
| P2 | Loop inside a loop | Looping over items, and for each item looping over all rows again | Put one side in a dict first |
| P3 | Searching a list inside a loop | `x in some_list`, `list.index()`, `next(r for r in rows if …)` for every row | Build a dict or set once |
| P4 | Saving inside a loop | `.save()`, `.insert()`, `db.set_value`, `db_set` for every row | One bulk update |
| P5 | Loading a full document for one field | `frappe.get_doc(...).field` | `frappe.db.get_value` / `get_cached_value` |
| P6 | Loading the same document many times | `get_doc` of the same record in several helpers, or reloading the doc a hook already received | Load once and pass it on |
| P7 | Adding up in Python | Fetch rows, then `sum()` / `len()` | Query Builder `Sum` / `Count` |
| P8 | Query with no limit | No filters, `limit=0`, `fields=["*"]` | Add filters, a limit and named fields |
| P9 | Two queries where one will do | `get_value(a) or get_value(b)` | One query with OR |
| P10 | Slow check first | Database call before a quick check in the same if | Put the quick check first |
| P11 | Changing a list while looping; list as default argument | `for x in lst: lst.remove(…)`; `def f(x=[])` | Loop over a copy; use None |
| P12 | Home-made cache | Storing values in `frappe.flags`, `frappe.local` or module dicts | `@request_cache`, `@redis_cache`, `get_cached_*` |
| P13 | JS: server call per row or on every refresh | `frappe.call` / `frappe.db.get_value` inside `forEach`, or `async: false` | One call for all rows |
| P14 | JS: refreshing inside a loop | `refresh_field` for every row | Refresh once after the loop |
| P15 | Filtering on a column with no index | A custom query filters on a column with no index | Add the index in code |

### 8.3 Caching

| ID | Level | Rule | Checked by |
|---|---|---|---|
| PF-01 CHANGED | MUST | Use Frappe's caches (`@request_cache`, `@redis_cache`, `@site_cache`, `get_cached_doc`, `get_cached_value`, and `frappe.cache` for your own keys, PF-09). Check which ones exist in the project's Frappe version. Never build your own cache in `frappe.local` or `frappe.flags`; it goes out of date and causes bugs. | review |
| PF-02 | SHOULD | Use `@site_cache` rarely; it uses server memory. Don't cache things that are already fast. | review |
| PF-03 | SHOULD | For slow code you cannot fix: first try to remove it, then run it less often, then cache it. | review |
| PF-04 | AVOID | Leaving debug `frappe.log_error` calls in code that runs often. | review |
| PF-09 NEW | SHOULD | For data the app reads often and that changes rarely (settings, mappings, a record's default values), keep a copy in Redis with `frappe.cache`. Use `get_value` / `set_value` / `delete_value` for one value, and `hget` / `hset` / `hdel` for one value per record in a hash. Pass a `generator` to `get_value` / `hget`, so a miss reads the database and fills the cache. Start key names with the app name (`"my_app:project_dimensions"`). If no hook clears the key, set `expires_in_sec`. | review |
| PF-10 NEW | MUST | Clear a cached value whenever its source changes: in `on_update`, `on_trash` and `after_rename` of the source DocType. Delete the key (`hdel` / `delete_value`) and let the next read fill it again; don't write the new value from the hook with `hset`. Redis is not part of the database transaction, so a value written in `on_update` stays even if the save rolls back. Register the delete with `frappe.db.after_commit.add(...)`, so it runs only after the save commits. | review |
| PF-11 NEW | MUST | **v17 ⚠** Write `frappe.cache.hget(...)`, not `frappe.cache().hget(...)`. **v16** Calling `frappe.cache()` is deprecated and prints a warning; it is removed in v17. `frappe.cache` works on v15 and v16. **v15** `hdel` takes one key; pass a list only on v16. | semgrep |
| PF-12 NEW | MUST | Data read from the cache skips permission checks. A whitelisted method that returns cached data checks permission first, like any other API (SEC-01). Don't change a dict returned by `hget` or `get_value`: it is the same object that is cached for the rest of the request. | review |

```python
# my_app/accounting/project_dimensions.py
PROJECT_DIMENSIONS_CACHE = "my_app:project_dimensions"
DIMENSION_FIELDS = ["cost_center", "department", "custom_profit_center as profit_center"]

@frappe.whitelist(methods=["GET"])
def get_project_dimensions(project: str) -> dict:
    """Return a project's accounting dimensions, from the cache when possible."""
    if not project:
        return {}
    frappe.has_permission("Project", "read", project, throw=True)  # PF-12
    return frappe.cache.hget(  # PF-11: frappe.cache, not frappe.cache()
        PROJECT_DIMENSIONS_CACHE,
        project,
        generator=lambda: fetch_project_dimensions(project),
    )

def fetch_project_dimensions(project: str) -> dict:
    """Read a project's accounting dimensions from the database."""
    values = frappe.db.get_value("Project", project, DIMENSION_FIELDS, as_dict=True)
    return values or {}

def clear_project_dimensions_cache(doc, method=None, old_name=None, *args):
    """Project on_update / on_trash / after_rename: drop the cached row after commit."""
    names = [name for name in (doc.name, old_name) if name]

    def clear():
        for name in names:  # one key per call: v15 hdel takes a single key
            frappe.cache.hdel(PROJECT_DIMENSIONS_CACHE, name)

    frappe.db.after_commit.add(clear)  # PF-10

# hooks.py
CLEAR_PROJECT_CACHE = "my_app.accounting.project_dimensions.clear_project_dimensions_cache"
doc_events = {
    "Project": {
        "on_update": CLEAR_PROJECT_CACHE,
        "on_trash": CLEAR_PROJECT_CACHE,
        "after_rename": CLEAR_PROJECT_CACHE,
    }
}
```

> **Why delete instead of refresh:** a hook that calls `hset` with the new values writes to Redis before the save commits. If the save then fails, the cache keeps values that were never saved, and other users read them until the next change. Deleting the key after the commit is always safe: the next read loads the saved row.

### 8.4 Finding slow code NEW

| ID | Level | Rule | Checked by |
|---|---|---|---|
| PF-05 NEW | SHOULD | Measure before you optimise. Use the Recorder (Desk → Recorder) to see every query a request runs, with timings; it shows N+1 patterns (P1) directly. | review |
| PF-06 NEW | SHOULD | Profile a single function in `bench --site <site> console` with `%prun my_function(...)`. | review |
| PF-07 NEW | SHOULD | For a report that cannot be made fast enough, turn on Prepared Report so it runs in the background, and still apply SEC-22. | review |
| PF-08 NEW | SHOULD | For reports that are slow because of very large tables (for example GL Entry with hundreds of millions of rows), use DuckDB, a column-based analytics database that runs inside the app server: (1) for the standard financial reports (Trial Balance, Balance Sheet, P&L, General Ledger), check whether the project's Frappe / ERPNext version has the DuckDB Sync DocType and the DuckDB data-source toggle on those reports, before writing a custom report; (2) for analysis in Frappe Insights, the Data Store copies tables into DuckDB, but imports only 1 million rows per table, so it doesn't suit full ledger tables; (3) DuckDB data is a snapshot, not live: tell users when it was last synced, especially at period close; (4) queries on DuckDB skip Frappe permissions, so custom reports on it still apply SEC-22. | review |

> DuckDB numbers from Frappe: on 700 million GL entries, the table took 314 GB in MariaDB and 71 GB in DuckDB, and Trial Balance ran in about 2 minutes on DuckDB where it never finished on MariaDB (Frappe engineering blog, "Half a billion ledger entries", September 2026). Which Frappe version includes DuckDB Sync was not stated there; confirm on the project's bench.

## 9. Security

### 9.1 Whitelisted methods (APIs)

| ID | Level | Rule | Checked by |
|---|---|---|---|
| SEC-01 | MUST | Every `@frappe.whitelist()` method checks permission before reading or changing data: `frappe.has_permission(..., throw=True)` or `doc.check_permission()`, ideally inside the controller method. Without a check, any logged-in user can call it. | test |
| SEC-02 | MUST | Add type hints to every parameter. Frappe v15 and later checks them, which blocks filter-list tricks such as `{"key": ["!=", ""]}` sent where you expect a plain string. | semgrep |
| SEC-03 | MUST | Declare the HTTP method: `methods=["GET"]` for reads, `methods=["POST"]` for writes. GET requests don't save their changes. | semgrep |
| SEC-17 | MUST | Read lists with `get_list`, not `get_all` or plain Query Builder (they skip permissions, see SQL-12). | review |
| SEC-18 | MUST | No mass assignment. Never `doc.update(frappe.form_dict)` or pass `**kwargs` from the browser into a document. Set only the fields you allow. | review |
| SEC-04 | MUST | Think ten times before `allow_guest=True`. Return only the fields a guest needs, check the input, and add a rate limit (SEC-28). | review |
| SEC-05 | MUST | Don't let the caller choose the DocType, document name, filters, user or method to run unless you check it against an allowed list and check permissions. | review |
| SEC-06 | MUST | `ignore_permissions=True` is never used to skip checks on data the caller asked for. Use it only for system records (logs, internal documents, jobs), with a comment saying why. | review |
| SEC-07 CHANGED | SHOULD | If the logic is about one document, make it a whitelisted method on the controller and call it with `frm.call`. Don't wrap it in a separate api.py function. Follow SEC-30. | review |
| SEC-30 NEW | MUST | `frm.call` on a controller method checks only read permission. A controller method that changes data, sends messages or calls other systems calls `self.check_permission("write")` (or `"submit"` / `"cancel"`) on its first line. `db_set` and `ignore_permissions` are otherwise open to read-only users. | test |
| SEC-19 | MUST | Don't call `frappe.client.*` methods from server code. Use the ORM directly. | review |
| SEC-23 NEW | MUST | Don't use `frappe.set_user("Administrator")` to get past permissions. It lifts every check for the rest of the request, and records Administrator as owner. Use `ignore_permissions=True` on the one call, with a comment (SEC-06). | semgrep |
| SEC-28 NEW | MUST | Add `@frappe.rate_limit` to OTP, login-like, password-reset and lookup endpoints (for example "does this phone or e-mail exist"), including ones that need login. | review |

```python
@frappe.whitelist(methods=["POST"])
def mark_approved(self):
    self.check_permission("write")   # frm.call only checked "read"
    self.db_set("approval_status", "Approved")
```

### 9.2 Code execution, files and output

| ID | Level | Rule | Checked by |
|---|---|---|---|
| SEC-08 | MUST | Never use `eval` or `exec`, and never run a method path sent by the browser. Use `safe_eval` / `safe_exec` only where really needed. | review |
| SEC-25 NEW | MUST | Never pass a user-written string to `frappe.render_template` as the template. Pass user content only as context values. Frappe's Jinja exposes `frappe.*` helpers that can read data. | review |
| SEC-09 | MUST | Use the File DocType for files. If user input becomes part of a file path, make sure it cannot reach folders outside the site. Only call web addresses from an allowed list. | review |
| SEC-10 | MUST | Make files private unless they are meant to be public. Don't e-mail private files to addresses an API caller provides. | review |
| SEC-11 | MUST | Escape user input right before putting it into HTML, Jinja or JS. Print formats must not read data the viewer is not allowed to see. | review |
| SEC-21 NEW | MUST | `frappe.throw`, `msgprint`, `set_intro`, `publish_realtime` messages and HTML fields render HTML. Escape every user- or system-entered value with `escape_html` (Python) / `frappe.utils.escape_html` (JS) first. `frappe.bold()` does not escape. | semgrep |
| SEC-12 | MUST | Portal pages and web forms require login where needed and check permissions before showing data. | review |

```python
from frappe.utils import escape_html

frappe.throw(_("Customer {0} is on credit hold").format(frappe.bold(escape_html(doc.customer_name))))
```

### 9.3 Passwords, tokens and personal data

| ID | Level | Rule | Checked by |
|---|---|---|---|
| SEC-13 | MUST | Keep passwords and API keys in Password fields or `site_config.json`. Never put them in code, Data fields, fixtures or Server Scripts. | review |
| SEC-14 | MUST | Never write passwords, tokens or personal data to logs or error messages. | review |
| SEC-15 | MUST | Don't write your own encryption. Use what Frappe provides. | review |
| SEC-27 NEW | MUST | Make tokens, OTPs and reset keys with `secrets` (`token_urlsafe`, `randbelow`) or `frappe.generate_hash`; never `random`, `uuid1` or timestamps. Compare them with `hmac.compare_digest`. | review |
| SEC-26 NEW | MUST | Incoming webhooks verify the HMAC signature on the raw request body with `hmac.compare_digest` before parsing or acting on it, and reject old timestamps where the sender provides them. | review |
| SEC-29 NEW | SHOULD | CI runs `pip-audit` and `npm audit` on each app's dependencies, and dependency versions are pinned. | review |
| SEC-16 | MUST | If you find a security problem, tell the technical lead the same day. | review |

### 9.4 Permissions design NEW

Permissions are part of the design of each DocType, not something added at the end. These rules keep the different permission paths consistent.

| ID | Level | Rule | Checked by |
|---|---|---|---|
| PERM-01 NEW | MUST | Define role permissions in the DocType JSON so they are in Git. Changes made on a site with Role Permission Manager replace the JSON permissions for that DocType; export them as filtered fixtures or they will differ between sites. | review |
| PERM-02 NEW | MUST | Put sensitive fields (rates, margins, salaries, approval fields) on permlevel 1 or higher, with write access only for the roles that need it. Frappe enforces permlevels on the server. | review |
| PERM-03 NEW | MUST | `permission_query_conditions` (lists) and `has_permission` (one document) for the same DocType give the same answer. Otherwise users see rows they cannot open, or open documents through a URL that their list hides. | test |
| PERM-04 NEW | SHOULD | Restrict users by company, territory or warehouse with User Permissions, and make sure custom code respects them (`get_list`, SEC-22). | review |
| SEC-20 NEW | MUST | `read_only`, `hidden` and `depends_on` only change the form; the server doesn't enforce them, so the API can still set those fields. Protect such a field by recalculating it in `validate`, blocking changes in `validate` (`has_value_changed`), a permlevel, or `set_only_once`. | review |
| SEC-22 NEW | MUST | Script reports respect the user's permissions, including User Permissions. Report role permissions only decide who can open the report, not which rows it shows. Read lists with `get_list`; with Query Builder or SQL, check each user-chosen filter with `has_permission` and limit the query to the values the user may see (company, customer, warehouse…). | review |
| SEC-24 NEW | MUST | Never give permissions to the All role. It includes Website (portal) users. Use Desk User or a specific role. | review |
| HK-06 | MUST | `has_permission` hooks return True or False explicitly (see 5.4). | test |

```python
def execute(filters=None):
    if filters.get("company"):
        frappe.has_permission("Company", doc=filters.company, throw=True)
    allowed = frappe.get_list("Company", pluck="name")   # applies User Permissions
    si = frappe.qb.DocType("Sales Invoice")
    query = frappe.qb.from_(si).select(si.name, si.grand_total).where(si.company.isin(allowed))
    ...
```

## 10. ERPNext: stock, accounting and numbers

| ID | Level | Rule | Checked by |
|---|---|---|---|
| LED-01 | MUST | Never insert or change GL Entry, Stock Ledger Entry, Payment Ledger Entry or serial/batch rows directly. Go through the standard vouchers. To correct them, cancel and re-post. | review |
| LED-02 | MUST | Custom code that creates stock or accounting entries must use the standard ERPNext posting functions. | review |
| LED-03 | MUST | Check plus/minus signs on cancel, unit conversion, valuation rate and posting date for every custom posting. | review |
| LED-04 | MUST | Never skip standard stock, accounting or permission checks to make things faster. | review |
| LED-05 | MUST | Fail loudly rather than post wrong entries. Use assert for things that must always be true, for example total debit equals total credit. | review |
| LED-10 | MUST | Use Frappe's helpers: `flt(x, precision)`, `cint`, `getdate`, `nowdate`, `now_datetime`. Round money with the field's precision. Never compare raw floats. Never use `datetime.now()`; it ignores the site's time zone. | semgrep |
| LED-11 | MUST | Never hard-code company, accounts, warehouses or naming series. Respect company, currency and fiscal year. | review |
| LED-06 | MUST | Custom budget or allocation logic stays correct when a document is amended or cancelled, and is protected when two users save at the same time (TX-06). | review |
| LED-07 | SHOULD | Turn on `track_changes` for custom financial DocTypes. | review |
| LED-08 | MUST | When you create one document from another (for example Sales Invoice from Sales Order), pricing rules run again unless "Maintain Same Rate" is on. Don't assume the rate stays the same. | review |
| LED-09 | MUST | Test code that writes GST or e-invoice fields with the India Compliance settings both on and off. | test |

## 11. Function design and keeping old code working

| ID | Level | Rule | Checked by |
|---|---|---|---|
| API-01 | SHOULD | A function's name and parameters should tell the reader what it does. A `get_` function should not save anything; a `validate_` function should only check and raise errors. | review |
| API-02 | MUST | Don't write one function that accepts many different input types (string, dict, list or None). Write separate functions. | review |
| API-03 | MUST | Add new parameters at the end, as keyword arguments with a None default, so existing callers keep working. | review |
| API-04 | MUST | When you rename a function, keep the old name as a small wrapper. Removing functions or fields, changing parameter order, adding required parameters or moving files breaks other code. | review |
| API-05 | MUST | Don't quietly change what an existing function does. Other code depends on it. | review |
| API-06 | SHOULD | Prefer hooks and settings over overriding code. | review |
| API-07 | SHOULD | Reuse and improve a shared helper instead of copying it. | review |

## 12. Integrations

Every connection to another system, including e-mail, must answer these twelve questions. Write the answers in the integration's design note. Reviewers check them.

| # | Topic | What we need |
|---|---|---|
| 1 | Purpose | Which system owns each piece of data. |
| 2 | Direction and trigger | In or out, and what starts it (hook, scheduler, button or API). Run it in the background when it is called during a save. |
| 3 | Data mapping | No fixed values in code. Handle units, quantities, dates, time zones and taxes clearly. Check incoming data before using it. |
| 4 | Saving | No external calls while a document is being saved. Send after the save succeeds. For payments, e-invoice and GST, commit an "initiated" state first (TX-16). |
| 5 | No duplicates | Store the other system's reference with a unique index. Sending the same message twice must not create two records. |
| 6 | Errors | Retry when it fails. Don't hide errors. Show failures to users and give them a way to retry. |
| 7 | Order and overlap | Handle messages arriving out of order and jobs running at the same time. Batches fit within the queue time limit. |
| 8 | Login and keys | Check who is calling us: verify webhook HMAC signatures (SEC-26). Store our keys for other systems in Password fields. |
| 9 | Logging | Log each call with a reference so it can be traced (`reference_doctype` / `reference_name`, ERR-04). No passwords or personal data in logs. |
| 10 | Timeouts | Set a timeout on every call. Reuse access tokens. No call per record inside a loop. |
| 11 | Matching | A regular check that both systems still agree. |
| 12 | Settings | URLs, test/live switch and company settings in a settings DocType. Clear behaviour when switched off. |

## 13. Error messages and logging

| ID | Level | Rule | Checked by |
|---|---|---|---|
| ERR-01 | MUST | Error titles are specific. Never just "Error" or "Message". | review |
| ERR-02 | MUST | Messages say what went wrong and where: the field, the row and the old → new value (for example "Row 3: Qty changed from 1 to 2"). Escape user data in them (SEC-21). | review |
| ERR-03 | MUST | Translate every message: `frappe.throw(_("Cannot update a cancelled Material Request."))`, following 4.3. | semgrep |
| ERR-04 CHANGED | MUST | No `print()`. Use `frappe.logger()` or `frappe.log_error(...)`, which keeps the full error details. Always call `log_error` with keyword arguments (`title=`, `message=`, and `reference_doctype=` / `reference_name=` when there is a document). The argument order changed in v14, so positional calls put the traceback in the title. | ruff + semgrep |
| ERR-05 | MUST | Tell the right people when something fails, for example when e-mail or an integration stops working. | review |
| ERR-06 | MUST | Log who did what and when for delete and admin actions. | review |

```python
except PazyAPIError:
    frappe.db.rollback()           # in background jobs (TX-17)
    frappe.log_error(
        title="Pazy sync failed",  # traceback is recorded automatically
        reference_doctype="Payment Entry",
        reference_name=doc.name,
    )
```

## 14. Code quality and repeated code

### 14.1 Size limits

| What | Aim for | Must fix when |
|---|---|---|
| Function length | Short, one job (about 10 lines) | over 100 lines (over 50 needs a reason) |
| Function parameters | about 5 or fewer | many more than 5 |
| File length | under about 300 lines | over 1,000 lines |
| Nesting depth | 4 levels or fewer | more than 4 |

### 14.2 Don't repeat yourself

| ID | Level | Rule | Checked by |
|---|---|---|---|
| DRY-01 | MUST | No copied blocks of 6 or more lines. Move them into one shared function. Copies drift apart when a bug is fixed in only one of them. | review |
| DRY-02 | MUST | Each business rule lives in one place, in Python. Not in both JS and Python, and never only in JS. | review |
| DRY-03 | MUST | Lists like status → colour or state → role are defined once on the server and sent to the browser, not copied into JS. | review |
| DRY-04 | MUST | Account names, roles, warehouses and limits come from one settings record or one constants file, not typed in many places. | review |
| DRY-05 | SHOULD | One version of each helper (date ranges, lookups, e-mail building) across all modules and apps. | review |
| DRY-06 | SHOULD | If the same query appears in several places with small changes, make it one function with parameters. | review |
| DRY-07 | SHOULD | If several DocTypes need the same hook, register one shared function for each of them instead of copying it. | review |
| DRY-08 | AVOID | Copying standard reports or print formats. Copies miss Frappe's fixes. Extend or configure instead. | review |
| DRY-09 NEW | SHOULD | **v16** The classic Print Format Builder and the wkhtmltopdf and WeasyPrint PDF generators are deprecated and will be removed in v17. Build new print formats in the new Print Format Builder and set the PDF generator to Chrome. In assessments, list formats that still use the classic builder or wkhtmltopdf as upgrade work. | review |

> Note: Small style problems are listed in review comments but don't block a merge. They block a merge only when they cause a real problem: slow code, a security hole, wrong results, or copies that have drifted apart.

## 15. DocTypes, schema changes and patches

### 15.1 Schema changes and patches

| ID | Level | Rule | Checked by |
|---|---|---|---|
| SCH-01 | MUST | New DocType: write its JSON and let migrate create it. Don't create DocType folders by hand with `mkdir`. | review |
| SCH-07 | MUST | If you edit a DocType JSON file by hand, update its `modified` timestamp. Otherwise migrate skips it. | review |
| SCH-02 | MUST | Field and DocType changes sync through `migrate`. Existing data that must change needs a patch in `patches.txt`: new defaults on Single DocTypes, field type changes, new required or unique fields, renamed or moved data. | review |
| SCH-03 CHANGED | MUST | Patches must be safe to run twice and live in the app that owns the change. Put a patch under `[post_model_sync]` when it uses new fields or DocTypes (they exist by then). Put it under `[pre_model_sync]` only when it must read or move data before the schema changes: renames, columns being removed or retyped. Don't add `frappe.reload_doc` to new patches. | review |
| SCH-04 | MUST | Every line in `patches.txt` points to a file that exists, in the right section. | review |
| SCH-05 | MUST | Test patches on a site with real data. Patches always pass on empty tables. | review |
| SCH-06 | MUST | Always name the site in bench commands: `bench --site <site> migrate`, never just `bench migrate`. | review |

```
[pre_model_sync]
my_app.patches.v1_0.rename_old_status_field               # runs on the OLD schema

[post_model_sync]
my_app.patches.v1_0.set_default_for_approval              # runs after new fields exist
```

> How migrate runs: `[pre_model_sync]` patches → DocType JSON synced to the database → `[post_model_sync]` patches. Patches listed without a section header count as pre-model-sync.

### 15.2 DocType and field naming NEW

Based on the ERPNext wiki Naming, Form Design and Model Design guidelines. These are SHOULD rules: follow them for new DocTypes, and match the existing style in older apps.

| ID | Level | Rule | Checked by |
|---|---|---|---|
| NAM-01 NEW | SHOULD | DocType names are singular and Title Case: `Sales Invoice`, not `Sales Invoices`. | review |
| NAM-02 NEW | SHOULD | The main child table field is called `items`. | review |
| NAM-03 NEW | SHOULD | A Link field is named after the DocType it links to (`customer` → Customer). If there are several, add the role: `billing_customer`. | review |
| NAM-04 NEW | SHOULD | Default naming series follow `[MOD]-[DOC]-.YYYY.-` (for example `ACC-PINV-.YYYY.-`). Clients may change the series, so code never depends on its format (CUS-06). | review |
| NAM-05 NEW | SHOULD | Keep forms easy to scan: group related fields in sections, about 6 fields per section as a guideline, and put the fields users fill most at the top. | review |

## 16. Testing

| ID | Level | Rule | Checked by |
|---|---|---|---|
| TST-01 | MUST | Every PR includes tests for what it changes, covering about 85% of the changed lines. Stock, accounting and integration code always has tests. | review |
| TST-08 | MUST | Every new DocType gets real tests, not the empty stub: validation, permissions, submit and cancel. | review |
| TST-02 | MUST | Every non-trivial bug fix comes with a test that fails without the fix. | review |
| TST-03 CHANGED | MUST | Tests give the same result every time: no random, `freeze_time` for dates. Create test data in `setUp`; don't depend on site data or on other tests. Rollback happens once per test class, so tests in one class see each other's data: create shared data in `setUpClass`, give per-test records unique names, and never assert on counts or totals that other tests in the class can change. | review |
| TST-04 | MUST | Use the test base class for the project's Frappe version (table below). | review |
| TST-11 NEW | MUST | **v17 ⚠** On v16 code, use the v16 names: `IntegrationTestCase` / `UnitTestCase`, `EXTRA_TEST_RECORD_DEPENDENCIES` and `frappe.in_test`. `FrappeTestCase`, `test_dependencies` and `frappe.flags.in_test` are deprecated in v16 and removed in v17. This includes app code that checks whether it runs in a test. Only `test_dependencies` prints a deprecation warning; `FrappeTestCase` and `frappe.flags.in_test` don't, so find them with semgrep, not from CI output. | semgrep |
| TST-09 | MUST | Run tests only on the test site (enable it once with `bench --site <test-site> set-config allow_tests true`). Never on the dev site. Never commit inside a test. | review |
| TST-10 NEW | MUST | Every whitelisted method has at least one negative test: call it as a user without the required role or document permission and assert that it raises `frappe.PermissionError`. Cover both list and document access where PERM-03 applies. | test |
| TST-05 | MUST | If you had to change an old test's assertions to make your PR pass, explain why in the PR. It often means you broke something. | review |
| TST-06 | MUST | CI runs the tests and linters on every PR, and they must pass. | review |
| TST-07 | MUST | Test each customisation with its setting on and off (CUS-03). | test |

| Frappe version | Test base class | Other names | Clean-up |
|---|---|---|---|
| v16 | `IntegrationTestCase` (needs the database) or `UnitTestCase` (pure logic) | `EXTRA_TEST_RECORD_DEPENDENCIES`, `frappe.in_test` | Automatic rollback per test class |
| v15 | `FrappeTestCase` (deprecated in v16, removed in v17 ⚠) | `test_dependencies`, `frappe.flags.in_test` | Automatic rollback per test class |

```python
def test_mark_approved_needs_write_permission(self):
    doc = make_test_document()
    with self.set_user("readonly@example.com"):   # or frappe.set_user + reset in tearDown
        with self.assertRaises(frappe.PermissionError):
            doc.mark_approved()
```

## 17. Formatting, Git, repositories and pull requests

### 17.1 Formatting, Git and pull requests

| ID | Level | Rule | Checked by |
|---|---|---|---|
| FMT-01 | MUST | The project's formatter and linters pass (ruff / black / isort for Python, eslint / prettier for JS). Run `pre-commit run --files <changed files>`. | ruff / eslint |
| FMT-02 | SHOULD | Indent with tabs (ERPNext style) unless the project says otherwise. Keep indentation the same throughout a file. | ruff |
| FMT-03 | SHOULD | Match the naming and style of the code around you. | review |
| FMT-04 | MUST | Keep diffs small and focused. Unrelated changes go in separate commits and PRs. | review |
| FMT-05 | MUST | Never commit `site_config.json`, passwords, keys or `.env` files. | review |
| FMT-06 | SHOULD | When you switch off a linter warning, add a comment saying why. | review |
| FMT-07 CHANGED | MUST | Branch names follow GIT-05 (`feature/`, `bugfix/`, `hotfix/` with the ticket ID or version). Commit messages follow Conventional Commits: `feat: ...`, `fix: ...`. | review |
| FMT-08 | MUST | Done means: migrate runs clean, tests pass and pre-commit passes. Run them; don't assume. | review |

### 17.2 Automatic checks NEW

Frappe maintains `frappe/semgrep-rules`, and the app template from `bench new-app` already includes a CI workflow that runs it. Together with ruff, eslint and a small set of Promantia rules, it checks many rules in this document on every PR.

| ID | Level | Rule | Checked by |
|---|---|---|---|
| AUTO-01 NEW | MUST | CI runs `frappe/semgrep-rules`, the Promantia semgrep rules, ruff and eslint on every PR. Older client repositories not created with `bench new-app` get the workflow added. | review |
| AUTO-02 NEW | MUST | On existing apps, a newly added check starts as a warning; on new and changed lines it is an error (the same "fix what you touch" approach as SQL-04). | review |
| AUTO-03 NEW | SHOULD | Keep the Promantia semgrep rules in one shared place and pull them into each repository, so copies don't drift apart (DRY-05). Each rule's message starts with the rule ID. | review |

| Our rule | Checked by |
|---|---|
| PY-14 mutable default arguments | ruff `B006` |
| PY-31 shadowed built-ins | ruff `A001`, `A002` |
| PY-17 `import *`, unused imports | ruff `F403`, `F401` |
| ERR-04 `print()` | ruff `T201` |
| TX-02 bare / broad except | ruff `E722`, `BLE001` |
| PY-10 / PY-12 long or deeply nested functions | ruff `C901`, `PLR0915` |
| PY-30 too many parameters | ruff `PLR0913` |
| TX-01, JS-04, HK-01, SEC-02, SEC-03, CUS-11, SQL-02, most of 4.3 | frappe/semgrep-rules |
| LED-10, NT-04, TR-01, ERR-04 (keywords), SEC-21, SEC-23, PY-20, SQL-15, TST-11, PF-11 | Promantia semgrep rules |

```yaml
rules:
  - id: promantia-no-datetime-now
    languages: [python]
    severity: ERROR
    message: "LED-10: datetime.now() ignores the site time zone. Use frappe.utils.now_datetime()."
    pattern-either:
      - pattern: datetime.datetime.now(...)
      - pattern: datetime.now(...)

  - id: promantia-no-sendmail-now
    languages: [python]
    severity: ERROR
    message: "NT-04: sendmail(now=True) sends before the save finishes. Let it go through the Email Queue."
    pattern: frappe.sendmail(..., now=True, ...)

  - id: promantia-no-cache-call
    languages: [python]
    severity: ERROR
    message: "PF-11: frappe.cache() is deprecated in v16 and removed in v17. Use frappe.cache."
    pattern: frappe.cache()
```

### 17.3 Repository names NEW

| ID | Level | Rule | Checked by |
|---|---|---|---|
| GIT-01 NEW | MUST | Client-specific repositories are named `<privacy>-<client>-<project>`. Generic or framework repositories are named `<privacy>-frappe-<project>`. | review |
| GIT-02 NEW | MUST | The privacy prefix is `priv-` for a private repository (internal access only) or `pub-` for a public repository (can be shared externally). A `pub-` repository must contain no client data, credentials or client-specific configuration (SEC-13, FMT-05). | review |
| GIT-03 NEW | SHOULD | Use lowercase letters only and hyphens as separators (no underscores or spaces). Keep names short but descriptive. Avoid acronyms unless they are widely recognised. Use the same terms across related repositories. | review |

| Type | Format | Examples |
|---|---|---|
| Client-specific | `<privacy>-<client>-<project>` | `priv-proman-order-sync`, `pub-acme-invoice-generator`, `priv-techcorp-data-pipeline` |
| Generic / framework | `<privacy>-frappe-<project>` | `priv-frappe-biometric`, `pub-frappe-reports`, `priv-frappe-auth-service` |

> Repository name vs app name: the Frappe app inside the repository keeps a valid Python name with underscores, because bench and Python import it. For example, the repository `priv-acme-invoice-generator` holds the app `acme_invoice_generator`.

### 17.4 Branches NEW

All repositories have these branches:

| Branch | Purpose | Default | Protected |
|---|---|---|---|
| `develop` | Development; features are integrated here | Yes | Yes |
| `preprod` | Pre-production validation | No | Yes |
| `master` | Production-ready code | No | Yes |

| ID | Level | Rule | Checked by |
|---|---|---|---|
| GIT-04 NEW | MUST | Every repository has the `develop`, `preprod` and `master` branches. `develop` is the default branch. All three are protected. | review |
| GIT-05 NEW | MUST | Work branches are named with the ticket ID and a short lowercase description with hyphens: `feature/<ticket-id>-<short-description>` (for example `feature/JIRA-123-add-user-authentication`), `bugfix/<ticket-id>-<short-description>` (for example `bugfix/JIRA-789-fix-login-error`), and `hotfix/<version>-<short-description>` (for example `hotfix/1.2.3-security-vulnerability`). | review |

### 17.5 Branch workflow NEW

1. **Feature development.** Create the feature or bugfix branch from `develop`. Finish development and tests. Open a pull request to merge it back into `develop`, and merge after review approval.
2. **Pre-production validation.** Merge `develop` into `preprod` when it is ready for release. Fix any issues in a feature or bugfix branch, merge it into `develop`, and then into `preprod`. Do the final validation in a production-like environment (REL-02).
3. **Production release.** Merge `preprod` into `master`. Tag the release with a version number (for example `v1.2.3`), and follow the release checklist (18.5).

| ID | Level | Rule | Checked by |
|---|---|---|---|
| GIT-06 NEW | MUST | Changes move `develop` → `preprod` → `master`, in that order, without skipping a stage. Fixes found in a later stage go through a feature or bugfix branch into `develop` and are promoted again. | review |
| GIT-07 NEW | MUST | Every production release on `master` is tagged with its version (`vMAJOR.MINOR.PATCH`, for example `v1.2.3`), and the tag matches the version heading in `CHANGELOG.md` (GIT-12). | review |
| GIT-08 NEW | MUST | A hotfix branch is created from `master` and merged back into `master` by pull request, then tagged. Merge `master` back into `preprod` and `develop` straight after, so the fix is not lost in the next release. | review |

### 17.6 Branch protection and reviews NEW

| ID | Level | Rule | Checked by |
|---|---|---|---|
| GIT-09 NEW | MUST | No direct pushes to `develop`, `preprod` or `master`. All changes go through pull requests with the required reviews. | review |
| GIT-10 NEW | MUST | Merging into `develop` needs at least 1 reviewer approval. Merging into `preprod` or `master` needs at least 2 reviewer approvals. | review |
| GIT-11 NEW | MUST | Every pull request passes the CI pipeline checks before it is merged (AUTO-01, TST-06), and automated tests pass on all protected branches. | review |

### 17.7 New repository checklist NEW

When you create a new repository:

- [ ] Create the repository with the correct name format (GIT-01 to GIT-03).
- [ ] Add a README, a `.gitignore` and a license, as needed.
- [ ] Create the `develop` branch and make it the default.
- [ ] Create the `master` and `preprod` branches.
- [ ] Set up the branch protection rules and required reviews (GIT-09, GIT-10).
- [ ] Set up the CI/CD pipelines you need, including the automatic checks (17.2).
- [ ] Add `CHANGELOG.md` (GIT-12) and `CLAUDE.md` (WK-03).
- [ ] Write the repository-specific details in the README.

### 17.8 Changelog NEW

| ID | Level | Rule | Checked by |
|---|---|---|---|
| GIT-12 NEW | MUST | Each repository keeps a `CHANGELOG.md` in the Keep a Changelog 1.1.0 format. It records significant changes: major features, bug fixes, breaking changes and deprecations. Add entries under `Unreleased` in the same pull request as the change; at release, move them under the new version heading. | review |

```markdown
# Changelog

## [Unreleased]
### Added
- Approval status on Sales Invoice (JIRA-123)

## [1.2.3] - 2026-12-10
### Fixed
- Login error for portal users (JIRA-789)
### Deprecated
- `get_invoice_summary` API; use `get_invoice_totals` instead
```

## 18. Working on a project

### 18.1 How to work

- Read how the app already does something before you add to it. Match its patterns and style.
- Use only APIs that exist in the project's Frappe and ERPNext versions. If unsure, read the code in `apps/frappe` or `apps/erpnext`. Don't guess.
- If a change touches more than about 3 files, write a short plan and confirm it first.
- Unsure about business logic or the client's process? Ask. Don't invent it.
- Bug fix: reproduce it first, fix the cause rather than the symptom, and keep the diff small.

### 18.2 Commands and sites

```bash
bench --site <site> migrate                      # always pass --site
bench build --app <app>
bench --site <test-site> run-tests --app <app>
bench --site <test-site> run-tests --doctype "<DocType>"
bench --site <test-site> run-tests --module <dotted.path.test_x> --test <test_name>
bench --site <site> export-fixtures --app <app>
pre-commit run --files <changed files>
semgrep --config .semgrep/ --config r/frappe <changed files>   # or as configured in CI
```

| ID | Level | Rule | Checked by |
|---|---|---|---|
| WK-01 | MUST | Ask before reinstall, drop-site, restore or any `--force`. Never run anything on the production site. | review |
| WK-02 | MUST | Run `bench start` only in the background, and only if it is not already running. | review |

### 18.3 AI coding assistants (Claude Code)

| ID | Level | Rule | Checked by |
|---|---|---|---|
| WK-03 CHANGED | MUST | Every project has a CLAUDE.md at the repository root. It lists the stack (Frappe, ERPNext and other app versions, supported Frappe range, Python and Node versions), the app name, bench path, and the dev, test and production sites, plus the commands above. Appendix C has the template. | review |
| WK-04 | SHOULD | Install the Frappe skills and commit them to the repository: `npx skills add frappe/skills --skill frappe-app-dev --skill frappe-code-review --skill fix-issue --skill ship-it`. | review |
| WK-05 | SHOULD | Use frappe-app-dev for how-to questions, frappe-code-review before every PR, /fix-issue for bug tickets and /ship-it to get a branch to a merge-ready PR. | review |
| WK-06 | MUST | Skills target recent Frappe versions. If a skill conflicts with the project's CLAUDE.md or its Frappe version, CLAUDE.md wins. | review |

### 18.4 Version support NEW

| ID | Level | Rule | Checked by |
|---|---|---|---|
| VER-01 NEW | MUST | Declare the supported Frappe range in `pyproject.toml`, for example `[tool.bench.frappe-dependencies] frappe = ">=15.0.0,<17.0.0"`. | review |
| VER-02 NEW | MUST | The standard branches (17.4) track the Frappe major version the project runs on. When the app must also support an older major and the code cannot be the same for both, keep a protected maintenance branch for it (`version-15`) created from `master`; fixes needed on both go through a pull request to each. | review |
| VER-03 NEW | MUST | CI shows deprecation warnings (for example `PYTHONWARNINGS=default::DeprecationWarning`). Each warning is v17 work: fix it in the PR that touches the code, or open a ticket. | review |
| VER-04 NEW | MUST | **v17 ⚠** All rules marked v17 are followed in every new or changed line on v15 and v16 projects. Section 20.2 lists them. | review |

### 18.5 Release and deployment NEW

A short checklist for every production release. The full procedure for each hosting type (Docker, Frappe Cloud, bench) belongs in the project's deployment guide.

| ID | Level | Rule | Checked by |
|---|---|---|---|
| REL-01 NEW | MUST | Take a backup with files before migrating: `bench --site <site> backup --with-files`, and check that it can be opened. | review |
| REL-02 NEW | MUST | Test the migration on a staging copy of production data first. Patches that pass on test data can fail on real data (SCH-05). | review |
| REL-03 NEW | MUST | Put the site in maintenance mode during the migration and take it out afterwards. | review |
| REL-04 NEW | MUST | Write the rollback plan before the release: which backup to restore and which app commits to go back to. | review |
| REL-05 NEW | SHOULD | After the release, run a short smoke test of the main flows and check the Error Log and scheduler. | review |

## 19. Frappe behaviours that often cause bugs

These have caused real bugs, or will after an upgrade. Keep them in mind when writing and reviewing code.

| # | What Frappe does | What it means for you |
|---|---|---|
| 1 | `override_doctype_class`: only the app installed last wins. | Another app's override can silently disappear. On v16 use `extend_doctype_class` (CUS-07, CUS-12). |
| 2 | `override_whitelisted_methods` only changes browser/API calls. | Python code still calls the original (CUS-08). |
| 3 | Controller methods run first, then doc_events in app install order. | Don't assume your hook runs first or only once. |
| 4 | On submit, the document is marked submitted before `on_submit` runs. | Catching an error in `on_submit` can leave a half-finished submitted document. |
| 5 | Saving a submitted document skips `validate`. | Put checks in `before_update_after_submit`. |
| 6 | GET requests don't save their changes. | Use `methods=["POST"]` for writes, not a commit (TX-11). |
| 7 | A background job saves its work if it ends without an error, even after a caught error. | Roll back before logging in a job's except (TX-17). |
| 8 | `frappe.throw` inside `try` / `except Exception` is swallowed. | The save carries on as if nothing was wrong (TX-14). |
| 9 | `sendmail(now=True)` sends before the save finishes; **v15** it also commits everything done so far. | Mail can go out for a save that later fails (NT-04). |
| 10 | API Server Scripts can be called by any logged-in user, even with GET. | They must check roles (DB-02). |
| 11 | `db.set_value` / `db_set` skip validation, hooks and permissions. | Only `self.db_set` in the document's own post-save hooks (SQL-05). |
| 12 | Query Builder, `get_all`, `get_value`, `exists` and `count` skip permissions; `get_list` checks them. | Use `get_list` in user-facing APIs and reports (SQL-12). |
| 13 | Script report filters come from the user. | Never put them into SQL text (SQL-03). |
| 14 | Duplicate keys in `scheduler_events` overwrite each other; jobs stop after 300 seconds by default. | Jobs that never run, or stop halfway (HK-01, BG-02). |
| 15 | `get_value` and `get_doc` are not cached; `get_cached_*` are. | Use the cached ones for settings and masters. |
| 16 | Creating one document from another re-applies pricing rules. | Rates can change unless "Maintain Same Rate" is on (LED-08). |
| 17 | A None filter in `set_value` / `db.delete` matches every row; `["in", [""]]` also matches NULL. | You can change or delete the wrong rows (SQL-06). |
| 18 | Hand-edited DocType JSON without a new `modified` value is skipped by migrate. | Your change never reaches the site (SCH-07). |
| 19 | Customisations saved only in the database differ between test and live sites. | Export them to the app as filtered fixtures (DB-01, DB-06). |
| 20 | Tree DocTypes (Warehouse, Account, Cost Center) lock the whole table when rebuilt. | A record under the wrong parent slows every posting and causes deadlocks. |
| 21 NEW | `frm.call` on a controller method checks only read permission. | Methods using `db_set` or `ignore_permissions` are open to read-only users (SEC-30). |
| 22 NEW | `read_only`, `hidden` and `depends_on` are not enforced on the server. | The API can still set those fields (SEC-20). |
| 23 NEW | `frappe.throw` and `msgprint` render HTML. | A name containing a script runs in the viewer's browser (SEC-21). |
| 24 NEW | Report role permissions only control who opens the report. | Reports using `get_all` or Query Builder show rows the user may not see (SEC-22). |
| 25 NEW | `frm.events` keeps the last function per name; any key named like a field runs on that field's change. | Helpers replace each other across apps, or run at the wrong time (JS-17, JS-18). |
| 26 NEW | Fixtures are imported again on every migrate. | Client changes made in Customize Form are overwritten (5.7). |
| 27 NEW | Test rollback happens per test class. | Tests in one class see each other's data (TST-03). |
| 28 NEW | `log_error` argument order changed in v14. | Positional calls put the traceback in the title (ERR-04). |
| 29 NEW | **v16** If the DocType sets no sort field, the default sort is `creation desc` instead of `modified desc`. | Code relying on the default order returns other rows after an upgrade (SQL-14). |
| 30 NEW | **v16** `get_value` on a Single DocType returns typed values. | `== "1"` checks silently stop matching (PY-20). |
| 31 NEW | **v16** A `has_permission` hook that returns None denies access. | Users are locked out after the upgrade (HK-06). |
| 32 NEW | **v17 ⚠** New users get a random ID, not their e-mail, as their name. | `owner` / `session.user` used as an e-mail stops working for new users (PY-34). |

## 20. Version differences: v15, v16 and v17

Every place where the rules depend on the Frappe version. Use it when writing code that must run on both v15 and v16, and as a checklist when moving a project from v15 to v16.

### 20.1 v15 and v16

| Area | v15 | v16 | What to do | Rule |
|---|---|---|---|---|
| Commit in a document hook | Allowed; silently commits | Ignored with a warning, in doc_events handlers only | Remove commits; still check controllers, mixins, methods, reports, tests | TX-01 |
| `sendmail(now=True)` | Sends and commits | Sends and commits; the commit is ignored inside a doc_events handler | Don't use it in hooks on either version | NT-04 |
| Changing a controller | `override_doctype_class`; last app wins | `extend_doctype_class` mixins; override class must inherit the original | Mixins on v16 | CUS-07, CUS-12 |
| Aggregates in `get_all` fields | `"sum(qty) as total"` | `{"SUM": "qty", "as": "total"}` | Use `frappe.qb` for code on both | SQL-15 |
| Default sort order | `modified desc` | `creation desc` | Always pass `order_by` when order matters; the DocType's sort field comes first | SQL-14 |
| `get_value` on a Single | Often a string (`"1"`) | Typed (`1`) | `cint()` / `get_cached_doc` | PY-20 |
| `has_permission` returning None | Allowed | Denied | Always return True / False | HK-06 |
| Desk routes | `/app/...` | `/desk/...` | `get_url_to_form`, `set_route` | JS-19 |
| Print formats | Classic builder; wkhtmltopdf | Classic builder, wkhtmltopdf and WeasyPrint deprecated; removed in v17 | New Print Format Builder; Chrome PDF generator | DRY-09 |
| Test base class and names | `FrappeTestCase`, `test_dependencies`, `frappe.flags.in_test` | `IntegrationTestCase` / `UnitTestCase`, `EXTRA_TEST_RECORD_DEPENDENCIES`, `frappe.in_test` | v16 names in v16 code | TST-04, TST-11 |

### 20.2 v17-critical checks v17 ⚠

These will break on v17. Follow them now on every v15 and v16 project, in all new and changed code, and fix them when you touch old code. Reviewers treat a finding as a MUST.

| Check | Search for | Fix | Rule |
|---|---|---|---|
| User ID used as an e-mail address | `recipients=[doc.owner]`, `session.user` in e-mail or contact lookups, `"@"` in user | `get_email_address(user)`, `get_fullname(user)` | PY-34, NT-05 |
| Old test base class | `FrappeTestCase` | `IntegrationTestCase` / `UnitTestCase` (v16 code) | TST-11 |
| Old test dependency name | `test_dependencies` | `EXTRA_TEST_RECORD_DEPENDENCIES` (v16 code) | TST-11 |
| Old test flag | `frappe.flags.in_test`, in tests and app code | `frappe.in_test` (v16 code) | TST-11 |
| Old cache call | `frappe.cache()` | `frappe.cache` (works on v15 and v16) | PF-11 |
| Deprecation warnings | Warnings in CI output | Fix or ticket each one | VER-03 |

> The v16 notes above were checked on 10 December 2026 against the Frappe 16.24.2 and 16.54.0 source and a live v16 site. Before relying on an exact detail of the v17 behaviour, confirm it on a v17 bench (rule 5: don't guess). These notes will be updated as Frappe changes.

## 21. Review checklist by area

Use this table when reviewing a pull request or checking an existing app. Rules checked by semgrep, linters or tests (see the Checked by column) only need a look at the CI result; spend review time on the rest.

| Area | Rules | What to check |
|---|---|---|
| Layout | PY-01–09, JS-01–04 | Controller methods and events first and in run order; helpers below; whitelisted methods last. |
| Hooks | PY-25–29, PY-35–38, HK-05 | Checks in `validate`; `db_set` only in post-save hooks; no `doc.save()` in own hooks; no reloading the doc; rename, delete and discard handled. |
| Size | PY-10–12, PY-30, 14.1 | Long functions, long files, deep nesting, too many parameters. |
| Logic in JS | JS-05–07, DRY-02 | Calculations, `frappe.throw`, `validate` or `before_save` in JS files and Client Scripts. |
| JS helpers and routes | JS-17–19 | No helper named after a field; in `doctype_js`, a helper whose name already exists in the standard or another app's script for that DocType is prefixed with the app name, other helpers are not; no hand-built `/app/` URLs. |
| Old APIs and versions | Rule 5, JS-04, JS-08, JS-10, Section 20 | `cur_frm`, `$c_obj`, `get_query`, `add_fetch`, `async: false`; APIs not in the project's version; every v17 check. |
| Messages and translations | ERR-01–04, JS-14, TR-01–03, SEC-21 | Text without `_()` / `__()`; f-strings in `_()`; split sentences; translated text in logic; unescaped user data; vague titles. |
| Customisation | CUS-01–12, NT-01–05, 5.7 | Off switch on every override and notification; mixins on v16; no monkey-patching or copied core code; `super()` called; custom fields created in code. |
| Hard-coded values | CUS-06, LED-11, DRY-04, DB-03 | Company, warehouse, account, naming series, role names or e-mail addresses in code. |
| Queries | SQL-01–15 | Query Builder, not raw SQL; no f-strings in SQL; `get_list` in APIs; no None filters; safe bulk deletes; `order_by` where order matters; no SQL text in `fields`. |
| Saving data | TX-01–18 | `commit()` / `rollback()` outside allowed places; broad `except`; `frappe.throw` inside `try`; instant e-mails or API calls during a save. |
| Performance | P1–P15, PF-01–12 | Database calls, saves or list searches inside loops; server calls per row in JS; very large reports on DuckDB or Prepared Report; Redis cache keys cleared after commit, `frappe.cache` not `frappe.cache()`, permission checked before returning cached data. |
| Security | SEC-01–30 | Every whitelisted method: permission check (write check in controller methods), type hints, GET/POST declared, `get_list`, no mass assignment, `ignore_permissions` only for system records, no `set_user("Administrator")`, rate limits, HMAC on webhooks, secure tokens. |
| Permissions | PERM-01–04, SEC-20, SEC-22, SEC-24, HK-06 | Permissions in JSON; permlevels for sensitive fields; list and document checks agree; read-only fields protected on the server; reports apply User Permissions; nothing for the All role. |
| ERPNext | LED-01–11 | No direct ledger inserts; `flt` with precision; no `datetime.now()`; no raw float comparisons. |
| Errors | ERR-04–06, TX-02 | Bare `except`, `except: pass`, `print()`, positional `log_error`. |
| Python habits | PY-13–21, PY-31–34 | List defaults, shadowed built-ins, `global`, unused code, missing type hints, naming, user ID used as e-mail. |
| Schema, patches, fixtures | SCH-01–07, SQL-07, DB-06, CF-01–05, NAM-01–05 | Patches safe to run twice and in the right section; `modified` bumped; fixtures filtered; indexes in code; naming. |
| Tests | TST-01–11 | Real tests for new DocTypes and non-trivial fixes; negative permission tests; right base class and names; run on the test site; CI green. |
| Git, CI and done | FMT-01–08, AUTO-01–03, GIT-01–12 | Repository and branch names; PR targets the right branch with the required approvals; changelog entry; commit names; small diff; migrate, tests, pre-commit and semgrep actually run. |
| hooks.py | HK-01–06, CUS-10 | Duplicate keys, unchecked `"*"` events, heavy hooks on busy DocTypes, missing `required_apps`, `has_permission` return values. |
| Release | REL-01–05, VER-01–04 | Backup, staging migration, maintenance mode, rollback plan; supported version range declared. |

## 22. Writing review comments

### 22.1 How serious is it?

| Severity | Examples | What happens to the PR |
|---|---|---|
| Critical | Security hole, wrong stock or accounting data, half-saved documents. | Blocked. Fix before merge. Tell the technical lead. |
| High | Frequent errors, deadlock risk, very slow saves, code that breaks on the project's next Frappe version (a v17 ⚠ finding). | Blocked. Fix before merge. |
| Medium | Problem only in some cases. | Fix in this PR, or create a ticket the reviewer agrees to. |
| Low | Small issue. | Fix if easy. |
| Style | Naming, formatting, comment wording. | Does not block. |

### 22.2 A good review comment

- Gives the rule ID and the file and line, for example SQL-02 at api.py:48.
- Says what can go wrong and for whom, not just that a rule was broken.
- Suggests a fix.
- Says whether the problem comes from our custom code or from standard Frappe/ERPNext. Don't blame custom code for standard behaviour.
- Says which Frappe version the problem applies to when it depends on the version.
- Never copies passwords or keys into the comment. Point to where they are instead.

## Appendix A. Pull request checklist

The author ticks these before asking for review. The reviewer confirms them.

- [ ] Controller methods and events come first, in run order; helpers below; whitelisted methods last. Rename, delete and discard handled where relevant.
- [ ] No business logic or checks in JS; everything works when the document is created through the API. JS helpers not named after fields; in `doctype_js`, a helper is prefixed with the app name only when the standard or another app's script for that DocType already has that name (JS-18).
- [ ] Every override and notification has an on/off setting, falls back to standard, and is documented. Mixins on v16. No monkey-patching or copied core code.
- [ ] No company, warehouse, account, naming series, role, user or e-mail values in code. User IDs never used as e-mail addresses.
- [ ] Queries use Query Builder, not raw SQL; no f-strings in SQL; no None or empty filters on update or delete; `order_by` where order matters.
- [ ] Whitelisted methods: permission check (write check in controller methods), type hints, GET or POST declared, lists read with `get_list`, no mass assignment, `ignore_permissions` only for system records, rate limits where needed.
- [ ] Permissions: sensitive fields on permlevels; read-only fields protected on the server; reports apply User Permissions; `has_permission` returns True / False.
- [ ] No `commit()` / `rollback()` outside jobs, patches and entry points; no broad `except`; no `frappe.throw` inside `try`; no instant e-mails or API calls during a save.
- [ ] No database calls, saves or list searches inside loops in user requests (P1–P15); no server call per row in JS.
- [ ] No direct GL / Stock Ledger inserts; `flt` with precision; no `datetime.now()`.
- [ ] No passwords or keys in code, fixtures, logs or Data fields. Webhooks check HMAC; tokens from `secrets`.
- [ ] All messages translated by the 4.3 rules, clear, escaped, and show the field, row and old → new value. `log_error` with keywords.
- [ ] Schema changes have patches that are safe to run twice, in the right `patches.txt` section, and were tested on real data; hand-edited JSON has a new `modified`; custom fields created in code; fixtures are filtered.
- [ ] Tests added for new DocTypes and non-trivial fixes, including negative permission tests; customisations tested with the setting on and off; v16 test names in v16 code; run on the test site.
- [ ] No dead code: no commented-out code, unused imports or functions, `print()` or old APIs. No v17 findings.
- [ ] Done: migrate clean, tests pass, pre-commit and semgrep pass. Branch named by GIT-05, PR targets `develop` (or `master` for a hotfix), commit names follow FMT-07, and `CHANGELOG.md` has an entry under Unreleased.

## Appendix B. Glossary

| Term | Meaning |
|---|---|
| DocType | A Frappe data type: a table plus its form, permissions and Python controller. |
| Controller | The Python class for a DocType. Its methods run when a document is saved, submitted or cancelled. |
| DocEvent | A function in hooks.py `doc_events` that runs when another app's DocType is saved, submitted or cancelled. |
| Mixin | A small plain class that adds or changes methods. On v16, `extend_doctype_class` combines mixins from all apps with the standard controller. |
| Whitelisted method | A Python function marked `@frappe.whitelist()`, so the browser or API can call it. |
| Query Builder | `frappe.qb`: Frappe's way to build database queries in Python instead of writing SQL text. |
| Server Script / Client Script | Python or JavaScript saved in the database from the Desk, not in Git unless exported. |
| Fixtures | Database records (Custom Fields, Property Setters and so on) exported into the app so they are in Git. Imported again on every migrate. |
| Model sync | The step of migrate that applies DocType JSON changes to the database, between `[pre_model_sync]` and `[post_model_sync]` patches. |
| Permlevel | A permission level on a field. Roles get read/write per level, and Frappe enforces it on the server. |
| User Permission | A record that limits a user to certain values of a Link (for example one company). Applied by `get_list`, not by `get_all` or Query Builder. |
| Commit | Saving database changes for good. Before a commit, changes can still be undone. |
| Savepoint | A marker inside a transaction that lets you undo only the work done after it. |
| Mass assignment | Copying everything the browser sent straight into a document, so a user can set fields they shouldn't. |
| Monkey-patch | Replacing a Frappe function while the system is running, by assigning a new function to it. |
| N+1 query | Running one database query per row inside a loop, instead of one query for all rows. |
| Deadlock | Two saves each waiting for a record the other has locked. The database cancels one of them. |
| HMAC | A signature made with a shared secret, sent with a webhook so the receiver can check who sent it. |
| Semgrep | A tool that searches code for patterns. Frappe and Promantia rules for it run in CI. |
| SLE / GL Entry / Bin | Stock Ledger Entry, General Ledger Entry, and the stock balance per item and warehouse. |
| Index | A database lookup structure that makes filtering on a column fast. |
| DRY | Don't Repeat Yourself: each rule or piece of code lives in one place. |

## Appendix C. Project CLAUDE.md template

Copy this to the root of each project repository and fill in the `{{…}}` values. Below the commands, add the rules from this document that matter most for the project, or link to this document.

````markdown
# CLAUDE.md

## Stack
- Frappe: {{FRAPPE_VERSION}} | ERPNext: {{ERPNEXT_VERSION}} | Other apps: {{HRMS / INDIA_COMPLIANCE / ...}}
- Supported Frappe range (pyproject.toml): {{e.g. >=15.0.0,<17.0.0}} | Branches: {{version-15 / version-16}}
- App: {{APP_NAME}} | Bench: {{BENCH_PATH}} | Dev site: {{SITE}} | Test site: {{TEST_SITE}} | Prod: {{PROD_SITE}}
- Python {{PY_VERSION}}, Node {{NODE_VERSION}}
- Use only APIs that exist in the version above. Unsure? Read apps/frappe / apps/erpnext. Don't guess.

## Commands
bench --site {{SITE}} migrate                    # always pass --site
bench build --app {{APP_NAME}}
bench --site {{TEST_SITE}} run-tests --app {{APP_NAME}}
bench --site {{TEST_SITE}} run-tests --doctype "<DocType>"
bench --site {{TEST_SITE}} run-tests --module <dotted.path.test_x> --test <test_name>
bench --site {{SITE}} export-fixtures --app {{APP_NAME}}
pre-commit run --files <changed files>
- Tests only on {{TEST_SITE}} (needs set-config allow_tests true once). Never on the dev site.
- Ask before reinstall, drop-site, restore or any --force. Never run anything on {{PROD_SITE}}.
- bench start only in the background, and only if not already running.

## Skills
- npx skills add frappe/skills --skill frappe-app-dev --skill frappe-code-review --skill fix-issue --skill ship-it
- frappe-app-dev for how-to. frappe-code-review before every PR. /fix-issue for bug tickets.
  /ship-it to get a branch to a merge-ready PR.
- If a skill conflicts with this file or {{FRAPPE_VERSION}}, this file wins.

## Rules
- Follow the Promantia Frappe / ERPNext Coding Standards (v1.3).
- Follow every rule marked v17 (Section 20.2) in new and changed code.
- Done = migrate clean + tests pass + pre-commit + semgrep pass. Run them, don't assume.

## Git
- Repository: {{REPO_NAME}} (<privacy>-<client>-<project> or <privacy>-frappe-<project>)
- Branches: develop (default) -> preprod -> master. No direct pushes; PRs only.
- Work branches: feature/<ticket-id>-<desc>, bugfix/<ticket-id>-<desc>, hotfix/<version>-<desc>
- Conventional commits: fix: ..., feat: ... | Add a CHANGELOG.md entry under Unreleased.
- Never commit site_config.json, keys or .env.
````
