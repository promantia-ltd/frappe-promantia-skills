# Core patch register

CUS-11 does not allow monkey-patches. CUS-09 tells you to find the monkey-patches that are already in an app and to plan their removal. Some patches cannot move to a hook yet, because Frappe or ERPNext has no hook at that point (for example `frappe.model.workflow.apply_workflow`, `erpnext.accounts.general_ledger.get_merge_properties` or a module-level function in `pick_list.py`). Until such a patch can be removed, put it in a core patch register. Do not use this pattern to add a new patch when a hook can do the work.

## Contents
1. What the register gives
2. Rules
3. Machinery
4. Register entries
5. Upgrade procedure
6. Review checklist

## 1. What the register gives

| Problem with a bare `module.func = my_func` | What the register does |
|---|---|
| An upgrade changes the upstream signature, and users get the first `TypeError`. | A wrapper passes extra upstream arguments through. After each `migrate`, a fingerprint check reports every upstream function that changed since it was reviewed. |
| An upstream function is removed or renamed, and the app import fails. The site does not start. | The patch is skipped. The check reports it. |
| Other modules bound the function with `from … import` before the patch ran, so they keep the standard function. The result depends on the import order. | `also_bound_in` rebinds the function in those modules. The check confirms the rebinding. |
| You cannot switch a patch off without a deploy (CUS-01, CUS-02). | Each patch has a settings checkbox. The dispatcher reads it on every call. |
| You find patches only by reading every `__init__.py` (CUS-09). | One list in each app declares every patch. |

## 2. Rules

- Declare every patch as a `CorePatch` entry. Do not use a bare `setattr` or assignment to an upstream module.
- Apply the register once, from the app package `__init__.py`: `apply_core_patches(CORE_PATCHES)`.
- Prefer a wrapper (`wraps_original=True`). The replacement gets the standard function as its first argument. Pass extra positional arguments through with `*upstream_args`, so that the wrapper works before and after an upstream signature change.
- Use a full copy (`wraps_original=False`) only when a wrapper cannot do the change. A full copy does not get upstream fixes. The fingerprint check is the only signal that the copy needs an update.
- Use a "Disable …" checkbox for each patch. When the box is unchecked, or the field is not synced yet, the patch stays on. Thus a deploy does not change behaviour, and a save of the settings form cannot switch a patch off by accident.
- Read the switch from `tabSingles` directly. `frappe.db.get_single_value` raises an error for a field that is not synced yet, and patched functions can run during `migrate` before custom fields sync.
- If the patched function is whitelisted, set `whitelisted=True`. The dispatcher uses `functools.wraps`, so Frappe validates the upstream type hints.
- List in `also_bound_in` each upstream module that does `from <module> import <function>`. Find them with `grep -rn "import <function>" apps/frappe apps/erpnext`.
- Record a fingerprint for each upstream version that runs in production and for each version up to the newest one that you checked.
- Copy the machinery file into each app that needs it. Do not make one custom app import another only for this file (CUS-10).

## 3. Machinery

Put this file at `<app>/<app>/<module>/helpers/core_patches.py`. It has no app-specific code. Change `CORE_PATCH_SETTINGS_DOCTYPE` if the switches are on another Single DocType.

