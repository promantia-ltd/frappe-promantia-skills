#!/usr/bin/env python3
"""Build the client review page (one self-contained HTML file) from an audit output folder.

Reads, from <out-dir>:
  risk_register.csv                  findings (the canonical register)
  page_content/<tab>.md              optional short tab texts (overview.md, performance.md, flow.md, config.md,
                                     integrations.md, code.md, quality.md, standards.md, known.md, how.md,
                                     roadmap.md, questions.md); if missing, the full report file is used
  page_content/cards.json            optional {ID: {title, issue, why, fix}} rewritten card text
  page_content/standards_map.json    optional {ID: [rule IDs]} shown as "Rules broken"
  page_content/snippet_overrides.json optional {ID: "apps/<app>/<path>.py:<start>-<end>"} to pin a code excerpt

Code excerpts are quoted verbatim from <bench>/apps by the first apps/<custom_app>/...:<line> in Evidence_Location.

Usage:
  python3 build_review_page.py --out-dir <folder> --client "Client Name" --apps my_app[,other_app] \\
      --commit "commit abc1234" [--date "December 2026"] [--bench <bench>] [--template <html>]
"""

import argparse
import csv
import json
import re
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
SEVERITY_ORDER = ["Critical", "High", "Medium", "Low", "Info"]
UNSAFE_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+|\b\d{1,3}\.\d{5,}\b|password|secret|api_key|token\s*=", re.I)
MAX_SNIPPET_LINES = 14


def q_number(row):
	digits = re.sub(r"\D", "", row["ID"].split("-", 1)[-1])
	return int(digits or 0)


TABS = [
	("overview", "Overview", "audit_report.md", None),
	("security", "Security", None, lambda r: r["ID"].startswith(("SA-", "S-")) or r["Focus_Area"] == "Security and Access"),
	("ledger", "Accounting, stock and payroll", None, lambda r: r["ID"].startswith("D-")),
	("performance", "Performance and reliability", "runtime_health.md", lambda r: r["ID"].startswith(("PF-", "C-", "L-"))),
	("flow", "Business flow", "business_flow_assessment.md", lambda r: r["ID"].startswith("BF-")),
	("config", "Configuration", "configuration_review.md", lambda r: r["ID"].startswith("CF-")),
	("integrations", "Integrations", "integration_assessment.md", lambda r: r["ID"].startswith("I-")),
	("code", "Code and customisation", "code_and_integration_assessment.md", lambda r: r["ID"].startswith(("A-", "H-"))),
	("quality", "Code quality", "code_quality_standards.md", lambda r: r["ID"].startswith("Q-") and q_number(r) < 20),
	("standards", "Coding standards", "standards_compliance.md", lambda r: r["ID"].startswith("Q-") and q_number(r) >= 20),
	("known", "Known issues", "known_issues_section.md", lambda r: r["ID"].startswith("K-")),
	("how", "How the system works", "functional_flow_guide.md", None),
	("roadmap", "Recommendations", "recommendations_roadmap.md", None),
	("questions", "Open questions", "business_questions.md", None),
	("all", "All findings", None, lambda r: True),
]
TAB_PAGE_FILES = {key: f"{key}.md" for key, *_ in TABS if key not in ("security", "ledger", "all")}


def read_json(folder, name):
	path = folder / name
	return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def get_snippet(location, bench, snippet_re):
	match = snippet_re.search(location or "")
	if not match:
		return None
	rel_path, start, end = match.group(1), int(match.group(2)), match.group(3)
	end = min(int(end) if end else start + 6, start + MAX_SNIPPET_LINES - 1)
	source = bench / "apps" / rel_path
	if not source.is_file():
		return None
	lines = source.read_text(encoding="utf-8", errors="replace").splitlines()[start - 1 : end]
	text = "\n".join(lines)
	if not text.strip() or UNSAFE_RE.search(text):
		return None
	return {"ref": f"{rel_path}:{start}-{start + len(lines) - 1}", "code": text}


def read_register(out_dir, bench, snippet_re):
	content = out_dir / "page_content"
	with open(out_dir / "risk_register.csv", newline="", encoding="utf-8") as f:
		rows = list(csv.DictReader(f))
	cards = read_json(content, "cards.json")
	rules = read_json(content, "standards_map.json")
	overrides = read_json(content, "snippet_overrides.json")
	for row in rows:
		row["page"] = cards.get(row["ID"], {})
		row["rules"] = ", ".join(rules.get(row["ID"], []))
		row["snippet"] = get_snippet(overrides.get(row["ID"]) or row.get("Evidence_Location", ""), bench, snippet_re)
	return rows


def read_markdown(out_dir, name, key):
	short = out_dir / "page_content" / TAB_PAGE_FILES.get(key, "-")
	if short.is_file():
		return short.read_text(encoding="utf-8")
	path = out_dir / name if name else None
	return path.read_text(encoding="utf-8") if path and path.exists() else ""


def build_tabs(out_dir, rows):
	tabs = []
	for key, label, md_name, row_filter in TABS:
		ids = [r["ID"] for r in rows if row_filter and row_filter(r)]
		md = read_markdown(out_dir, md_name, key)
		if not ids and not md and key != "all":
			continue
		tabs.append({"key": key, "label": label, "md": md, "ids": ids, "filters": key == "all"})
	return tabs


def main():
	parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
	parser.add_argument("--out-dir", required=True)
	parser.add_argument("--client", required=True)
	parser.add_argument("--apps", required=True, help="comma-separated custom app folder names")
	parser.add_argument("--commit", default="the deployed commit")
	parser.add_argument("--date", default="")
	parser.add_argument("--bench", help="defaults to two levels above --out-dir")
	parser.add_argument("--template", default=str(SKILL_DIR / "assets" / "review_page_template.html"))
	args = parser.parse_args()

	out_dir = Path(args.out_dir).resolve()
	bench = Path(args.bench).resolve() if args.bench else out_dir.parent.parent
	apps = "|".join(re.escape(a.strip()) for a in args.apps.split(","))
	snippet_re = re.compile(rf"apps/((?:{apps})/[\w./-]+?\.(?:py|js|html|json)):(\d+)(?:[-–](\d+))?")

	rows = read_register(out_dir, bench, snippet_re)
	tabs = build_tabs(out_dir, rows)
	shown = {i for t in tabs if t["key"] != "all" for i in t["ids"]}
	missing = [r["ID"] for r in rows if r["ID"] not in shown]
	if missing:
		print("Only in 'All findings':", ", ".join(missing))

	payload = json.dumps({"rows": rows, "tabs": tabs, "severities": SEVERITY_ORDER}, ensure_ascii=False).replace("</", "<\\/")
	html = Path(args.template).read_text(encoding="utf-8")
	html = html.replace("__CLIENT__", args.client).replace("__COMMIT__", args.commit).replace("__DATE__", args.date)
	page = out_dir / f"{args.client} ERPNext Audit Review.html"
	page.write_text(html.replace("/*__DATA__*/null", payload), encoding="utf-8")
	print(f"Wrote {page.name}: {len(rows)} findings, {sum(1 for r in rows if r['snippet'])} with code excerpts")


if __name__ == "__main__":
	main()
