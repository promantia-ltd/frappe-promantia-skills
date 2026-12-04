# Lessons from real audits

Patterns of rule breaks seen in client Frappe/ERPNext apps (v16), described without client names, figures or code names that could identify a system. Each entry gives the rule, what the code did, why it hurt and the fix. Use them as patterns to look for, not as a list of what every app gets wrong.

## Contents
1. Security
2. Overrides and copied core code
3. Data written around the framework
4. HR and attendance automation
5. Hooks and performance
6. Fixtures and database-only customisation
7. Integrations and e-mail
8. Code health

## 1. Security

| Rule | What the code did | Why it hurt | Fix |
|---|---|---|---|
| SQL-02, SEC-05 | A custom Link search function pasted the browser's `searchfield` into the SQL inside backticks. It was `@frappe.whitelist()` with no role check and no `@frappe.validate_and_sanitize_search_inputs`. | The framework cleans `searchfield` only through `frappe.desk.search.search_link` or that decorator. A direct `/api/method/...` call skips both. Any logged-in user, including staff with only an employee role, could read every table. Rated Critical. | Add the decorator, or allow only a fixed list of fields. Or reuse the standard `item_query` and filter afterwards. |
| SEC-01, SEC-17 | Helper APIs for a custom document type loaded a submitted Sales or Purchase Order with `frappe.get_doc` or `frappe.get_all` and returned parties, totals, taxes and item rates. Almost none called `check_permission`. | Any user, including staff with no Sales Order role, could read order data. | Call `doc.check_permission("read")` on the source order in every helper, and use `get_list` for lists. |
| SEC-03 | Almost every whitelisted method accepted GET, including several that wrote data. | GET requests roll back, so writes fail or need a commit, and GET links can be triggered from other sites. | `methods=["POST"]` for writes, `["GET"]` for reads. |
| SEC-02 | Most whitelisted methods had parameters without type hints. | Frappe v15+ uses the hints to block filter-list tricks sent where a string is expected. | Type-hint every parameter. |
| TX-01, TX-11 | `mark_as_read` overrides committed inside a GET request to make the write stick. | Works around the GET rollback instead of fixing the HTTP method. | Use `methods=["POST"]` and remove the commit. |
| SEC-06 | Many `ignore_permissions` uses, none with a comment; payroll records created and submitted with permissions bypassed. | Hard to tell system records from data the caller asked for. Payroll records were created by a user who could not create them by hand. | Keep it only for system records, with a reason comment; check the caller's right first. |
| Config (not code) | An AI assistant app was enabled for all users, with every tool (create, submit, delete) set to "Allow All". Anyone could register an OAuth client, and many bearer tokens were active. | Every account could be connected to an outside AI client acting with that user's rights. | Allow named users only, restrict write tools to roles, turn off dynamic client registration, and revoke stale tokens. |

## 2. Overrides and copied core code

| Rule | What the code did | Why it hurt | Fix |
|---|---|---|---|
| CUS-11, LED-04, MR-3 | `CustomStockEntry` replaced `validate_warehouse`, `validate_item` and `set_transfer_qty` without calling `super()`. | The standard checks were dropped: same source and target warehouse, Manufacture/Repack/Disassemble rules, transit checks, the negative-quantity check, and clearing the target warehouse on Material Issue. A Material Issue that kept a target warehouse would post as a transfer and book no expense. `super().validate()` also called the overrides, so each ran twice. | Call `super()` and add only the extra rule, behind a setting. |
| CUS-11 | Several core methods were copied and edited, such as mapping functions and linked-document cancellation. | The copies missed upstream fixes (BOM source warehouse, pending-quantity logic) and changed the cancellation order. | Wrap the original and change only the result. Record each override in CUSTOMIZATIONS.md. |
| API-05 | An override passed `ignore_permissions` to a standard function that does not accept it. | It raised TypeError on every call. It went unnoticed only because the UI had no button for it. | Check the signature at the deployed commit; add a test. |
| DRY-08, MR-5 | A Delivery Note list script replaced ERPNext's whole list settings with a rewritten copy (including `cur_frm`) just to add two colour labels. | ERPNext fixes to that list are lost on upgrade. | Wrap only `get_indicator` and call the original for other rows. |
| CUS-01 | A handful of settings flags for many class overrides, API overrides, `"*"` rules and client patches. | Nobody could switch off a broken customisation without a release. | One flag per customisation, checked first, falling back to standard behaviour. |

