# Promantia Frappe / ERPNext Coding Standards, version 1.2 (2 December 2026)

Full text of the standards, converted from the Word original. Owner: Promantia ERPNext team. Applies to all custom Frappe apps, DocEvent overrides, client scripts and Server Scripts that Promantia builds or maintains.

Search this file by rule ID (for example `SEC-06`) or by section number.

## Contents
- 1. About this document
- 2. The five main rules
- 3. Python controllers and DocEvents
- 4. JavaScript client scripts
- 5. Customisations
- 6. Database and queries
- 7. Saving data safely (transactions)
- 8. Performance
- 9. Security
- 10. ERPNext: stock, accounting and numbers
- 11. Function design and keeping old code working
- 12. Integrations
- 13. Error messages and logging
- 14. Code quality and repeated code
- 15. DocTypes, schema changes and patches
- 16. Testing
- 17. Formatting, Git and pull requests
- 18. Working on a project
- 19. Frappe behaviours that often cause bugs
- 20. Review checklist by area
- 21. Writing review comments
- Appendix A. Pull request checklist
- Appendix B. Glossary
- Appendix C. Project CLAUDE.md template

## 1. About this document

This document lists the rules we follow when we write and review Frappe and ERPNext code. Developers use it while coding. Reviewers use it to check pull requests.


### 1.1 What it covers

- Custom Frappe apps: DocTypes, controllers, hooks.py, DocEvent overrides, whitelisted APIs, reports, patches and background jobs.
- Client-side code: DocType .js files and Client Scripts.
- Things stored in the database: Server Scripts, Custom Fields, Property Setters, Workflows, Notifications and Print Formats.
- Integrations with other systems, including e-mail.
- How we work on a project: commands, Git, and AI coding assistants (Section 18).

### 1.2 Rule levels

| Level | Meaning | In a pull request |
|---|---|---|
| MUST | Always follow. Breaking it causes wrong data, a security hole or code that is hard to maintain. | Blocks the merge. An exception needs written approval from the technical lead in the PR. |
| SHOULD | Follow unless you have a good reason. | Reviewer comments. Fix it, or explain why not. |
| AVOID | A bad pattern. Only allowed in the case named in the rule (for example, a background job). | Explain in the PR why it is needed. |


### 1.3 The project's own rules come first

Some client repositories have their own coding rules (in CLAUDE.md, .pre-commit-config.yaml, pyproject.toml, .eslintrc or .editorconfig). If a project rule differs from this document, follow the project rule. Read those files before you start. For example, one project does not allow helper names that start with _, even though this document prefers them.


### 1.4 Rule IDs

Every rule has an ID, such as PY-03 or SEC-07. Use the ID in review comments so the author can look up the rule and the reason behind it.


## 2. The five main rules

These apply to every change. Reviewers check them first.

| # | Rule | Why |
|---|---|---|
| 1 | Controller methods first. Write lifecycle methods (Python) and standard events (JS) first, in the order Frappe runs them. Put helper functions after them. | Anyone can see what runs, and in what order, without jumping around the file. |
| 2 | Business logic goes in Python, not JavaScript. JS only handles the screen: showing or hiding fields, filters, buttons and calling server methods. | Documents created through the API, data import or integrations never run JS. A rule that lives only in JS does not protect anything. |
| 3 | Every customisation can be switched off. Each override and notification has an on/off setting. When it is off, the system works like standard Frappe/ERPNext. | Users can turn off a broken customisation without a new release, and upgrades stay safe. |
| 4 | Translate every message the user sees: _("") in Python, __("") in JS. | Works on sites in other languages, and messages stay consistent. |
| 5 | Do not use old (deprecated) APIs: no cur_frm, $c_obj(), get_query (use set_query) or add_fetch. Use only APIs that exist in the project's Frappe version. | Old APIs break after upgrades. APIs from a newer version fail on the client's site. |

When reviewing, think in this order: is it correct, is it secure, is it easy to maintain. The worst bug is one that quietly saves wrong stock or accounting data without any error. Be extra careful with accounting, stock and tax code.


## 3. Python controllers and DocEvents


### 3.1 How to lay out a DocType class

| ID | Level | Rule |
|---|---|---|
| PY-01 | MUST | Write controller (lifecycle) methods first, in the order Frappe runs them (see 3.2), under # --- Controller Methods ---. No helper goes above them. |
| PY-02 | MUST | Put helpers after the controller methods. Group them by the controller that calls them, under # --- <Controller> Utils ---. |
| PY-03 | MUST | Put @frappe.whitelist() methods at the end, under # --- Whitelisted Methods ---. |
| PY-04 | SHOULD | Start helper names with _ when only this class uses them. Leave out the _ when JS, other modules or a whitelisted method call them. |
| PY-05 | SHOULD | Keep controller methods short. They should mostly call well-named helpers. |
| PY-06 | MUST | A function that calls another function sits above it, so the file reads from top to bottom. |

```
class PurchaseOrderAmendment(Document):
    # --- Controller Methods ---
    def before_validate(self):
        self._set_purchase_order_doc()
        self._update_total()
```

```
    def validate(self):
        self._prepare_changes()
        self._apply_changes_to_purchase_order()
```

```
    # --- Before Validate Utils ---
    def _set_purchase_order_doc(self):
        self.purchase_order_doc = frappe.get_doc(PURCHASE_ORDER, self.purchase_order)
```

```
    def _update_total(self):
        self.total = sum(flt(item.rate) * flt(item.qty) for item in self.items)
```

```
    # --- Validate Utils ---
    def _prepare_changes(self): ...
    def _apply_changes_to_purchase_order(self): ...
```

```
    # --- Whitelisted Methods ---
    @frappe.whitelist()
    def get_purchase_order_details(self):
        return frappe.get_doc(PURCHASE_ORDER, self.purchase_order)
```


### 3.2 The order Frappe runs controller methods

| Action | Before saving to the database | After saving to the database |
|---|---|---|
| New document (first save) | before_insert → before_validate → validate → before_save | after_insert → on_update → on_change |
| Save an existing document | before_validate → validate → before_save | on_update → on_change |
| Submit | before_validate → validate → before_submit | on_update → on_submit → on_change |
| Cancel | before_cancel | on_cancel → on_change |
| Update after submit | before_update_after_submit | on_update_after_submit → on_change |

Watch out: On submit, the document is already marked as submitted before on_submit runs. If your on_submit code catches an error and carries on, the document stays submitted with only part of its work done. Also, saving a submitted document does not run validate.


### 3.3 What to do in each hook

