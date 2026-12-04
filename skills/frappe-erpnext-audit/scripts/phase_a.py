#!/usr/bin/env python3
"""Phase A inventory of a Frappe bench (read-only, local files and git objects only).

Prints a markdown summary:
- apps on disk: branch, checked-out commit, tag, last commit date, shallow clone or not
- for each custom app: LOC by language, DocTypes (child / single / submittable), reports, print formats,
  fixtures (Custom Field / Property Setter / Notification counts), hooks summary (class overrides,
  doc_events per DocType and "*", whitelisted-method overrides, dashboards, doctype_js, scheduler jobs,
  required_apps), whitelisted / guest / commit / ignore_permissions / frappe.db.sql counts, guest methods
- collisions: the same DocType in override_doctype_class or override_doctype_dashboards of another app,
  and the same method in override_whitelisted_methods, read from each app's hooks.py at the deployed commit
  (or the working tree when no commit is given)

Usage:
  python3 phase_a.py <bench> --custom my_app[,other] [--deployed frappe=f20f92d,erpnext=7474d9e,...]
"""

import argparse
import ast
import json
import re
import subprocess
from collections import Counter
from pathlib import Path


def git(app_dir, *args):
	result = subprocess.run(["git", "-C", str(app_dir), *args], capture_output=True, text=True)
	return result.stdout.strip() if result.returncode == 0 else ""


def hooks_source(app_dir, app, commit=None):
	if commit:
		return git(app_dir, "show", f"{commit}:{app}/hooks.py")
	path = app_dir / app / "hooks.py"
	return path.read_text(encoding="utf-8") if path.exists() else ""


def hooks_dict(src):
	values = {}
	try:
		tree = ast.parse(src)
	except SyntaxError:
		return values
	for node in tree.body:
		if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
			try:
				values[node.targets[0].id] = ast.literal_eval(node.value)
			except ValueError:
				values[node.targets[0].id] = "(not a literal)"
	return values


def app_summary(bench, app):
	app_dir = bench / "apps" / app
	pkg = app_dir / app
	skip = ("node_modules", "/dist/", "__pycache__", "/.git/")
	files = [p for p in app_dir.rglob("*") if p.is_file() and not any(s in str(p) for s in skip)]
	loc = Counter()
	for p in files:
		if p.suffix in (".py", ".js", ".vue", ".html", ".css", ".scss", ".json"):
			loc[p.suffix] += sum(1 for _ in p.open(encoding="utf-8", errors="replace"))
	doctypes = []
	for f in pkg.glob("*/doctype/*/*.json"):
		if f.stem == f.parent.name:
			d = json.loads(f.read_text(encoding="utf-8"))
			doctypes.append(d)
	fixtures = {f.stem: len(json.loads(f.read_text(encoding="utf-8"))) for f in (pkg / "fixtures").glob("*.json")} if (pkg / "fixtures").exists() else {}
	py = [p for p in files if p.suffix == ".py"]
	text = {p: p.read_text(encoding="utf-8", errors="replace") for p in py}
	count = lambda rx: sum(len(re.findall(rx, t)) for t in text.values())
	guests = [f"{p.relative_to(bench / 'apps')}:{t[:m.start()].count(chr(10)) + 1}" for p, t in text.items()
		for m in re.finditer(r"@frappe\.whitelist\([^)]*allow_guest\s*=\s*True", t)]
	hooks = hooks_dict(hooks_source(app_dir, app))
	doc_events = hooks.get("doc_events") if isinstance(hooks.get("doc_events"), dict) else {}
	sched = hooks.get("scheduler_events") if isinstance(hooks.get("scheduler_events"), dict) else {}
	jobs = sum(len(v) if isinstance(v, list) else sum(len(x) for x in v.values()) for v in sched.values())
	print(f"\n## {app}\n")
	print(f"- branch {git(app_dir, 'rev-parse', '--abbrev-ref', 'HEAD')}, commit {git(app_dir, 'rev-parse', '--short', 'HEAD')}, "
		f"last commit {git(app_dir, 'log', '-1', '--format=%cs')}, shallow: {git(app_dir, 'rev-parse', '--is-shallow-repository')}")
	print("- LOC: " + ", ".join(f"{k} {v:,}" for k, v in sorted(loc.items())))
	print(f"- DocTypes: {len(doctypes)} (child {sum(1 for d in doctypes if d.get('istable'))}, single {sum(1 for d in doctypes if d.get('issingle'))}, "
		f"submittable {sum(1 for d in doctypes if d.get('is_submittable'))}); settings DocTypes: {[d['name'] for d in doctypes if d.get('issingle')]}")
	print(f"- reports {len(list(pkg.glob('*/report/*/')))}, print formats {len(list(pkg.glob('*/print_format/*/')))}, fixtures {fixtures}")
	print(f"- override_doctype_class: {list((hooks.get('override_doctype_class') or {}).keys())}")
	print(f"- doc_events: {len(doc_events)} keys; '*' events: {sorted((doc_events.get('*') or {}).keys())}")
	print(f"- override_whitelisted_methods: {len(hooks.get('override_whitelisted_methods') or {})}; dashboards: {list((hooks.get('override_doctype_dashboards') or {}).keys())}")
	print(f"- doctype_js: {len(hooks.get('doctype_js') or {})}; app_include_js: {hooks.get('app_include_js')}; scheduler jobs: {jobs}; required_apps: {hooks.get('required_apps', 'not set')}")
	print(f"- whitelisted {count(r'@frappe.whitelist')}, guest {len(guests)}, frappe.db.commit {count(r'frappe.db.commit')}, "
		f"ignore_permissions {count(r'ignore_permissions')}, frappe.db.sql {count(r'frappe.db.sql')}, set_value {count(r'db.set_value')}")
	for g in guests:
		print(f"  - guest method: {g} (read it now)")
	www = [str(p.relative_to(pkg)) for p in (pkg / "www").rglob("*.py")] if (pkg / "www").exists() else []
	if www:
		print(f"- www pages (may shadow another app's route): {www}")
	return hooks


