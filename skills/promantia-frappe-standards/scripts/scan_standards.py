#!/usr/bin/env python3
"""Static scan of a custom Frappe app against the Promantia Frappe / ERPNext Coding Standards v1.3.

Finds the rule breaks that a script can detect and reports each one with its rule ID and file:line.
Every hit is a candidate: read the code before reporting it (a commit in a background job, for
example, can be allowed by TX-15/TX-17).

Usage:
    python3 scan_standards.py <path-to-app-repo> [--json out.json] [--max 15] [--include-tests]

The app repo is the folder that holds the Python package, e.g. apps/my_app.
Read-only: it never changes a file.
"""

import argparse
import ast
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

LEVELS = {
	"SQL-01": "MUST", "SQL-02": "MUST", "SQL-05": "MUST", "SQL-08": "MUST", "SQL-09": "MUST", "SQL-12": "MUST",
	"TX-01": "MUST", "TX-02": "MUST", "TX-14": "MUST", "NT-04": "MUST",
	"SEC-01": "MUST", "SEC-02": "MUST", "SEC-03": "MUST", "SEC-04": "MUST", "SEC-06": "MUST", "SEC-08": "MUST",
	"SEC-17": "MUST", "SEC-18": "MUST", "SEC-19": "MUST",
	"LED-10": "MUST", "PY-12": "MUST", "PY-14": "MUST", "PY-16": "MUST", "PY-31": "MUST",
	"PY-10": "SHOULD", "PY-11": "SHOULD", "PY-07": "MUST",
	"ERR-03": "MUST", "ERR-04": "MUST", "CUS-09": "MUST", "CUS-10": "MUST", "CUS-11": "MUST",
	"HK-01": "MUST", "HK-02": "MUST", "P1": "AVOID", "P4": "AVOID",
	"JS-04": "MUST", "JS-06": "AVOID", "JS-08": "MUST", "JS-10": "SHOULD", "JS-11": "MUST", "JS-12": "SHOULD",
	"JS-14": "MUST", "MR-5": "MUST", "JS-05": "MUST",
	"TR-01": "MUST", "SEC-21": "MUST", "SEC-23": "MUST", "SEC-24": "MUST", "SEC-27": "MUST",
	"SQL-14": "MUST", "SQL-15": "MUST", "PY-20": "MUST", "PY-34": "MUST", "JS-19": "MUST",
	"HK-06": "MUST", "TST-11": "MUST", "PF-11": "MUST", "CF-01": "MUST", "DB-06": "MUST", "VER-01": "MUST",
}
TITLES = {
	"SQL-01": "Raw frappe.db.sql (use Query Builder)",
	"SQL-02": "SQL text built with f-string / format / % / +",
	"SQL-05": "frappe.db.set_value / db_set outside the document's own post-save hook",
	"SQL-08": "len(get_all / sql) used to count",
	"SQL-09": "Unbounded query: limit 0 or fields ['*']",
	"SQL-12": "get_all / get_value / qb inside a whitelisted method (skips permissions)",
	"TX-01": "frappe.db.commit() / full rollback() (allowed only in jobs, patches, entry points)",
	"TX-02": "Bare except / except Exception",
	"TX-14": "frappe.throw inside try with a broad except",
	"NT-04": "sendmail(now=True)",
	"SEC-01": "Whitelisted method with no permission check in its body",
	"SEC-02": "Whitelisted method parameters without type hints",
	"SEC-03": "Whitelisted method without methods=[...]",
	"SEC-04": "allow_guest=True",
	"SEC-06": "ignore_permissions used",
	"SEC-08": "eval / exec",
	"SEC-17": "get_all returned from a whitelisted method (use get_list)",
	"SEC-18": "Possible mass assignment (update(form_dict) / get_doc(kwargs))",
	"SEC-19": "frappe.client.* called from server code",
	"LED-10": "datetime.now() / date.today() (ignores site time zone)",
	"PY-07": "DocEvent handler without method=None",
	"PY-10": "Function longer than 50 lines (over 100 must be split)",
	"PY-11": "File longer than 300 lines (over 1,000 must be split)",
	"PY-12": "Nesting deeper than 4 levels",
	"PY-14": "Mutable default argument",
	"PY-16": "global statement",
	"PY-31": "Built-in name used as a variable",
	"ERR-03": "frappe.throw / msgprint text not wrapped in _()",
	"ERR-04": "print() call or positional log_error arguments",
	"CUS-09": "Possible monkey-patch of a framework symbol",
	"CUS-10": "required_apps missing although the app imports other apps",
	"CUS-11": "Possible monkey-patch / copied core (see CUS-09)",
	"HK-01": "Duplicate key in a hooks.py dictionary",
	"HK-02": "'*' doc_events",
	"P1": "Database call inside a loop",
	"P4": "Write inside a loop",
	"JS-04": "cur_frm used",
	"JS-05": "Business logic in JS: value set in validate / before_save",
	"JS-06": "validate / before_save handler in JS",
	"JS-08": "get_query / add_fetch used (use set_query in setup)",
	"JS-10": "async: false",
	"JS-11": "Server call inside a loop",
	"JS-12": "refresh_field inside a loop",
	"JS-14": "msgprint / throw text not wrapped in __()",
	"MR-5": "Deprecated API ($c_obj)",
	"TR-01": "Value built inside _() / __() (f-string, +, % or .format inside the call)",
	"SEC-21": "frappe.bold() of a value in throw / msgprint without escape_html",
	"SEC-23": "frappe.set_user(\"Administrator\") to get past permissions",
	"SEC-24": "DocType permission given to the All role",
	"SEC-27": "random / uuid1 used in a token, OTP or key function (use secrets)",
	"SQL-14": "get_all / get_list with limit 1 and no order_by",
	"SQL-15": "SQL text in get_all / get_list fields (breaks on v16)",
	"PY-20": "Comparison with the string \"1\" / \"0\" (v16 Single values are typed)",
	"PY-34": "v17: user ID (owner / session.user) used as an e-mail address",
	"JS-19": "Hand-built /app/ Desk URL (v16 uses /desk)",
	"HK-06": "has_permission hook can return None (v16 denies access)",
	"TST-11": "v17: FrappeTestCase / test_dependencies / frappe.flags.in_test (v16 code)",
	"PF-11": "v17: frappe.cache() call (deprecated in v16; use frappe.cache)",
	"CF-01": "Custom Field shipped as a fixture (create it in code)",
	"DB-06": "Unfiltered Custom Field / Property Setter fixture",
	"VER-01": "pyproject.toml does not declare the supported Frappe range",
}
FRAMEWORK_PKGS = ("frappe", "erpnext", "hrms", "india_compliance", "payments", "lending")
DB_READ = ("frappe.db.get_value", "frappe.db.get_all", "frappe.db.get_list", "frappe.db.exists", "frappe.db.count",
	"frappe.db.sql", "frappe.get_doc", "frappe.get_all", "frappe.get_list", "frappe.db.get_single_value",
	"frappe.get_cached_doc", "frappe.get_cached_value", "frappe.db.get_cached_value")