| ID | Level | Rule |
|---|---|---|
| PY-25 | MUST | Checks go in validate. Side effects (creating other documents, sending messages) go in on_submit / on_update. |
| PY-26 | MUST | In validate and before_* hooks, just set self.field = value; Frappe saves it. In on_* and after_* hooks, the row is already saved, so use self.db_set("field", value). |
| PY-27 | MUST | Never call doc.save() on the same document inside its own hooks. It runs all the hooks again. |
| PY-28 | MUST | Use the doc passed into the hook. Don't load the same document again from the database. |
| PY-29 | MUST | Keep validate light: no database calls inside loops there. |


### 3.4 DocEvent files (hooks on standard DocTypes)

| ID | Level | Rule |
|---|---|---|
| PY-07 | MUST | Name each handler after its event (validate, on_submit, before_save …) and use def <event>(doc, method=None):. |
| PY-08 | MUST | Lay out the file as: # --- Imports ---, # --- Controllers --- (events in run order), # --- <Event> Helpers ---, # --- Whitelisted Methods ---. |
| PY-09 | SHOULD | Use one file per standard DocType, in a folder such as overrides/ or doc_events/, and register it in hooks.py. |

```
# --- Imports ---
import frappe
from frappe import _
```

```
# --- Controllers ---
def validate(doc, method=None):
    validate_budget_not_exceeded(doc)
```

```
def on_submit(doc, method=None):
    notify_insufficient_stock(doc)
```

```
# --- On Submit Helpers ---
def notify_insufficient_stock(doc):
    if not is_notification_enabled("insufficient_stock"):
        return
    ...
```

```
# --- Whitelisted Methods ---
@frappe.whitelist(methods=["POST"])
def update_item_quantities(material_request: str, updated_items: list): ...
```


### 3.5 Functions and good Python habits

| ID | Level | Rule |
|---|---|---|
| PY-10 | SHOULD | A function does one job. If it is longer than about 10 lines or has many indent levels, split it. Over 50 lines needs a reason. Over 100 lines must be split. |
| PY-11 | SHOULD | Keep files under about 300 lines. Split by purpose. Files over 1,000 lines must be split. |
| PY-12 | MUST | Do not nest more than 4 levels deep. Return early instead of stacking if/else blocks. |
| PY-13 | SHOULD | Put long and/or conditions on separate lines. Use variable names that say what they mean. |
| PY-14 | MUST | Never use a list or dict as a default argument (def f(x=[])). Use None and create it inside. |
| PY-15 | MUST | Do not add or remove items from a list or dict while looping over it. Loop over a copy instead. |
| PY-16 | MUST | No global and no changeable data stored at module or class level. It is shared by every request. |
| PY-17 | SHOULD | Add type hints to public and whitelisted functions. No import *. Remove unused imports, functions, classes and unreachable code. |
| PY-18 | SHOULD | Prefer functions that return a value over functions that change what you pass in. If a function changes its input, its name should say so. |
| PY-19 | SHOULD | Write simple code. A plain 4-line loop is better than a clever one-liner. Don't create a shared helper until you need the same code in at least two places. |
| PY-20 | MUST | Convert values before comparing them (cint, flt, getdate). Comparing a string with a date or number silently gives the wrong answer. |
| PY-21 | MUST | Never assume a database read found something. Check for None or empty before using the result. |
| PY-30 | SHOULD | A function takes at most about 5 parameters. Add new ones at the end as keyword arguments with a None default. |
| PY-31 | MUST | Don't use built-in names as variable names (list, filter, type, id, …). |
| PY-32 | SHOULD | Build long strings with "".join() or a list, not += inside a loop. |
| PY-33 | MUST | DocType names in Title Case (Delivery Handover); field names in snake_case (delivery_date). |


### 3.6 Comments

| ID | Level | Rule |
|---|---|---|
| PY-22 | SHOULD | Comments explain why, not what. Keep them short. Don't describe code that is already clear. |
| PY-23 | MUST | Don't leave commented-out code. Git already keeps the history. |
| PY-24 | SHOULD | Keep docstrings short. Use type hints instead of describing types in words. |


## 4. JavaScript client scripts


### 4.1 How to lay out a form script

| ID | Level | Rule |
|---|---|---|
| JS-01 | MUST | Order: constants, then frappe.ui.form.on("DocType", {…}) with // --- Standard Events ---, // --- Field Change Events ---, // --- Helper Functions ---, then child table events. |
| JS-02 | MUST | Standard events in run order: setup → onload → onload_post_render → refresh. |
| JS-03 | MUST | Put helpers inside the parent form's frm.events and call them with frm.events.helper(frm, …), also from child table events. |
| JS-04 | MUST | Use the frm parameter. Never use cur_frm. |

```
const CHECKLIST_TABLES = ["check_list_contracts", "check_list_scope"];
```

```
frappe.ui.form.on("Delivery Handover", {
    // --- Standard Events ---
    setup(frm) {
        frm.set_query("customer", () => ({ filters: { disabled: 0 } }));
    },
    refresh(frm) {
        frm.events.update_buttons(frm);
    },
```

```
    // --- Field Change Events ---
    po_available(frm) {
        frm.events.update_work_type(frm, true);
    },
```

```
    // --- Helper Functions ---
    update_buttons(frm) { ... },
    update_work_type(frm, set_value) { ... },
});
```

```
// --- Child Table Events ---
frappe.ui.form.on("Milestone Item", {
    end_date(frm, cdt, cdn) { frm.events.update_duration(frm, cdt, cdn); },
});
```


### 4.2 What JS may and may not do

| ID | Level | Rule |
|---|---|---|
| JS-05 | MUST | No business logic in JS: no calculations that save values, no validations, no tax or rate logic. Call a server method instead. |
| JS-06 | AVOID | validate and before_save events in JS. Put the check in the Python controller. |
| JS-07 | MUST | If a rule protects data, it must also be checked on the server. A JS check alone is not enough. |
| JS-08 | MUST | Set link filters with frm.set_query inside setup. Do not use get_query. |
| JS-09 | MUST | When you set default values in onload, check frm.is_new() first. onload also runs after a reload and would overwrite saved values. |
| JS-10 | SHOULD | Use async/await for server calls instead of nested callbacks. Never use async: false. |
| JS-11 | MUST | Do not call the server once per row (frappe.call or frappe.db.get_value inside forEach). Fetch the data for all rows in one call. |
| JS-12 | SHOULD | Call frm.refresh_field once after a loop, not inside it. |
| JS-13 | SHOULD | Use set_df_property to hide fields or make them read-only, mandatory or change options. Keep each field handler to one job. |
| JS-14 | MUST | Wrap every message in __(), with placeholders: __("Cannot delete Milestone {0}", [no]). |
| JS-15 | MUST | Never put user-typed text straight into the page HTML. Escape it first, to prevent script injection (XSS). Don't “fix” it by stripping characters. |
| JS-16 | MUST | Call a document's own method with frm.call("method"). Use frappe.call with a dotted path only for module-level functions. Every call must point to a real whitelisted method. |