## 3. Data written around the framework

| Rule | What the code did | Why it hurt | Fix |
|---|---|---|---|
| SQL-05, TX-09 | A checkout hook overwrote the status, hours and times of any submitted Attendance with `frappe.db.set_value`. | It skipped validation, Version history and `on_update_after_submit` hooks, and could overwrite On Leave or Work From Home. | Load the Attendance and use its own update path, or cancel and amend; skip records whose status was set by leave. |
| SQL-05 | Shift Request `on_submit` changed status without saving it, then flipped Absent to Present with `db.set_value` and never reverted it on cancel. | Status and attendance drifted from the request. | Set the status in `before_submit`; make cancel undo exactly what submit did. |
| TX-06 | Comp-off leave allocation was updated by read-modify-write with no lock, and reversed against the latest allocation rather than the one credited. | Concurrent approvals lost updates; cancels reversed the wrong record. | `for_update=True` or one atomic update; store which allocation was credited. |
| JS-05, MR-2 | An Expense Claim form script forced a fixed currency and an exchange rate of 1 in a JS `before_save`. A Python `validate` also rejected any past expense date on every save. | Multi-currency claims could be saved with wrong amounts, and claims from the mobile app or the API skipped the JS rule. The date check blocked normal claims and stopped an approver submitting a draft the next day. | Put value-setting and checks in the Python controller, behind a setting. Check dates only on first save or submit, with a tolerance taken from settings. |
| SQL-05 | Billing on invoices that swap in finished goods wrote `billed_amt` on every Delivery Note Item with `db.set_value` in a loop. | It bypassed standard billing status, over-billing checks and "Maintain Same Rate" (LED-08). | Keep the standard `so_detail`/`dn_detail` links and let ERPNext update billing. |

## 4. HR and attendance automation

| Rule | What the code did | Why it hurt | Fix |
|---|---|---|---|
| TX-04, CUS-06 | A nightly job created an OUT check-in at a fixed evening time for anyone who forgot to check out, with `flags.ignore_validate = True`, and with fallback GPS coordinates hard-coded in code. Attendance was then set by a minimum-hours rule. | Most OUT punches were made up, and attendance and payroll rested on them. Late arrivals were marked Absent automatically. | Treat missing checkouts as an exception for HR to resolve; keep times and rules in settings; don't skip validation. |
| TX-17 | The same job caught each employee's exception and still committed. | It left OUT punches with no attendance, or with a draft one. | `rollback()` before `log_error()` in each loop iteration. |
| Permission vs code | A Custom DocPerm let the Employee role create and submit Attendance. The custom checkout code needed it, because HRMS `create_or_update_attendance` submits without `ignore_permissions`. | Employees could mark themselves present for any date; payroll was based on attendance. | Move attendance creation to a controlled elevated path first, then remove the permission. |
| PF-04, SEC-14 | Debug `frappe.log_error` calls with employee data ran on every Attendance Request submit and cancel. | They filled a short-retention Error Log and put personal data in logs. | Remove them, or use `frappe.logger()` at debug level without personal data. |

## 5. Hooks and performance

