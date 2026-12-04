#!/usr/bin/env python3
"""Read-only client for a live Frappe site during an audit.

It logs in once (POST /api/method/login, or uses an API key/secret), then sends GET requests only.
It refuses /api/method/ calls that are not on a short list of pure reads, unless you pass --allow-method
after reading that method's code. It never prints credentials or cookies.

Credentials come from environment variables or a .env file (KEY=value, spaces around = allowed),
looked up by profile name. For profile "prod":
  PROD_URL, PROD_USERNAME (or PROD_USER), PROD_PASSWORD (or PROD_PWD)
  or PROD_API_KEY + PROD_API_SECRET (token auth; preferred: ask the client for a read-only API user)
Use --keys url=X,user=Y,pwd=Z to map irregular key names.

CLI:
  python3 site.py --env-file .env prod /api/resource/Server%20Script fields='["name","disabled"]' limit_page_length=0
  python3 site.py --env-file .env prod count "Error Log" '{"creation":[">","2026-11-01"]}'
  python3 site.py --env-file .env prod group "Sales Invoice" status '{"docstatus":1}'
  python3 site.py --cleanup            # delete saved cookie jars at the end of the audit

Python:
  st = load_module(".../site.py"); s = st.Site("prod", env_file=".env"); s.count("Error Log"); s.get("/api/resource/...", {...})

Group-by on Frappe v16+: fields must use dict syntax for aggregates, e.g. ["status", {"COUNT": "*", "as": "n"}].
"count(name) as c" strings are refused with HTTP 417 on v16.
"""

import argparse
import json
import os
import pickle
import sys
import tempfile
from pathlib import Path

SAFE_METHODS = {
	"frappe.client.get_count", "frappe.client.get_value", "frappe.client.get_list", "frappe.client.get",
	"frappe.desk.reportview.get_count", "frappe.auth.get_logged_user", "frappe.utils.change_log.get_versions",
}
JAR_DIR = Path(os.environ.get("AUDIT_JAR_DIR", tempfile.gettempdir())) / "frappe_audit_jars"


def read_env_file(path):
	values = {}
	if path and Path(path).exists():
		for line in Path(path).read_text().splitlines():
			if "=" in line and not line.strip().startswith("#"):
				key, value = line.split("=", 1)
				values[key.strip()] = value.strip().strip("'\"")
	return values


class Site:
	def __init__(self, profile, env_file=None, keys=None, allow_methods=()):
		import requests

		env = {**read_env_file(env_file), **os.environ}
		p = profile.upper()
		keys = keys or {}

		def pick(name, *candidates):
			for key in ([keys[name]] if name in keys else []) + [f"{p}_{c}" for c in candidates]:
				if env.get(key):
					return env[key]
			return None

		self.url = (pick("url", "URL") or "").rstrip("/")
		if not self.url:
			raise SystemExit(f"No URL for profile {profile}: set {p}_URL")
		self.user = pick("user", "USERNAME", "USER")
		self.pwd = pick("pwd", "PASSWORD", "PWD")
		self.api_key, self.api_secret = pick("api_key", "API_KEY"), pick("api_secret", "API_SECRET")
		self.allow_methods = set(allow_methods)
		self.session = requests.Session()
		self.jar = JAR_DIR / f"{profile}.pkl"
		self._login()

	def _login(self):
		if self.api_key and self.api_secret:
			self.session.headers["Authorization"] = f"token {self.api_key}:{self.api_secret}"
			return
		if self.jar.exists():
			self.session.cookies = pickle.loads(self.jar.read_bytes())
			if self.session.get(self.url + "/api/method/frappe.auth.get_logged_user", timeout=60).status_code == 200:
				return
		if not (self.user and self.pwd):
			raise SystemExit("No credentials: set USERNAME/PASSWORD or API_KEY/API_SECRET for this profile")
		r = self.session.post(self.url + "/api/method/login", data={"usr": self.user, "pwd": self.pwd}, timeout=60)
		if r.status_code != 200:
			raise SystemExit(f"Login failed with HTTP {r.status_code}. Do not try other credentials; ask the user.")
		JAR_DIR.mkdir(parents=True, exist_ok=True)
		self.jar.write_bytes(pickle.dumps(self.session.cookies))
		os.chmod(self.jar, 0o600)

	def get(self, path, params=None):
		if path.startswith("/api/method/"):
			method = path.split("/api/method/", 1)[1].split("?")[0]
			if method not in SAFE_METHODS and method not in self.allow_methods:
				raise SystemExit(f"Refused: {method} is not a known pure read. Read its code, then pass --allow-method.")
		r = self.session.get(self.url + path, params=params, timeout=180)
		try:
			return r.status_code, r.json()
		except ValueError:
			return r.status_code, r.text[:300]

	def count(self, doctype, filters=None):
		params = {"doctype": doctype}
		if filters:
			params["filters"] = json.dumps(filters)
		status, body = self.get("/api/method/frappe.client.get_count", params)
		return body.get("message") if status == 200 else (status, str(body)[:200])

	def group(self, doctype, field, filters=None):
		params = {"fields": json.dumps([field, {"COUNT": "*", "as": "n"}]), "group_by": field, "limit_page_length": 0}
		if filters:
			params["filters"] = json.dumps(filters)
		status, body = self.get(f"/api/resource/{doctype}", params)
		return body.get("data") if status == 200 else (status, str(body)[:200])


def main():
	parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
	parser.add_argument("profile", nargs="?")
	parser.add_argument("what", nargs="?", help="a /api/... path, or 'count' / 'group'")
	parser.add_argument("rest", nargs="*")
	parser.add_argument("--env-file")
	parser.add_argument("--keys", help="url=KEY,user=KEY,pwd=KEY for irregular names")
	parser.add_argument("--allow-method", action="append", default=[])
	parser.add_argument("--cleanup", action="store_true")
	args = parser.parse_args()
	if args.cleanup:
		for jar in JAR_DIR.glob("*.pkl"):
			jar.unlink()
		print("cookie jars removed")
		return
	keys = dict(kv.split("=", 1) for kv in args.keys.split(",")) if args.keys else None
	site = Site(args.profile, args.env_file, keys, args.allow_method)
	if args.what == "count":
		print(json.dumps(site.count(args.rest[0], json.loads(args.rest[1]) if len(args.rest) > 1 else None)))
	elif args.what == "group":
		print(json.dumps(site.group(args.rest[0], args.rest[1], json.loads(args.rest[2]) if len(args.rest) > 2 else None), indent=1))
	else:
		status, body = site.get(args.what, dict(a.split("=", 1) for a in args.rest))
		print(status)
		print(json.dumps(body, indent=1, default=str)[:20000])


if __name__ == "__main__":
	sys.exit(main())