## 5. Customisations


### 5.1 Every customisation must have an off switch

| ID | Level | Rule |
|---|---|---|
| CUS-01 | MUST | Every override, every hook that changes standard behaviour, and every custom notification has an on/off setting, in a client Settings DocType or an existing settings page. |
| CUS-02 | MUST | When the setting is off or missing, the code stops early and standard behaviour runs. |
| CUS-03 | MUST | Test each customisation twice: with the setting on, and with it off. |
| CUS-04 | SHOULD | Where it makes sense, allow the setting per company instead of for the whole site. |
| CUS-05 | MUST | List every override in one place (for example CUSTOMIZATIONS.md): what it changes, why, which setting controls it, and what happens when it is off. |
| CUS-06 | MUST | Do not write company, warehouse, account, naming series, role, user names or e-mail addresses in code. Read them from settings. |

```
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
| Settings only (Custom Field, Property Setter, Workflow, Notification) | No code is needed. | Export it to fixtures, filtered by module or name, so it is in Git. |
| doc_events hook | You want to add steps when a standard document is saved, submitted or cancelled. | Best choice when code is needed. |
| override_doctype_class | You must change a standard controller method. Use sparingly. | Inherit the standard class and call super(). Never replace a whole core controller. Check if another app already overrides the same DocType (5.3). |
| override_whitelisted_methods | You must change a standard API endpoint. | Keep it small and fall back to the original. |
| Editing, monkey-patching or copying core code | Never. | Copied code stops getting Frappe's bug fixes, and patches break silently on upgrade. |


### 5.3 Override mistakes that have caused real bugs

| ID | Level | Rule |
|---|---|---|
| CUS-07 | MUST | `override_doctype_class` replaces, it does not combine. If two apps override the same DocType, only the app installed last wins. Example: a custom Payment Entry class silently removed the HRMS one. Always extend the class that is actually in use. |
| CUS-08 | MUST | `override_whitelisted_methods` only changes API calls from the browser. Python code that calls the original function still gets the original. |
| CUS-09 | MUST | When working on an existing app, check for monkey-patches already there (in each app's __init__.py and files loaded by hooks.py) before you say “this uses standard code”. Plan to remove them. |
| CUS-10 | MUST | If one custom app imports another, list it in required_apps. |
| CUS-11 | MUST | Never edit, monkey-patch or copy core files. Use doc_events, override_doctype_class (sparingly), Custom Fields, Property Setters and fixtures. |


### 5.4 hooks.py

| ID | Level | Rule |
|---|---|---|
| HK-01 | MUST | No duplicate keys in scheduler_events (or any other dictionary). The second one silently replaces the first, and that job never runs. |
| HK-02 | MUST | Avoid "*" doc_events: they run for every DocType, including GL Entry and Stock Ledger Entry. If you must use one, check the DocType on the first line and return early. |
| HK-03 | SHOULD | Keep entries grouped, with a short comment naming the setting that controls each override. Put hook code in its own files (overrides/, tasks.py). |
| HK-04 | SHOULD | Load form code with doctype_js, not app_include_js, so it only loads where needed. |
| HK-05 | MUST | Hooks on busy core DocTypes (Sales Invoice, Stock Entry, GL/Stock Ledger Entry, "*") run on every save. Keep them light, with no queries in loops. Move heavy work to frappe.enqueue. |


### 5.5 Notifications

| ID | Level | Rule |
|---|---|---|
| NT-01 | MUST | Use the standard Notification DocType when you can. It already has an on/off switch. |
| NT-02 | MUST | A notification written in code has its own on/off setting with a clear label. Turning it off stops it completely. |
| NT-03 | MUST | Get recipients from roles, document fields or settings. Never type e-mail addresses into code, and never send to an address that an API caller gives you. |
| NT-04 | MUST | Let e-mails go through the queue. frappe.sendmail(..., now=True) inside a hook sends at once and also saves (commits) everything done so far, even if the save fails later. |


### 5.6 Customisations stored in the database

| ID | Level | Rule |
|---|---|---|
| DB-01 | MUST | Export Server Scripts, Client Scripts, Workflows, Custom Fields, Property Setters, Notifications and Reports that a feature needs into the app (fixtures), so they are in Git. |
| DB-06 | MUST | Always filter fixtures by module or name. Never export all Custom Fields or all Property Setters: you would ship other apps' and the client's changes too. |
| DB-02 | MUST | An API Server Script can be called by any logged-in user, including portal users. It must check the user's role (frappe.only_for) before doing anything. |
| DB-03 | MUST | No passwords or lists of people written inside Server Scripts. |
| DB-04 | MUST | Disable or delete one-time clean-up scripts after they have run. |
| DB-05 | SHOULD | If a Server Script grows beyond a few lines, move it into the app, where it can be reviewed and tested. |


## 6. Database and queries


### 6.1 Which function to use

| You need | Use |
|---|---|
| One full document with its tables | frappe.get_doc |
| One or a few fields | frappe.db.get_value (get_cached_value for masters that rarely change) |
| Check if a record exists / count records | frappe.db.exists / frappe.db.count |
| A list in a user-facing API | frappe.get_list (checks permissions) |
| A list in server-side logic only | frappe.get_all (no permission check) |
| Anything more: joins, totals, OR conditions, sub-queries, updates, deletes | frappe.qb (Query Builder): frappe.qb.get_query(...) where the project's Frappe version has it, otherwise frappe.qb.DocType(...) |
| Update a field after the document is saved | self.db_set in the document's own post-save hooks (see SQL-05) |
| Delete one document | frappe.delete_doc, not get_doc().delete() |


### 6.2 Always use Query Builder

| ID | Level | Rule |
|---|---|---|
| SQL-01 | MUST | Every query beyond a simple ORM call goes through frappe.qb. No new frappe.db.sql, unless Query Builder truly cannot express it (for example a CTE). Then use %s parameters and add a comment explaining why. |
| SQL-02 | MUST | Never build SQL with f-strings, .format(), % or +. That allows SQL injection. |
| SQL-11 | MUST | Use functions from frappe.query_builder.functions (Sum, Count, IfNull, Coalesce) and Case from frappe.query_builder, not SQL text. No raw strings in .where(), and never put user input into Field() or DocType(). |
| SQL-04 | SHOULD | If you are already changing lines with raw SQL, convert them to Query Builder. Don't rewrite untouched code in the same PR. |
| SQL-03 | MUST | In script reports, filters come from the user. Never paste them into SQL text. |
| SQL-12 | MUST | Query Builder, get_all, get_value, exists and count all skip permissions. In user-facing APIs, check permission first and read lists with get_list. |

```
from frappe.query_builder.functions import Sum
```

```
si = frappe.qb.DocType("Sales Invoice")
rows = (
    frappe.qb.from_(si)
    .select(si.customer, Sum(si.grand_total).as_("total"))
    .where((si.docstatus == 1) & (si.company == company))
    .groupby(si.customer)
).run(as_dict=True)
```


### 6.3 Other database rules

| ID | Level | Rule |
|---|---|---|
| SQL-05 | MUST | frappe.db.set_value and db_set skip validation and hooks. Use self.db_set() only inside the document's own on_* / after_* hooks. Anywhere else, never use them for a status or state change: load the document and save it. |
| SQL-06 | MUST | Never pass a name or filter that could be None or empty to set_value or db.delete. It changes or deletes every row, and get_value returns a random row. Note: ["in", [""]] also matches empty (NULL) values. |
| SQL-13 | MUST | Bulk delete with Query Builder or frappe.db.delete only when the DocType has no on_trash / after_delete hooks, child tables or links to clean up. Bulk delete skips all of them. |
| SQL-07 | MUST | Add indexes in code (search_index or a patch), never by hand on the server. Every column you filter on in a big table needs one. |
| SQL-08 | MUST | Let the database do totals and counts (Query Builder Sum, Count). Don't fetch all rows to add them up in Python. Never use len(frappe.get_all(...)) to count. |
| SQL-09 | MUST | In user requests, always limit queries: no limit=0, no fields=["*"]. Add a date range for tables that keep growing. |
| SQL-10 | SHOULD | Replace get_value(a) or get_value(b) with one query where possible. |


## 7. Saving data safely (transactions)


### 7.1 When Frappe saves (commits) your changes

| Where the code runs | What happens |
|---|---|
| POST / PUT request | Saved if it finishes. Undone if an error is raised. |
| GET request | Undone at the end. Any writes in a GET request are lost. |
| Background or scheduled job | Saved if it finishes. If you catch an error and carry on, half-done work is saved. |
| Patch | Saved after it finishes. |
| Test | Undone after the test (on v14 and later). |
| frappe.db.after_commit | Runs only after the save succeeds. Good place for e-mails and API calls. |


### 7.2 Don't commit or roll back yourself

A commit in the middle of the work makes everything before it permanent. If a later step fails, you are left with half-saved data, for example a voucher without its GL entries.

| ID | Level | Rule |
|---|---|---|
| TX-01 | MUST | Don't call frappe.db.commit() or a full frappe.db.rollback() in controllers, doc_events, validate / on_submit hooks, whitelisted methods, reports or tests (it breaks the test rollback). Frappe commits and rolls back for you. |
| TX-11 | MUST | Writes lost in a GET request? Use @frappe.whitelist(methods=["POST"]), not a commit. |
| TX-12 | MUST | A background job needs data written in this request? Use frappe.enqueue(..., enqueue_after_commit=True), not a commit. |
| TX-13 | MUST | Need to undo only part of the work? Use frappe.db.savepoint() and frappe.db.rollback(save_point=...), not a full rollback. |
| TX-02 | MUST | No bare except:, no except: pass, and no broad except Exception outside the entry points in 7.3. Catch specific errors and log them. |
| TX-14 | MUST | Don't put frappe.throw inside a try/except Exception. The except swallows the error and the save carries on. |
| TX-03 | MUST | No calls to other systems and no instant e-mails while a document is being saved. Use frappe.enqueue(..., enqueue_after_commit=True) or frappe.db.after_commit. |
| TX-04 | MUST | Never submit a document with its checks skipped. A submitted document with no stock or accounting entries is a serious bug. |


### 7.3 When a commit is allowed

Only in background jobs, patches and the entry points below. Always add a comment saying why.

| ID | Level | Rule |
|---|---|---|
| TX-15 | MUST | Big batch work: commit every N records, so one failure doesn't lose everything and locks stay short. Wrap each batch in try/except: on failure rollback(), then frappe.log_error(), then continue or stop on purpose. |
| TX-16 | MUST | External calls that move money or can't be undone (bank payments, e-invoice, GST): run them in a background job. Commit an “initiated” state first and check it before sending, so a retry can never send twice. |
| TX-17 | MUST | Scheduler and enqueued jobs: these are the only place for a broad except Exception. Call frappe.db.rollback() first (a caught error is not rolled back automatically, so the partial work would be saved), then frappe.log_error(). |
| TX-18 | MUST | `after_install` / `after_migrate`: catch the error, add context to the message, and raise it again, so install or migrate fails loudly. |


### 7.4 Locking and duplicates

| ID | Level | Rule |
|---|---|---|
| TX-05 | MUST | “Check if it exists, then insert” is not safe: two users can both insert. Use a unique index in the database. |
| TX-06 | MUST | When you read a value, change it and write it back, lock it first (for_update=True) or update it in one statement (x = x + 1). Never make IDs with MAX()+1. |
| TX-07 | MUST | A locking query must filter on an indexed column. Otherwise it locks the whole table. |
| TX-08 | SHOULD | Lock records in the same order everywhere (for example parent before child). Different orders cause deadlocks. |
| TX-09 | MUST | Do not change another document's table with raw queries. Use that document's own functions. |


### 7.5 Background and scheduled jobs

| ID | Level | Rule |
|---|---|---|
| BG-01 | MUST | Move any work that may take more than a few seconds to frappe.enqueue(..., queue="long") or frappe.enqueue_doc. The short and default queues stop a job after 300 seconds; long allows 1,500. |
| BG-02 | MUST | Make batches small enough to finish well before the time limit. A job that runs out of time is stopped halfway. |
| BG-03 | MUST | Running a job or API call twice with the same data must not create duplicates. Store the external reference with a unique index and check it. |
| BG-04 | SHOULD | Pass the data a job needs as arguments. |

Note: Stock balances (Bin), stock ledger, GL entries and naming series are busy tables in standard ERPNext. Don't add extra load to them, for example by saving Bins inside a loop. Warehouse, Account and Cost Center are tree DocTypes. A record placed under the wrong parent (for example another company's) can make every posting slow and has caused deadlocks in production.


## 8. Performance


### 8.1 Speed targets

| Request | Target |
|---|---|
| Common reads (open a form, list, link search) | under 0.1 second |
| Other reads | under 1 second |
| Most saves and submits | under 5 seconds |
| Anything the user waits for | never more than 10 seconds. Use a background job instead |

Write hooks so they still work fast on documents with 500 to 1,000 rows. In user requests, never call the database inside a loop: fetch everything with one query, for example with ["in", names]. Background jobs may loop, but in batches.


### 8.2 Slow code patterns to avoid (P1–P15)

These are fine in a background job with a known, small amount of data. In a user request or a save/submit hook, fix them.

| ID | Pattern | Example | Fix |
|---|---|---|---|
| P1 | Database call inside a loop | get_doc, get_value, set_value, get_all, sql, exists inside a for loop | One query with ["in", names], then look up in a dict |
| P2 | Loop inside a loop | Looping over items, and for each item looping over all rows again | Put one side in a dict first |
| P3 | Searching a list inside a loop | x in some_list, list.index(), next(r for r in rows if …) for every row | Build a dict or set once |
| P4 | Saving inside a loop | .save(), .insert(), db.set_value, db_set for every row | One bulk update |
| P5 | Loading a full document for one field | frappe.get_doc(...).field | frappe.db.get_value / get_cached_value |
| P6 | Loading the same document many times | get_doc of the same record in several helpers, or reloading the doc a hook already received | Load once and pass it on |
| P7 | Adding up in Python | Fetch rows, then sum() / len() | Query Builder Sum / Count |
| P8 | Query with no limit | No filters, limit=0, fields=["*"] | Add filters, a limit and named fields |
| P9 | Two queries where one will do | get_value(a) or get_value(b) | One query with OR |
| P10 | Slow check first | Database call before a quick check in the same if | Put the quick check first |
| P11 | Changing a list while looping; list as default argument | for x in lst: lst.remove(…); def f(x=[]) | Loop over a copy; use None |
| P12 | Home-made cache | Storing values in frappe.flags, frappe.local or module dicts | @request_cache, @redis_cache, get_cached_* |
| P13 | JS: server call per row or on every refresh | frappe.call / frappe.db.get_value inside forEach, or async: false | One call for all rows |
| P14 | JS: refreshing inside a loop | refresh_field for every row | Refresh once after the loop |
| P15 | Filtering on a column with no index | A custom query filters on a column with no index | Add the index in code |


### 8.3 Caching

| ID | Level | Rule |
|---|---|---|
| PF-01 | MUST | Use Frappe's caches (@request_cache, @redis_cache, @site_cache, get_cached_doc, get_cached_value). Check which ones exist in the project's Frappe version. Never build your own cache in frappe.local or frappe.flags; it goes out of date and causes bugs. |
| PF-02 | SHOULD | Use @site_cache rarely; it uses server memory. Don't cache things that are already fast. |
| PF-03 | SHOULD | For slow code you cannot fix: first try to remove it, then run it less often, then cache it. |
| PF-04 | AVOID | Leaving debug frappe.log_error calls in code that runs often. |


## 9. Security


### 9.1 Whitelisted methods (APIs)

| ID | Level | Rule |
|---|---|---|
| SEC-01 | MUST | Every @frappe.whitelist() method checks permission before reading or changing data: frappe.has_permission(..., throw=True) or doc.check_permission(), ideally inside the controller method. Without a check, any logged-in user can call it. |
| SEC-02 | MUST | Add type hints to every parameter. Frappe v15 and later checks them, which blocks filter-list tricks such as {"key": ["!=", ""]} sent where you expect a plain string. On older versions, also check with isinstance. |
| SEC-03 | MUST | Declare the HTTP method: methods=["GET"] for reads, methods=["POST"] for writes. GET requests don't save their changes. |
| SEC-17 | MUST | Read lists with get_list, not get_all or plain Query Builder (they skip permissions, see SQL-12). |
| SEC-18 | MUST | No mass assignment. Never doc.update(frappe.form_dict) or pass **kwargs from the browser into a document. Set only the fields you allow. |
| SEC-04 | MUST | Think ten times before allow_guest=True. Return only the fields a guest needs, check the input, and add a rate limit. |
| SEC-05 | MUST | Don't let the caller choose the DocType, document name, filters, user or method to run unless you check it against an allowed list and check permissions. |
| SEC-06 | MUST | ignore_permissions=True is never used to skip checks on data the caller asked for. Use it only for system records (logs, internal documents, jobs), with a comment saying why. |
| SEC-07 | SHOULD | If the logic is about one document, make it a whitelisted method on the controller and call it with frm.call. Don't wrap it in a separate api.py function. |
| SEC-19 | MUST | Don't call frappe.client.* methods from server code. Use the ORM directly. |


### 9.2 Code execution and files

| ID | Level | Rule |
|---|---|---|
| SEC-08 | MUST | Never use eval or exec, and never run a method path sent by the browser. Use safe_eval / safe_exec only where really needed. |
| SEC-09 | MUST | Use the File DocType for files. If user input becomes part of a file path, make sure it cannot reach folders outside the site. Only call web addresses from an allowed list. |
| SEC-10 | MUST | Make files private unless they are meant to be public. Don't e-mail private files to addresses an API caller provides. |
| SEC-11 | MUST | Escape user input right before putting it into HTML, Jinja or JS. Print formats must not read data the viewer is not allowed to see. |
| SEC-12 | MUST | Portal pages and web forms require login where needed and check permissions before showing data. |


### 9.3 Passwords and personal data

| ID | Level | Rule |
|---|---|---|
| SEC-13 | MUST | Keep passwords and API keys in Password fields or site_config.json. Never put them in code, Data fields, fixtures or Server Scripts. |
| SEC-14 | MUST | Never write passwords, tokens or personal data to logs or error messages. |
| SEC-15 | MUST | Don't write your own encryption. Use what Frappe provides. |
| SEC-16 | MUST | If you find a security problem, tell the technical lead the same day. |


## 10. ERPNext: stock, accounting and numbers

| ID | Level | Rule |
|---|---|---|
| LED-01 | MUST | Never insert or change GL Entry, Stock Ledger Entry, Payment Ledger Entry or serial/batch rows directly. Go through the standard vouchers. To correct them, cancel and re-post. |
| LED-02 | MUST | Custom code that creates stock or accounting entries must use the standard ERPNext posting functions. |
| LED-03 | MUST | Check plus/minus signs on cancel, unit conversion, valuation rate and posting date for every custom posting. |
| LED-04 | MUST | Never skip standard stock, accounting or permission checks to make things faster. |
| LED-05 | MUST | Fail loudly rather than post wrong entries. Use assert for things that must always be true, for example total debit equals total credit. |
| LED-10 | MUST | Use Frappe's helpers: flt(x, precision), cint, getdate, nowdate, now_datetime. Round money with the field's precision. Never compare raw floats. Never use datetime.now(); it ignores the site's time zone. |
| LED-11 | MUST | Never hard-code company, accounts, warehouses or naming series. Respect company, currency and fiscal year. |
| LED-06 | MUST | Custom budget or allocation logic stays correct when a document is amended or cancelled, and is protected when two users save at the same time (TX-06). |
| LED-07 | SHOULD | Turn on track_changes for custom financial DocTypes. |
| LED-08 | MUST | When you create one document from another (for example Sales Invoice from Sales Order), pricing rules run again unless “Maintain Same Rate” is on. Don't assume the rate stays the same. |
| LED-09 | MUST | Test code that writes GST or e-invoice fields with the India Compliance settings both on and off. |


## 11. Function design and keeping old code working

| ID | Level | Rule |
|---|---|---|
| API-01 | SHOULD | A function's name and parameters should tell the reader what it does. A get_ function should not save anything; a validate_ function should only check and raise errors. |
| API-02 | MUST | Don't write one function that accepts many different input types (string, dict, list or None). Write separate functions. |
| API-03 | MUST | Add new parameters at the end, as keyword arguments with a None default, so existing callers keep working. |
| API-04 | MUST | When you rename a function, keep the old name as a small wrapper. Removing functions or fields, changing parameter order, adding required parameters or moving files breaks other code. |
| API-05 | MUST | Don't quietly change what an existing function does. Other code depends on it. |
| API-06 | SHOULD | Prefer hooks and settings over overriding code. |
| API-07 | SHOULD | Reuse and improve a shared helper instead of copying it. |


## 12. Integrations

Every connection to another system, including e-mail, must answer these twelve questions. Write the answers in the integration's design note. Reviewers check them.

| # | Topic | What we need |
|---|---|---|
| 1 | Purpose | Which system owns each piece of data. |
| 2 | Direction and trigger | In or out, and what starts it (hook, scheduler, button or API). Run it in the background when it is called during a save. |
| 3 | Data mapping | No fixed values in code. Handle units, quantities, dates, time zones and taxes clearly. Check incoming data before using it. |
| 4 | Saving | No external calls while a document is being saved. Send after the save succeeds. For payments, e-invoice and GST, commit an “initiated” state first (TX-16). |
| 5 | No duplicates | Store the other system's reference with a unique index. Sending the same message twice must not create two records. |
| 6 | Errors | Retry when it fails. Don't hide errors. Show failures to users and give them a way to retry. |
| 7 | Order and overlap | Handle messages arriving out of order and jobs running at the same time. Batches fit within the queue time limit. |
| 8 | Login and keys | Check who is calling us. Store our keys for other systems in Password fields. |
| 9 | Logging | Log each call with a reference so it can be traced. No passwords or personal data in logs. |
| 10 | Timeouts | Set a timeout on every call. Reuse access tokens. No call per record inside a loop. |
| 11 | Matching | A regular check that both systems still agree. |
| 12 | Settings | URLs, test/live switch and company settings in a settings DocType. Clear behaviour when switched off. |


## 13. Error messages and logging

| ID | Level | Rule |
|---|---|---|
| ERR-01 | MUST | Error titles are specific. Never just “Error” or “Message”. |
| ERR-02 | MUST | Messages say what went wrong and where: the field, the row and the old → new value (for example “Row 3: Qty changed from 1 to 2”). |
| ERR-03 | MUST | Translate every message: frappe.throw(_("Cannot update a cancelled Material Request.")). |
| ERR-04 | MUST | No print(). Use frappe.logger() or frappe.log_error(title=…), which keeps the full error details. |
| ERR-05 | MUST | Tell the right people when something fails, for example when e-mail or an integration stops working. |
| ERR-06 | MUST | Log who did what and when for delete and admin actions. |


## 14. Code quality and repeated code


### 14.1 Size limits

| What | Aim for | Must fix when |
|---|---|---|
| Function length | Short, one job (about 10 lines) | over 100 lines (over 50 needs a reason) |
| Function parameters | about 5 or fewer | many more than 5 |
| File length | under about 300 lines | over 1,000 lines |
| Nesting depth | 4 levels or fewer | more than 4 |


### 14.2 Don't repeat yourself

| ID | Level | Rule |
|---|---|---|
| DRY-01 | MUST | No copied blocks of 6 or more lines. Move them into one shared function. Copies drift apart when a bug is fixed in only one of them. |
| DRY-02 | MUST | Each business rule lives in one place, in Python. Not in both JS and Python, and never only in JS. |
| DRY-03 | MUST | Lists like status → colour or state → role are defined once on the server and sent to the browser, not copied into JS. |
| DRY-04 | MUST | Account names, roles, warehouses and limits come from one settings record or one constants file, not typed in many places. |
| DRY-05 | SHOULD | One version of each helper (date ranges, lookups, e-mail building) across all modules and apps. |
| DRY-06 | SHOULD | If the same query appears in several places with small changes, make it one function with parameters. |
| DRY-07 | SHOULD | If several DocTypes need the same hook, register one shared function for each of them instead of copying it. |
| DRY-08 | AVOID | Copying standard reports or print formats. Copies miss Frappe's fixes. Extend or configure instead. |

Note: Small style problems are listed in review comments but don't block a merge. They block a merge only when they cause a real problem: slow code, a security hole, wrong results, or copies that have drifted apart.


## 15. DocTypes, schema changes and patches

| ID | Level | Rule |
|---|---|---|
| SCH-01 | MUST | New DocType: write its JSON and let migrate create it. Don't create DocType folders by hand with mkdir. |
| SCH-07 | MUST | If you edit a DocType JSON file by hand, update its modified timestamp. Otherwise migrate skips it. |
| SCH-02 | MUST | Field and DocType changes sync through migrate. Existing data that must change needs a patch in patches.txt: new defaults on Single DocTypes, field type changes, new required or unique fields, renamed or moved data. |
| SCH-03 | MUST | Patches must be safe to run twice, run after the fields they use exist, and live in the app that owns the change. |
| SCH-04 | MUST | Every line in patches.txt points to a file that exists. |
| SCH-05 | MUST | Test patches on a site with real data. Patches always pass on empty tables. |
| SCH-06 | MUST | Always name the site in bench commands: bench --site <site> migrate, never just bench migrate. |


## 16. Testing

| ID | Level | Rule |
|---|---|---|
| TST-01 | MUST | Every PR includes tests for what it changes, covering about 85% of the changed lines. Stock, accounting and integration code always has tests. |
| TST-08 | MUST | Every new DocType gets real tests, not the empty stub: validation, permissions, submit and cancel. |
| TST-02 | MUST | Every non-trivial bug fix comes with a test that fails without the fix. |
| TST-03 | MUST | Tests give the same result every time: no random, freeze_time for dates. Create test data in setUp; don't depend on site data or on other tests. |
| TST-04 | MUST | Use the test base class for the project's Frappe version (table below). |
| TST-09 | MUST | Run tests only on the test site (enable it once with bench --site <test-site> set-config allow_tests true). Never on the dev site. Never commit inside a test. |
| TST-05 | MUST | If you had to change an old test's assertions to make your PR pass, explain why in the PR. It often means you broke something. |
| TST-06 | MUST | CI runs the tests and linters on every PR, and they must pass. |
| TST-07 | MUST | Test each customisation with its setting on and off (CUS-03). |

| Frappe version | Test base class | Clean-up |
|---|---|---|
| v16 and later | IntegrationTestCase (needs the database) or UnitTestCase (pure logic) | Automatic rollback |
| v14, v15 | FrappeTestCase | Automatic rollback |
| v13 | unittest.TestCase | Clean up yourself in tearDown |


## 17. Formatting, Git and pull requests

| ID | Level | Rule |
|---|---|---|
| FMT-01 | MUST | The project's formatter and linters pass (ruff / black / isort for Python, eslint / prettier for JS). Run pre-commit run --files <changed files>. |
| FMT-02 | SHOULD | Indent with tabs (ERPNext style) unless the project says otherwise. Keep indentation the same throughout a file. |
| FMT-03 | SHOULD | Match the naming and style of the code around you. |
| FMT-04 | MUST | Keep diffs small and focused. Unrelated changes go in separate commits and PRs. |
| FMT-05 | MUST | Never commit site_config.json, passwords, keys or .env files. |
| FMT-06 | SHOULD | When you switch off a linter warning, add a comment saying why. |
| FMT-07 | MUST | Branch names: feat/<description> or fix/<description>. Commit messages follow Conventional Commits: feat: ..., fix: .... |
| FMT-08 | MUST | Done means: migrate runs clean, tests pass and pre-commit passes. Run them; don't assume. |


## 18. Working on a project


### 18.1 How to work

- Read how the app already does something before you add to it. Match its patterns and style.
- Use only APIs that exist in the project's Frappe and ERPNext versions. If unsure, read the code in apps/frappe or apps/erpnext. Don't guess.
- If a change touches more than about 3 files, write a short plan and confirm it first.
- Unsure about business logic or the client's process? Ask. Don't invent it.
- Bug fix: reproduce it first, fix the cause rather than the symptom, and keep the diff small.

### 18.2 Commands and sites

```
bench --site <site> migrate                      # always pass --site
bench build --app <app>
bench --site <test-site> run-tests --app <app>
bench --site <test-site> run-tests --doctype "<DocType>"
bench --site <test-site> run-tests --module <dotted.path.test_x> --test <test_name>
bench --site <site> export-fixtures --app <app>
pre-commit run --files <changed files>
```

| ID | Level | Rule |
|---|---|---|
| WK-01 | MUST | Ask before reinstall, drop-site, restore or any --force. Never run anything on the production site. |
| WK-02 | MUST | Run bench start only in the background, and only if it is not already running. |


### 18.3 AI coding assistants (Claude Code)

| ID | Level | Rule |
|---|---|---|
| WK-03 | MUST | Every project has a CLAUDE.md at the repository root. It lists the stack (Frappe, ERPNext and other app versions, Python and Node versions), the app name, bench path, and the dev, test and production sites, plus the commands above. Appendix C has the template. |
| WK-04 | SHOULD | Install the Frappe skills and commit them to the repository: npx skills add frappe/skills --skill frappe-app-dev --skill frappe-code-review --skill fix-issue --skill ship-it. |
| WK-05 | SHOULD | Use frappe-app-dev for how-to questions, frappe-code-review before every PR, /fix-issue for bug tickets and /ship-it to get a branch to a merge-ready PR. |
| WK-06 | MUST | Skills target recent Frappe versions. If a skill conflicts with the project's CLAUDE.md or its Frappe version, CLAUDE.md wins. |


## 19. Frappe behaviours that often cause bugs

These have caused real bugs. Keep them in mind when writing and reviewing code.

| # | What Frappe does | What it means for you |
|---|---|---|
| 1 | override_doctype_class: only the app installed last wins. | Another app's override can silently disappear (CUS-07). |
| 2 | override_whitelisted_methods only changes browser/API calls. | Python code still calls the original (CUS-08). |
| 3 | Controller methods run first, then doc_events in app install order. | Don't assume your hook runs first or only once. |
| 4 | On submit, the document is marked submitted before on_submit runs. | Catching an error in on_submit can leave a half-finished submitted document. |
| 5 | Saving a submitted document skips validate. | Put checks in before_update_after_submit. |
| 6 | GET requests don't save their changes. | Use methods=["POST"] for writes, not a commit (TX-11). |
| 7 | A background job saves its work if it ends without an error, even after a caught error. | Roll back before logging in a job's except (TX-17). |
| 8 | frappe.throw inside try/except Exception is swallowed. | The save carries on as if nothing was wrong (TX-14). |
| 9 | sendmail(now=True) saves (commits) everything done so far. | Mail can go out for a save that later fails (NT-04). |
| 10 | API Server Scripts can be called by any logged-in user, even with GET. | They must check roles (DB-02). |
| 11 | db.set_value / db_set skip validation, hooks and permissions. | Only self.db_set in the document's own post-save hooks (SQL-05). |
| 12 | Query Builder, get_all, get_value, exists and count skip permissions; get_list checks them. | Use get_list in user-facing APIs (SQL-12). |
| 13 | Script report filters come from the user. | Never put them into SQL text (SQL-03). |
| 14 | Duplicate keys in scheduler_events overwrite each other; jobs stop after 300 seconds by default. | Jobs that never run, or stop halfway (HK-01, BG-02). |
| 15 | get_value and get_doc are not cached; get_cached_* are. | Use the cached ones for settings and masters. |
| 16 | Creating one document from another re-applies pricing rules. | Rates can change unless “Maintain Same Rate” is on (LED-08). |
| 17 | A None filter in set_value / db.delete matches every row; ["in", [""]] also matches NULL. | You can change or delete the wrong rows (SQL-06). |
| 18 | Hand-edited DocType JSON without a new modified value is skipped by migrate. | Your change never reaches the site (SCH-07). |
| 19 | Customisations saved only in the database differ between test and live sites. | Export them to the app as filtered fixtures (DB-01, DB-06). |
| 20 | Tree DocTypes (Warehouse, Account, Cost Center) lock the whole table when rebuilt. | A record under the wrong parent slows every posting and causes deadlocks. |


## 20. Review checklist by area

Use this table when reviewing a pull request or checking an existing app.

| Area | Rules | What to check |
|---|---|---|
| Layout | PY-01–09, JS-01–04 | Controller methods and events first and in run order; helpers below; whitelisted methods last. |
| Hooks | PY-25–29, HK-05 | Checks in validate; db_set only in post-save hooks; no doc.save() in own hooks; no reloading the doc. |
| Size | PY-10–12, PY-30, 14.1 | Long functions, long files, deep nesting, too many parameters. |
| Logic in JS | JS-05–07, DRY-02 | Calculations, frappe.throw, validate or before_save in JS files and Client Scripts. |
| Old APIs | Rule 5, JS-04, JS-08, JS-10 | cur_frm, $c_obj, get_query, add_fetch, async: false; APIs not in the project's version. |
| Messages | ERR-01–03, JS-14 | frappe.throw / msgprint without _() or __(); vague titles. |
| Customisation | CUS-01–11, NT-01–04 | Off switch on every override and notification; no monkey-patching or copied core code; super() called. |
| Hard-coded values | CUS-06, LED-11, DRY-04, DB-03 | Company, warehouse, account, naming series, role names or e-mail addresses in code. |
| Queries | SQL-01–13 | Query Builder, not raw SQL; no f-strings in SQL; get_list in APIs; no None filters; safe bulk deletes. |
| Saving data | TX-01–18 | commit() / rollback() outside allowed places; broad except; frappe.throw inside try; instant e-mails or API calls during a save. |
| Performance | P1–P15, PF-01–04 | Database calls, saves or list searches inside loops; server calls per row in JS. |
| Security | SEC-01–19 | Every whitelisted method: permission check, type hints, GET/POST declared, get_list, no mass assignment, ignore_permissions only for system records. |
| ERPNext | LED-01–11 | No direct ledger inserts; flt with precision; no datetime.now(); no raw float comparisons. |
| Errors | ERR-04–06, TX-02 | Bare except, except: pass, print(). |
| Python habits | PY-13–21, PY-31–33 | List defaults, shadowed built-ins, global, unused code, missing type hints, naming. |
| Schema, patches, fixtures | SCH-01–07, SQL-07, DB-06 | Patches safe to run twice; modified bumped; fixtures filtered; indexes in code. |
| Tests | TST-01–09 | Real tests for new DocTypes and non-trivial fixes; right base class; run on the test site; CI green. |
| Git and done | FMT-01–08 | Branch and commit names; small diff; migrate, tests and pre-commit actually run. |
| hooks.py | HK-01–05, CUS-10 | Duplicate keys, unchecked "*" events, heavy hooks on busy DocTypes, missing required_apps. |


## 21. Writing review comments


### 21.1 How serious is it?

| Severity | Examples | What happens to the PR |
|---|---|---|
| Critical | Security hole, wrong stock or accounting data, half-saved documents. | Blocked. Fix before merge. Tell the technical lead. |
| High | Frequent errors, deadlock risk, very slow saves. | Blocked. Fix before merge. |
| Medium | Problem only in some cases. | Fix in this PR, or create a ticket the reviewer agrees to. |
| Low | Small issue. | Fix if easy. |
| Style | Naming, formatting, comment wording. | Does not block. |


### 21.2 A good review comment

- Gives the rule ID and the file and line, for example SQL-02 at api.py:48.
- Says what can go wrong and for whom, not just that a rule was broken.
- Suggests a fix.
- Says whether the problem comes from our custom code or from standard Frappe/ERPNext. Don't blame custom code for standard behaviour.
- Never copies passwords or keys into the comment. Point to where they are instead.

## Appendix A. Pull request checklist

The author ticks these before asking for review. The reviewer confirms them.

- Controller methods and events come first, in run order; helpers below; whitelisted methods last.
- No business logic or checks in JS; everything works when the document is created through the API.
- Every override and notification has an on/off setting, falls back to standard, and is documented. No monkey-patching or copied core code.
- No company, warehouse, account, naming series, role, user or e-mail values in code.
- Queries use Query Builder, not raw SQL; no f-strings in SQL; no None or empty filters on update or delete.
- Whitelisted methods: permission check, type hints, GET or POST declared, lists read with get_list, no mass assignment, ignore_permissions only for system records.
- No commit() / rollback() outside jobs, patches and entry points; no broad except; no frappe.throw inside try; no instant e-mails or API calls during a save.
- No database calls, saves or list searches inside loops in user requests (P1–P15); no server call per row in JS.
- No direct GL / Stock Ledger inserts; flt with precision; no datetime.now().
- No passwords or keys in code, fixtures, logs or Data fields.
- All messages translated, clear, and show the field, row and old → new value.
- Schema changes have patches that are safe to run twice and were tested on real data; hand-edited JSON has a new modified; fixtures are filtered.
- Tests added for new DocTypes and non-trivial fixes; customisations tested with the setting on and off; run on the test site.
- No dead code: no commented-out code, unused imports or functions, print() or old APIs.
- Done: migrate clean, tests pass, pre-commit passes. Branch and commit names follow FMT-07.

## Appendix B. Glossary

| Term | Meaning |
|---|---|
| DocType | A Frappe data type: a table plus its form, permissions and Python controller. |
| Controller | The Python class for a DocType. Its methods run when a document is saved, submitted or cancelled. |
| DocEvent | A function in hooks.py doc_events that runs when another app's DocType is saved, submitted or cancelled. |
| Whitelisted method | A Python function marked @frappe.whitelist(), so the browser or API can call it. |
| Query Builder | frappe.qb: Frappe's way to build database queries in Python instead of writing SQL text. |
| Server Script / Client Script | Python or JavaScript saved in the database from the Desk, not in Git unless exported. |
| Fixtures | Database records (Custom Fields, Property Setters and so on) exported into the app so they are in Git. |
| Commit | Saving database changes for good. Before a commit, changes can still be undone. |
| Savepoint | A marker inside a transaction that lets you undo only the work done after it. |
| Mass assignment | Copying everything the browser sent straight into a document, so a user can set fields they shouldn't. |
| Monkey-patch | Replacing a Frappe function while the system is running, by assigning a new function to it. |
| N+1 query | Running one database query per row inside a loop, instead of one query for all rows. |
| Deadlock | Two saves each waiting for a record the other has locked. The database cancels one of them. |
| SLE / GL Entry / Bin | Stock Ledger Entry, General Ledger Entry, and the stock balance per item and warehouse. |
| Index | A database lookup structure that makes filtering on a column fast. |
| DRY | Don't Repeat Yourself: each rule or piece of code lives in one place. |


## Appendix C. Project CLAUDE.md template

Copy this to the root of each project repository and fill in the {{…}} values. Below the commands, add the rules from this document that matter most for the project, or link to this document.

```
# CLAUDE.md

## Stack
- Frappe: {{FRAPPE_VERSION}} | ERPNext: {{ERPNEXT_VERSION}} | Other apps: {{HRMS / INDIA_COMPLIANCE / ...}}
- App: {{APP_NAME}} | Bench: {{BENCH_PATH}} | Dev site: {{SITE}} | Test site: {{TEST_SITE}} | Prod: {{PROD_SITE}}
- Python {{PY_VERSION}}, Node {{NODE_VERSION}}
- Use only APIs that exist in the version above. Unsure? Read apps/frappe / apps/erpnext. Don't guess.

## Commands
bench --site {{SITE}} migrate                 # always pass --site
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
- Follow the Promantia Frappe / ERPNext Coding Standards.
- Done = migrate clean + tests pass + pre-commit pass. Run them, don't assume.

## Git
- Branch feat/<desc> or fix/<desc>. Conventional commits: fix: ..., feat: ...
- Never commit site_config.json, keys or .env.
```