WRITE_ATTRS = ("save", "insert", "submit", "cancel", "db_set", "delete")
PERM_CALLS = ("has_permission", "check_permission", "only_for", "is_whitelisted", "validate_permission")
SECRET_FUNC = re.compile(r"otp|token|secret|password|reset_key|api_key|nonce", re.I)
WEAK_RANDOM = ("random.randint", "random.choice", "random.random", "random.choices", "random.randrange", "uuid.uuid1")
V17_TEXT = [
	("TST-11", re.compile(r"\bFrappeTestCase\b|^\s*test_dependencies\s*=|\bflags\.in_test\b")),
	("PY-34", re.compile(r"recipients\s*=\s*\[?[^\n]*\b(\w+\.owner|session\.user|modified_by)\b")),
	("JS-19", re.compile(r"[\"'`]/app/")),
	("PF-11", re.compile(r"\bfrappe\.cache\(\s*\)")),
]
BUILTINS = {"list", "dict", "filter", "type", "id", "str", "map", "set", "input", "max", "min", "sum", "object", "format"}

hits = defaultdict(list)


def add(rule, rel, line, note=""):
	hits[rule].append(f"{rel}:{line}" + (f"  {note}" if note else ""))


def dotted(node):
	parts = []
	while isinstance(node, ast.Attribute):
		parts.append(node.attr)
		node = node.value
	if isinstance(node, ast.Name):
		parts.append(node.id)
	return ".".join(reversed(parts))


def set_parents(tree):
	for node in ast.walk(tree):
		for child in ast.iter_child_nodes(node):
			child._parent = node


def ancestors(node):
	while hasattr(node, "_parent"):
		node = node._parent
		yield node