```python
import functools
import hashlib
import importlib
import inspect
import sys
from collections.abc import Callable
from dataclasses import dataclass, field

import frappe
from frappe.utils import cint

CORE_PATCH_ORIGINAL_ATTRIBUTE = "__core_patch_original__"
CORE_PATCH_SETTINGS_DOCTYPE = "Accounts Settings"


# --- Register ---
@dataclass(frozen=True)
class CorePatch:
	key: str
	module: str
	function: str
	replacement: Callable
	setting: str
	active_when_setting_is_checked: bool = False
	wraps_original: bool = True
	whitelisted: bool = False
	also_bound_in: tuple[str, ...] = ()
	reviewed_fingerprints: dict[str, str] = field(default_factory=dict)

	@property
	def target(self) -> str:
		return f"{self.module}.{self.function}"


# --- Apply ---
def apply_core_patches(patches: list[CorePatch]) -> None:
	for patch in patches:
		apply_core_patch(patch)


def apply_core_patch(patch: CorePatch) -> None:
	module = importlib.import_module(patch.module)
	original = getattr(module, patch.function, None)
	if original is None or hasattr(original, CORE_PATCH_ORIGINAL_ATTRIBUTE):
		return

	dispatcher = build_core_patch_dispatcher(patch, original)
	setattr(module, patch.function, dispatcher)

	for module_name in patch.also_bound_in:
		bound_module = sys.modules.get(module_name)
		if bound_module and getattr(bound_module, patch.function, None) is original:
			setattr(bound_module, patch.function, dispatcher)


def build_core_patch_dispatcher(patch: CorePatch, original: Callable) -> Callable:
	@functools.wraps(original)
	def dispatch_core_patch(*args, **kwargs):
		if not is_core_patch_active(patch):
			return original(*args, **kwargs)
		if patch.wraps_original:
			return patch.replacement(original, *args, **kwargs)
		return patch.replacement(*args, **kwargs)

	setattr(dispatch_core_patch, CORE_PATCH_ORIGINAL_ATTRIBUTE, original)
	if patch.whitelisted:
		return frappe.whitelist()(dispatch_core_patch)
	return dispatch_core_patch


# --- Settings ---
def is_core_patch_active(patch: CorePatch) -> bool:
	checked = is_core_patch_setting_checked(patch.setting)
	return checked if patch.active_when_setting_is_checked else not checked


def is_core_patch_setting_checked(fieldname: str) -> bool:
	"""Read tabSingles directly, so a setting not yet synced by migrate reads as unchecked instead of raising."""
	if not getattr(frappe.local, "db", None):
		return False

	value = frappe.db.sql(
		"select value from `tabSingles` where doctype = %s and field = %s",
		(CORE_PATCH_SETTINGS_DOCTYPE, fieldname),
	)
	return bool(value) and cint(value[0][0]) == 1


# --- Compatibility Check ---
def report_core_patch_compatibility(app_title: str, patches: list[CorePatch]) -> None:
	"""Print and log every patch whose upstream function is gone, unpatched or changed since it was reviewed."""
	issues = get_core_patch_issues(patches)
	if not issues:
		return

	title = f"{app_title} core patch check failed"
	message = f"{title}:\n" + "\n".join(f"- {issue}" for issue in issues)
	print(message)
	frappe.log_error(title=title, message=message)


def get_core_patch_issues(patches: list[CorePatch]) -> list[str]:
	issues = []
	for patch in patches:
		issues.extend(get_issues_for_core_patch(patch))
	return issues


def get_issues_for_core_patch(patch: CorePatch) -> list[str]:
	current = getattr(importlib.import_module(patch.module), patch.function, None)
	if current is None:
		return [f"{patch.key}: {patch.target} no longer exists upstream, so the patch is not applied"]

	original = getattr(current, CORE_PATCH_ORIGINAL_ATTRIBUTE, None)
	if original is None:
		return [f"{patch.key}: {patch.target} is not patched"]

	issues = []
	fingerprint = get_function_fingerprint(original)
	if fingerprint not in patch.reviewed_fingerprints:
		issues.append(
			f"{patch.key}: {patch.target} changed upstream (fingerprint {fingerprint}); "
			"re-diff the patch against it and add the fingerprint to the register"
		)

	for module_name in patch.also_bound_in:
		if getattr(importlib.import_module(module_name), patch.function, None) is not current:
			issues.append(f"{patch.key}: {module_name}.{patch.function} still points to the unpatched function")

	return issues


def get_function_fingerprint(function: Callable) -> str:
	"""Hash of the function source with blank lines and trailing whitespace dropped."""
	source_lines = inspect.getsource(function).splitlines()
	normalized_source = "\n".join(line.rstrip() for line in source_lines if line.strip())
	return hashlib.sha256(normalized_source.encode()).hexdigest()[:16]
```

## 4. Register entries

Keep the replacements and the `CORE_PATCHES` list in one module, for example `helpers/core_function_overrides.py`.

```python
# --- Core Function Replacements ---
def copy_location_to_pick_list_item(original, item, location, *upstream_args):
	original(item, location, *upstream_args)
	item.warehouse_location = location.warehouse_location


# --- Core Patch Register ---
CORE_PATCHES = [
	CorePatch(
		key="pick_list_location_copy",
		module="erpnext.stock.doctype.pick_list.pick_list",
		function="update_common_item_properties",
		replacement=copy_location_to_pick_list_item,
		setting="custom_disable_pick_list_location_copy",
		reviewed_fingerprints={
			"97d6bc86e524ed06": "erpnext v15.116.0-v15.124.5",
			"0ec1af85f0e8ad0e": "erpnext v15.127.0-v15.128.0",
		},
	),
	CorePatch(
		key="budget_validation",
		module="erpnext.accounts.doctype.budget.budget",
		function="validate_expense_against_budget",
		replacement=validate_expense_against_budget,
		setting="custom_disable_budget_validation_override",
		wraps_original=False,
		also_bound_in=("erpnext.accounts.general_ledger", "erpnext.controllers.buying_controller"),
		reviewed_fingerprints={"ad6063253fdf9d91": "erpnext v15.90.0-v15.128.0"},
	),
]
```

Wire it in two places:

```python
# <app>/__init__.py
# --- Core Function Overrides ---
apply_core_patches(CORE_PATCHES)

# after_migrate hook
report_core_patch_compatibility("<App Title>", CORE_PATCHES)
```

Add one Check custom field for each patch (`default` 0, label "Disable …"). Add a description that tells the user what changes when the box is checked. An existing "Enable …" flag can stay. Set `active_when_setting_is_checked=True` for it.

## 5. Upgrade procedure

To get the fingerprints for a range of versions before you deploy, run the same hash over the function source at each git tag. Use `git -C apps/erpnext show <tag>:<path>`, find the `def` with `ast`, and take the lines from the first decorator to `end_lineno`. When `migrate` reports a fingerprint that is not in the register:

1. Compare the upstream function between the old version and the new version: `git -C apps/erpnext diff <old-tag> <new-tag> -- <file>`.
2. Make the replacement agree with the new version. A full copy must also get the upstream change.
3. Add the reported fingerprint to `reviewed_fingerprints`, with its version range.

## 6. Review checklist

- [ ] The patch cannot be a `doc_events` hook, `override_doctype_class`, `override_whitelisted_methods` or a setting (CUS-11).
- [ ] There is no bare assignment to an upstream module attribute anywhere in the app.
- [ ] A wrapper passes `*upstream_args` through.
- [ ] Each module that imports the function by name is in `also_bound_in`.
- [ ] Each production version has a fingerprint in the register.
- [ ] The "Disable …" checkbox exists, and the patch was tested with the box checked and unchecked (CUS-03).
- [ ] The app's `docs/` note lists the patch and its upstream function.