def main():
	parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
	parser.add_argument("bench")
	parser.add_argument("--custom", required=True)
	parser.add_argument("--deployed", default="", help="app=commit pairs, comma-separated")
	args = parser.parse_args()
	bench = Path(args.bench).resolve()
	custom = [a.strip() for a in args.custom.split(",")]
	deployed = dict(kv.split("=", 1) for kv in args.deployed.split(",") if "=" in kv)

	print("# Phase A inventory\n\n| App | Branch | Checked out | Tag | Last commit | Shallow | Deployed commit in local history |\n|---|---|---|---|---|---|---|")
	apps = sorted(p.name for p in (bench / "apps").iterdir() if (p / ".git").exists())
	for app in apps:
		d = bench / "apps" / app
		dep = deployed.get(app)
		present = "-"
		if dep:
			ok = subprocess.run(["git", "-C", str(d), "cat-file", "-e", f"{dep}^{{commit}}"], capture_output=True).returncode == 0
			present = "yes" if ok else "NO (shallow clone or not fetched: ask the user to fetch, or rate code findings Likely)"
		print(f"| {app} | {git(d, 'rev-parse', '--abbrev-ref', 'HEAD')} | {git(d, 'rev-parse', '--short', 'HEAD')} | "
			f"{git(d, 'describe', '--tags') or '-'} | {git(d, 'log', '-1', '--format=%cs')} | {git(d, 'rev-parse', '--is-shallow-repository')} | {dep or '-'} {present} |")
	print("\nNote: sites/apps.json can be stale; trust git and the live Installed Application list.")

	custom_hooks = {app: app_summary(bench, app) for app in custom}

	print("\n## Collisions with other apps (at deployed commits where given)\n")
	found = False
	for other in (a for a in apps if a not in custom):
		oh = hooks_dict(hooks_source(bench / "apps" / other, other, deployed.get(other)))
		for app, ch in custom_hooks.items():
			for key, note in (("override_doctype_class", "REPLACES: last installed app wins"),
					("override_doctype_dashboards", "dashboards chain: usually harmless"),
					("override_whitelisted_methods", "last one wins")):
				mine, theirs = ch.get(key) or {}, oh.get(key) or {}
				if isinstance(mine, dict) and isinstance(theirs, dict):
					for k in set(mine) & set(theirs):
						found = True
						print(f"- {key} `{k}`: {app} and {other} ({note})")
			mine_de, theirs_de = ch.get("doc_events") or {}, oh.get("doc_events") or {}
			if isinstance(mine_de, dict) and isinstance(theirs_de, dict):
				shared = sorted(set(mine_de) & set(theirs_de) - {"*"})
				if shared:
					print(f"- doc_events on the same DocTypes as {other} (order = install order): {', '.join(shared)}")
	if not found:
		print("- no class, dashboard or method override collisions")


if __name__ == "__main__":
	main()