def enclosing_function(node):
	return next((a for a in ancestors(node) if isinstance(a, (ast.FunctionDef, ast.AsyncFunctionDef))), None)


def in_loop(node):
	for a in ancestors(node):
		if isinstance(a, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
			return False
		if isinstance(a, (ast.For, ast.While, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
			return True
	return False


def is_broad(handler):
	t = handler.type
	return t is None or (dotted(t).split(".")[-1] in ("Exception", "BaseException"))


def in_broad_try(node):
	child = node
	for parent in ancestors(node):
		if isinstance(parent, ast.Try) and child in parent.body and any(is_broad(h) for h in parent.handlers):
			return True
		child = parent
	return False


def is_whitelisted(func):
	return next((d for d in func.decorator_list if "whitelist" in ast.unparse(d)), None)


def max_depth(node, depth=0):
	nest = (ast.If, ast.For, ast.While, ast.With, ast.Try, ast.AsyncFor, ast.AsyncWith)
	best = depth
	for child in ast.iter_child_nodes(node):
		if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
			continue
		best = max(best, max_depth(child, depth + 1 if isinstance(child, nest) else depth))
	return best


def scan_python(path, rel, is_test):
	src = path.read_text(encoding="utf-8", errors="replace")
	try:
		tree = ast.parse(src)
	except SyntaxError as e:
		add("PARSE", rel, e.lineno or 0, "syntax error")
		return
	set_parents(tree)
	global MODULE_FUNCS
	MODULE_FUNCS = {n.name: n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
	scan_text(src, rel, (r for r, _ in V17_TEXT))
	lines = src.count("\n") + 1
	if lines > 300 and not is_test:
		add("PY-11", rel, 1, f"{lines} lines" + (" (must split)" if lines > 1000 else ""))
	for node in ast.walk(tree):
		line = getattr(node, "lineno", 0)
		if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
			scan_function(node, rel, is_test)
		elif isinstance(node, ast.Call):
			scan_call(node, rel, line)
		elif isinstance(node, ast.ExceptHandler) and is_broad(node):
			body_pass = all(isinstance(b, ast.Pass) for b in node.body)
			add("TX-02", rel, line, ("bare except" if node.type is None else "except Exception") + (" + pass" if body_pass else ""))
		elif isinstance(node, ast.Compare) and any(
			isinstance(c, ast.Constant) and c.value in ("0", "1") for c in node.comparators):
			add("PY-20", rel, line, ast.unparse(node)[:60])
		elif isinstance(node, ast.Global):
			add("PY-16", rel, line, ", ".join(node.names))
		elif isinstance(node, (ast.Assign, ast.AnnAssign)):
			targets = node.targets if isinstance(node, ast.Assign) else [node.target]
			for t in targets:
				if isinstance(t, ast.Attribute) and ast.unparse(t).endswith("flags.ignore_permissions"):
					add("SEC-06", rel, line, ast.unparse(t) + " = " + ast.unparse(node.value)[:20])
				if isinstance(t, ast.Name) and t.id in BUILTINS:
					add("PY-31", rel, line, t.id)
				if isinstance(t, ast.Attribute) and dotted(t).split(".")[0] in FRAMEWORK_PKGS and enclosing_function(node) is None:
					add("CUS-09", rel, line, ast.unparse(t))


def scan_text(text, rel, rules):
	wanted = set(rules)
	for i, line in enumerate(text.splitlines(), 1):
		for rule, rx in V17_TEXT:
			if rule in wanted and rx.search(line):
				add(rule, rel, i, line.strip()[:70])


def scan_function(func, rel, is_test):
	length = (func.end_lineno or func.lineno) - func.lineno + 1
	if length > 50 and not is_test:
		add("PY-10", rel, func.lineno, f"{func.name}: {length} lines" + (" (must split)" if length > 100 else ""))
	depth = max_depth(func)
	if depth > 4:
		add("PY-12", rel, func.lineno, f"{func.name}: depth {depth}")
	for default in func.args.defaults + func.args.kw_defaults:
		if isinstance(default, (ast.List, ast.Dict, ast.Set)):
			add("PY-14", rel, func.lineno, func.name)
	decorator = is_whitelisted(func)
	if not decorator:
		return
	dec = ast.unparse(decorator)
	params = [a for a in func.args.args + func.args.kwonlyargs if a.arg not in ("self", "cls")]
	unhinted = [a.arg for a in params if a.annotation is None]
	if unhinted:
		add("SEC-02", rel, func.lineno, f"{func.name}: {', '.join(unhinted)}")
	if "methods" not in dec:
		add("SEC-03", rel, func.lineno, func.name)
	if "allow_guest" in dec and "True" in dec:
		add("SEC-04", rel, func.lineno, func.name)
	if not has_permission_check(func):
		add("SEC-01", rel, func.lineno, f"{func.name} (no check found in it or in same-file helpers; check other callees)")
	for node in ast.walk(func):
		if isinstance(node, ast.Call):
			name = dotted(node.func)
			if name in ("frappe.get_all", "frappe.db.get_all"):
				add("SEC-17", rel, node.lineno, func.name)
			elif name in ("frappe.db.get_value", "frappe.db.exists", "frappe.db.count") or name.endswith(".run"):
				add("SQL-12", rel, node.lineno, f"{func.name}: {name}")


MODULE_FUNCS = {}


def has_permission_check(func, seen=None, depth=0):
	"""True if the function, or a helper it calls in the same file (3 levels), checks permission.
	A save/insert/submit without ignore_permissions also counts: the ORM checks write permission."""
	seen = seen or set()
	seen.add(func.name)
	text = ast.unparse(func)
	if any(p in text for p in PERM_CALLS) or "get_list(" in text:
		return True
	for node in ast.walk(func):
		if not isinstance(node, ast.Call):
			continue
		short = dotted(node.func).split(".")[-1]
		kw = {k.arg for k in node.keywords}
		if short in ("save", "insert", "submit") and "ignore_permissions" not in kw:
			return True
		callee = MODULE_FUNCS.get(short)
		if callee and callee.name not in seen and depth < 3 and has_permission_check(callee, seen, depth + 1):
			return True
	return False


def is_built_string(value):
	return isinstance(value, (ast.JoinedStr, ast.BinOp)) or (
		isinstance(value, ast.Call) and dotted(value.func).endswith(".format"))


def assigned_value(node, name):
	"""The value last assigned to `name` before `node` in the same function, if it is a built string."""
	func = enclosing_function(node)
	if not func:
		return None
	found = None
	for stmt in ast.walk(func):
		if isinstance(stmt, ast.Assign) and stmt.lineno < node.lineno and any(
			isinstance(t, ast.Name) and t.id == name for t in stmt.targets):
			found = stmt.value
		if isinstance(stmt, ast.AugAssign) and isinstance(stmt.target, ast.Name) and stmt.target.id == name and stmt.lineno < node.lineno:
			found = ast.BinOp(left=ast.Name(id=name), op=ast.Add(), right=stmt.value)
	return found if is_built_string(found) else None


def scan_call(node, rel, line):
	name = dotted(node.func)
	kw = {k.arg: k.value for k in node.keywords}
	short = name.split(".")[-1]
	if name.endswith("db.sql"):
		add("SQL-01", rel, line)
		first = node.args[0] if node.args else None
		if isinstance(first, ast.Name):
			first = assigned_value(node, first.id) or first
		if is_built_string(first):
			add("SQL-02", rel, line, "SQL text is built from values: check that no caller value reaches it")
	if name == "frappe.db.commit":
		add("TX-01", rel, line, "commit")
	if name == "frappe.db.rollback" and "save_point" not in kw:
		add("TX-01", rel, line, "full rollback")
	if name.endswith("db.set_value") or name == "frappe.set_value":
		add("SQL-05", rel, line, ast.unparse(node)[:90])
	if short == "db_set":
		func = enclosing_function(node)
		own_hook = func and func.name.startswith(("on_", "after_")) and dotted(node.func).startswith("self.")
		if not own_hook:
			add("SQL-05", rel, line, ast.unparse(node)[:90])
	if name == "len" and node.args and isinstance(node.args[0], ast.Call) and dotted(node.args[0].func).split(".")[-1] in ("get_all", "get_list", "sql"):
		add("SQL-08", rel, line)
	for key in ("limit", "limit_page_length", "page_length"):
		if key in kw and isinstance(kw[key], ast.Constant) and kw[key].value == 0:
			add("SQL-09", rel, line, f"{key}=0")
	if "fields" in kw and "'*'" in ast.unparse(kw["fields"]):
		add("SQL-09", rel, line, "fields=['*']")
	if "ignore_permissions" in kw and ast.unparse(kw["ignore_permissions"]) != "False":
		add("SEC-06", rel, line, "check it is a system record and has a reason comment")
	if short == "sendmail" and "now" in kw and ast.unparse(kw["now"]) == "True":
		add("NT-04", rel, line)
	if name in ("eval", "exec"):
		add("SEC-08", rel, line, name)
	if short == "update" and node.args and "form_dict" in ast.unparse(node.args[0]):
		add("SEC-18", rel, line)
	if name == "frappe.get_doc" and node.args and isinstance(node.args[0], ast.Name) and node.args[0].id in ("kwargs", "args", "data"):
		add("SEC-18", rel, line, ast.unparse(node)[:80])
	if name.startswith("frappe.client."):
		add("SEC-19", rel, line, name)
	if name in ("datetime.now", "datetime.datetime.now", "date.today", "datetime.date.today", "datetime.utcnow", "datetime.datetime.utcnow"):
		add("LED-10", rel, line, name)
	if name == "print":
		add("ERR-04", rel, line)
	if name in ("frappe.throw", "frappe.msgprint") and node.args and isinstance(node.args[0], (ast.Constant, ast.JoinedStr)):
		add("ERR-03", rel, line, ast.unparse(node.args[0])[:60])
	if name in ("_", "frappe._") and node.args and is_built_string(node.args[0]):
		add("TR-01", rel, line, ast.unparse(node.args[0])[:60])
	if name in ("frappe.throw", "frappe.msgprint"):
		text = ast.unparse(node)
		if "frappe.bold(" in text and "escape_html" not in text and re.search(r"frappe\.bold\((?!_\(|['\"])", text):
			add("SEC-21", rel, line, "escape user values before bold/throw")
	if name == "frappe.set_user" and node.args and ast.unparse(node.args[0]) in ("'Administrator'", '"Administrator"'):
		add("SEC-23", rel, line)
	if name == "frappe.log_error" and node.args:
		add("ERR-04", rel, line, "positional log_error args: use title= / message= keywords")
	if short in ("get_all", "get_list") and "fields" in kw:
		raw = [e.value for e in ast.walk(kw["fields"]) if isinstance(e, ast.Constant) and isinstance(e.value, str)]
		bad = [f for f in raw if "(" in f]
		if bad:
			add("SQL-15", rel, line, bad[0][:50])
	if short in ("get_all", "get_list") and "order_by" not in kw and any(
		isinstance(kw.get(k), ast.Constant) and kw[k].value == 1 for k in ("limit", "limit_page_length", "page_length")):
		add("SQL-14", rel, line, "first/latest lookup without order_by (v15 and v16 default sorts differ)")
	if name in WEAK_RANDOM:
		func = enclosing_function(node)
		if func and SECRET_FUNC.search(func.name):
			add("SEC-27", rel, line, f"{func.name}: {name}")
	if name == "frappe.throw" and in_broad_try(node):
		add("TX-14", rel, line)
	if in_loop(node):
		if name in DB_READ or name.startswith("frappe.db.") or (name.startswith("frappe.qb") and short == "run"):
			add("P1", rel, line, name)
		elif short in WRITE_ATTRS or name.endswith("db.set_value"):
			add("P4", rel, line, name)


def scan_hooks(path, rel, app_imports):
	tree = ast.parse(path.read_text(encoding="utf-8"))
	names = {}
	for node in ast.walk(tree):
		if isinstance(node, ast.Dict):
			keys = [k.value for k in node.keys if isinstance(k, ast.Constant)]
			for key in {k for k in keys if keys.count(k) > 1}:
				add("HK-01", rel, node.lineno, repr(key))
	for node in tree.body:
		if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
			names[node.targets[0].id] = node.value
	doc_events = names.get("doc_events")
	if isinstance(doc_events, ast.Dict) and any(isinstance(k, ast.Constant) and k.value == "*" for k in doc_events.keys):
		add("HK-02", rel, doc_events.lineno, "check each handler returns early for unrelated DocTypes")
	scan_fixtures(names.get("fixtures"), rel)
	required = names.get("required_apps")
	declared = set(ast.literal_eval(required)) if required is not None else set()
	missing = sorted(a for a in app_imports if a != "frappe" and a not in declared)
	if missing:
		add("CUS-10", rel, 1, "imports " + ", ".join(missing) + " but required_apps does not list them")


def scan_fixtures(fixtures, rel):
	if not isinstance(fixtures, ast.List):
		return
	for entry in fixtures.elts:
		if isinstance(entry, ast.Constant):
			doctype, filtered = entry.value, False
		elif isinstance(entry, ast.Dict):
			spec = {k.value: v for k, v in zip(entry.keys, entry.values) if isinstance(k, ast.Constant)}
			doctype = getattr(spec.get("dt") or spec.get("doctype"), "value", None)
			filtered = "filters" in spec
		else:
			continue
		if doctype == "Custom Field":
			add("CF-01", rel, entry.lineno, "fixtures overwrite client changes on every migrate")
		if doctype in ("Custom Field", "Property Setter") and not filtered:
			add("DB-06", rel, entry.lineno, f"{doctype} fixture has no filters")


def returns_none_somewhere(func):
	returns = [n for n in ast.walk(func) if isinstance(n, ast.Return)]
	if any(r.value is None or (isinstance(r.value, ast.Constant) and r.value.value is None) for r in returns):
		return True
	return not func.body or not isinstance(func.body[-1], (ast.Return, ast.Raise))


def scan_hook_functions(hooks_path, repo, hook_name, check):
	tree = ast.parse(hooks_path.read_text(encoding="utf-8"))
	targets = set()
	for node in tree.body:
		if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == hook_name:
			try:
				for value in ast.literal_eval(node.value).values():
					targets.update(value if isinstance(value, list) else [value])
			except ValueError:
				return
	for target in targets:
		module, _, func_name = target.rpartition(".")
		path = repo / (module.replace(".", "/") + ".py")
		if not path.exists():
			continue
		for node in ast.parse(path.read_text(encoding="utf-8")).body:
			if isinstance(node, ast.FunctionDef) and node.name == func_name:
				check(node, str(path.relative_to(repo.parent)))


def check_has_permission(func, rel):
	if returns_none_somewhere(func):
		add("HK-06", rel, func.lineno, f"{func.name}: end with an explicit return True / False")


def scan_doctype_json(path, rel):
	try:
		meta = json.loads(path.read_text(encoding="utf-8"))
	except (ValueError, UnicodeDecodeError):
		return
	if not isinstance(meta, dict) or meta.get("doctype") != "DocType":
		return
	if any(isinstance(p, dict) and p.get("role") == "All" for p in meta.get("permissions") or []):
		add("SEC-24", rel, 1, meta.get("name", path.stem))


def scan_pyproject(repo):
	path = repo / "pyproject.toml"
	if path.exists() and "frappe-dependencies" not in path.read_text(encoding="utf-8"):
		add("VER-01", path.name, 1, 'add [tool.bench.frappe-dependencies] frappe = ">=15.0.0,<17.0.0"')


def scan_doc_event_handlers(hooks_path, repo):
	"""PY-07: handlers registered in doc_events should accept (doc, method=None)."""
	tree = ast.parse(hooks_path.read_text(encoding="utf-8"))
	targets = set()
	for node in tree.body:
		if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "doc_events":
			try:
				for events in ast.literal_eval(node.value).values():
					for value in events.values():
						targets.update(value if isinstance(value, list) else [value])
			except ValueError:
				return
	for target in targets:
		module, _, func_name = target.rpartition(".")
		path = repo / (module.replace(".", "/") + ".py")
		if not path.exists():
			continue
		for node in ast.parse(path.read_text(encoding="utf-8")).body:
			if isinstance(node, ast.FunctionDef) and node.name == func_name:
				args = node.args.args
				if len(args) >= 2 and len(node.args.defaults) == 0:
					add("PY-07", str(path.relative_to(repo.parent)), node.lineno, f"{func_name}: method has no default")


JS_RULES = [
	("JS-04", re.compile(r"\bcur_frm\b")),
	("MR-5", re.compile(r"\$c_obj\s*\(")),
	("JS-08", re.compile(r"\.get_query\s*=|\badd_fetch\s*\(")),
	("JS-10", re.compile(r"async\s*:\s*false")),
	("JS-06", re.compile(r"^\s*(validate|before_save)\s*(\(|:\s*function)")),
	("JS-14", re.compile(r"frappe\.(msgprint|throw)\s*\(\s*(['\"`])(?!\s*$)")),
	("TR-01", re.compile(r"\b__\(\s*(`[^`]*\$\{|(['\"])[^'\"]*\2\s*\+)")),
]
JS_LOOP = re.compile(r"\.forEach\s*\(|\$\.each\s*\(|\bfor\s*\(|\.map\s*\(")
JS_CALL = re.compile(r"frappe\.call\s*\(|frappe\.db\.get_value\s*\(|frappe\.xcall\s*\(")


def scan_js(path, rel):
	text = path.read_text(encoding="utf-8", errors="replace")
	lines = text.splitlines()
	loop_depth_until = -1
	save_hook_until = -1
	for i, line in enumerate(lines, 1):
		if re.search(r"^\s*(validate|before_save)\s*(\(|:\s*function)", line):
			save_hook_until = i + 25
		if i <= save_hook_until and re.search(r"\.set_value\s*\(|frm\.doc\.\w+\s*=[^=]", line):
			add("JS-05", rel, i, "value set in a JS validate/before_save hook (move to Python): " + line.strip()[:60])
		for rule, rx in JS_RULES:
			if rx.search(line):
				add(rule, rel, i, line.strip()[:70])
		if JS_LOOP.search(line):
			loop_depth_until = i + 15
		if i <= loop_depth_until:
			if JS_CALL.search(line):
				add("JS-11", rel, i, "server call near a loop (check)")
			if "refresh_field" in line:
				add("JS-12", rel, i, "refresh_field near a loop (check)")
	scan_text(text, rel, ["JS-19"])


def app_imports_of(py_files):
	found = set()
	for path in py_files:
		try:
			tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
		except SyntaxError:
			continue
		for node in ast.walk(tree):
			if isinstance(node, ast.ImportFrom) and node.module:
				found.add(node.module.split(".")[0])
			elif isinstance(node, ast.Import):
				found.update(a.name.split(".")[0] for a in node.names)
	return {a for a in found if a in FRAMEWORK_PKGS}


def main():
	parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
	parser.add_argument("repo")
	parser.add_argument("--json")
	parser.add_argument("--max", type=int, default=15, help="locations to show per rule")
	parser.add_argument("--include-tests", action="store_true")
	args = parser.parse_args()
	repo = Path(args.repo).resolve()
	skip = ("node_modules", "/dist/", "/.git/", "__pycache__")
	files = [p for p in repo.rglob("*") if p.is_file() and not any(s in str(p) for s in skip)]
	py_files = [p for p in files if p.suffix == ".py"]
	for path in py_files:
		rel = str(path.relative_to(repo.parent))
		is_test = "/tests/" in rel or path.name.startswith("test_") or "/patches/" in rel
		if is_test and not args.include_tests:
			scan_text(path.read_text(encoding="utf-8", errors="replace"), rel, ["TST-11"])
			continue
		scan_python(path, rel, is_test)
	for path in (p for p in files if p.suffix == ".js" and not p.name.endswith(".min.js")):
		scan_js(path, str(path.relative_to(repo.parent)))
	hooks = next((p for p in py_files if p.name == "hooks.py" and p.parent.parent == repo), None)
	if hooks:
		scan_hooks(hooks, str(hooks.relative_to(repo.parent)), app_imports_of(py_files) - {repo.name})
		scan_doc_event_handlers(hooks, repo)
		scan_hook_functions(hooks, repo, "has_permission", check_has_permission)
		scan_pyproject(repo)
	for path in (p for p in files if p.suffix == ".json" and "/doctype/" in str(p)):
		scan_doctype_json(path, str(path.relative_to(repo.parent)))
	if "CUS-09" in hits:
		hits["CUS-11"] = list(hits["CUS-09"])
	report(args.max)
	if args.json:
		Path(args.json).write_text(json.dumps(hits, indent=1))


def report(limit):
	order = sorted(hits, key=lambda r: ({"MUST": 0, "AVOID": 1, "SHOULD": 2}.get(LEVELS.get(r), 3), r))
	print("# Standards scan (candidates: read the code before reporting)\n")
	print("| Rule | Level | Hits | What |\n|---|---|---|---|")
	for rule in order:
		print(f"| {rule} | {LEVELS.get(rule, '-')} | {len(hits[rule])} | {TITLES.get(rule, '')} |")
	for rule in order:
		print(f"\n## {rule}: {TITLES.get(rule, '')} ({len(hits[rule])})")
		for loc in hits[rule][:limit]:
			print(f"- {loc}")
		if len(hits[rule]) > limit:
			print(f"- ... {len(hits[rule]) - limit} more")


if __name__ == "__main__":
	sys.exit(main())
