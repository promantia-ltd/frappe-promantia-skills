#!/usr/bin/env python3
"""Final checks on an audit output folder before anything is shared.

1. Every expected deliverable exists.
2. Every finding ID cited in a .md file exists in risk_register.csv, or is a merged ID named as "merged into".
3. No file leaks local paths, e-mail addresses, GPS-like coordinates, scratch-file names, credentials,
   or extra words you pass with --forbid (e.g. the local user name).
4. The register has the required columns, no duplicate IDs, and a Severity/Likelihood/Confidence/
   Recommendation on every row.

Usage: python3 check_deliverables.py <out-dir> [--forbid word] [--forbid word] [--no-files-check]
Exit code 1 when a check fails.
"""

import argparse
import csv
import re
import sys
from pathlib import Path

EXPECTED = ["audit_report.md", "security_alerts.md", "technical_audit_report.md", "code_and_integration_assessment.md",
	"integration_assessment.md", "business_flow_assessment.md", "configuration_review.md", "code_quality_standards.md",
	"customisation_inventory.md", "runtime_health.md", "risk_register.csv", "recommendations_roadmap.md",
	"evidence_index.md", "functional_flow_guide.md", "business_questions.md", "data_request_list.md",
	"local_frappe_capability_inventory.md", "handoff_inputs.md", "claude_artifact_prompt.md"]
COLUMNS = ["ID", "Title", "Area", "Focus_Area", "System", "Environment", "App", "App_Version", "DocType_Event",
	"Evidence_Type", "Evidence_Location", "Description", "Technical_Impact", "Business_Impact", "Severity", "Likelihood",
	"Risk_Rating", "Confidence", "Recommendation", "Phase", "Effort", "Quick_Win", "Needs_Runtime_Validation",
	"Related_IDs", "Status"]
ID_RE = re.compile(r"(?<![\w-])(SA|S|D|C|PF|CF|BF|L|I|A|H|Q|K)-\d{1,2}(?![\w-])")
LEAKS = {
	"local path": r"/home/|/Users/|C:\\\\Users",
	"e-mail": r"[\w.+-]+@[\w-]+\.(com|in|org|net|io|co)\b",
	"coordinates": r"\b-?\d{1,3}\.\d{5,}\b",
	"scratch file": r"scratchpad|\braw_[a-z_]+\.md\b",
	"credential": r"(?i)(api_secret|password|pwd|token)\s*[:=]\s*['\"]?[A-Za-z0-9/_+=-]{8,}",
}


def main():
	parser = argparse.ArgumentParser()
	parser.add_argument("out_dir")
	parser.add_argument("--forbid", action="append", default=[])
	parser.add_argument("--no-files-check", action="store_true")
	args = parser.parse_args()
	out = Path(args.out_dir)
	failed = False

	if not args.no_files_check:
		missing = [f for f in EXPECTED if not (out / f).exists()]
		if missing:
			failed = True
			print("Missing deliverables:", ", ".join(missing))

	rows = list(csv.DictReader(open(out / "risk_register.csv", newline="", encoding="utf-8")))
	if rows and list(rows[0].keys()) != COLUMNS:
		failed = True
		print("Register columns differ from the spec:", list(rows[0].keys()))
	ids = [r["ID"] for r in rows]
	dupes = {i for i in ids if ids.count(i) > 1}
	if dupes:
		failed = True
		print("Duplicate IDs:", sorted(dupes))
	empty = [r["ID"] for r in rows if not all(r.get(k) for k in ("Severity", "Likelihood", "Confidence", "Recommendation"))]
	if empty:
		failed = True
		print("Rows missing severity/likelihood/confidence/recommendation:", empty)

	canon = set(ids)
	merged = {x for r in rows for x in re.split(r"[;,\s]+", r.get("Related_IDs", "")) if x}
	files = [p for p in out.rglob("*") if p.is_file() and p.suffix in (".md", ".csv", ".html", ".json")]
	for path in files:
		text = path.read_text(encoding="utf-8", errors="replace")
		if path.suffix == ".md" and path.name != "dedup_map.md":
			unknown = {m.group(0) for m in ID_RE.finditer(text)} - canon
			unknown = {u for u in unknown if not (u in merged and "merged into" in text)}
			if unknown:
				failed = True
				print(f"{path.relative_to(out)}: IDs not in the register: {sorted(unknown)}")
		patterns = dict(LEAKS, **{f"forbidden '{w}'": re.escape(w) for w in args.forbid})
		for name, rx in patterns.items():
			m = re.search(rx, text, re.I if name.startswith("forbidden") else 0)
			if m:
				failed = True
				start = max(m.start() - 40, 0)
				print(f"{path.relative_to(out)}: {name}: ...{text[start:m.end() + 20]!r}")

	print("FAILED" if failed else f"OK: {len(rows)} findings, {len(files)} files checked")
	return 1 if failed else 0


if __name__ == "__main__":
	sys.exit(main())