| Rule | What the code did | Why it hurt | Fix |
|---|---|---|---|
| HK-02, HK-05, P1 | A `"*"` validate hook ran one uncached Item Company query per child row on every DocType with a company field. | Hundreds of queries for a large Sales Order across save and submit (theoretical). | Check the DocType first; fetch all items with one `["in", names]` query. |
| P1, P2 | A FIFO batch check ran nested queries per row and per older batch, with an IN-list of every bundle for the item. The JS batch picker repeated it per batch entry. | Tens of thousands of queries in the worst case, and it wrongly rejected documents that used the older batch in another row. | One query per document, then match in a dict. |
| BG-01 | A Stock Entry created one Quality Inspection per finished-goods unit inside the submit transaction. | Long submits and lock time on busy tables. | Create them in a job after commit (`enqueue_after_commit=True`). |
| Runtime | Daily "Too many connections" errors. | Saves, logins and list views failed. Not caused by custom code; worker count against `max_connections`, plus traffic from an AI assistant app. | Check the database and worker settings with the host. |

## 6. Fixtures and database-only customisation

| Rule | What the code did | Why it hurt | Fix |
|---|---|---|---|
| DB-01 | The active approval workflows lived only in the database, while Python code checked their state names ("Approved", "Rejected"). | Renaming a state on the live site silently stopped attendance, comp-off and incentive updates. A rebuilt site had no workflows. | Export them as fixtures filtered by name; keep state names in one constant. |
| DB-06 / fixtures | Customer and supplier mail Notifications were switched off on the live site but enabled in the app's fixtures. | Fixtures overwrite live records on every migrate, so the next deploy would turn them back on silently. | Make the fixture match the decided state, or move the switch to a settings flag. |
| DB-04 | A disabled one-off backfill Server Script, a Workflow Task script for an app that was not installed, inactive workflows, and leftover fields from an uninstalled app. | Clutter that confuses support and migrations. | Delete them after a check. |
| CUS-10 | `required_apps` was commented out, although the app imported erpnext and hrms throughout. | CI installed only the custom app and failed before any test ran. | Declare `required_apps` and install them in CI. |

## 7. Integrations and e-mail

| Rule / IQ | What happened | Why it hurt | Fix |
|---|---|---|---|
| IQ-6, IQ-11 | E-invoicing was on but generation was manual: most B2B invoices had no IRN, and nothing checked this. | A possible tax compliance gap, invisible until someone looked. | Auto-generate, or add a daily check that lists invoices without an IRN. |
| IQ-6, ERR-05 | GST API credits ran out for weeks: many failed GSTIN lookups and no alert. The outbound call had no timeout. | Wrong or missing party data, unnoticed. | Alert on failure; set timeouts. |
| SEC-09, IQ-8 | The tax-invoice print format sent the signed e-invoice QR data (GSTINs, amounts, IRN) to a public QR image website on every print. | Invoice data left the system to a third party. | Generate the QR on the server with a local library. |
| MR-2, JS-07 | Several large JS files wrapped `window.fetch` and used DOM observers on the HRMS mobile pages to rewrite requests and fill fixed approval remarks. | Repeated errors broke employees' request lists; every HRMS upgrade can break it. | Move the rules to server hooks; keep the mobile app unpatched. |
| IQ-6 | Mails were lost in an SMTP outage and never re-sent, including purchase orders. | Suppliers never got the orders. | Watch the Email Queue for Error/Expired and re-send. |

## 8. Code health

| Rule | What happened | Fix |
|---|---|---|
| TST-01, TST-06 | No tests, and CI and lint runs had never passed. | Fix CI first (required_apps, the DB client install), then add tests for stock, money and HR paths. |
| FMT-01 | ruff, the formatter, eslint and prettier all failed in CI. | Run `pre-commit run --all-files` once, in a separate PR. |
| PY-11, PY-10 | One helper file had thousands of lines; several functions were over 100 lines. | Split by purpose; one job per function. |
| DRY-01, DRY-05 | Several holiday-list resolvers and definitions of "night shift" gave different answers for the same employee and date. | One helper, used everywhere. |
| CUS-05, WK-03 | No CUSTOMIZATIONS.md and no CLAUDE.md, so the list of customisations had to be rebuilt from code. | Add both (Appendix C has the CLAUDE.md template). |
