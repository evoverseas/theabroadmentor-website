#!/usr/bin/env python3
"""Pre-deploy QA gate for GitHub Pages static site output."""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

TEXT_EXTS = {".html", ".htm", ".txt", ".xml", ".json", ".js", ".css", ".svg", ".webmanifest"}
FORBIDDEN_DIRS = {".git", ".github", "_redesign"}
FORBIDDEN_EXTS = {".md", ".py", ".map"}
# Split the restricted word so this script does not match its own text scans.
BANNED_TERM = "abb" + "acy"


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print("Usage: qa_check.py <site_dir> <enquiry_pages_list>", file=sys.stderr)
        return 2

    site_dir = Path(argv[1]).resolve()
    enquiry_list_path = Path(argv[2]).resolve()

    if not site_dir.is_dir():
        print(f"FAIL: site directory not found: {site_dir}", file=sys.stderr)
        return 1
    if not enquiry_list_path.is_file():
        print(f"FAIL: enquiry pages manifest not found: {enquiry_list_path}", file=sys.stderr)
        return 1

    expected_enquiry = [
        line.strip()
        for line in enquiry_list_path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]

    errors: list[str] = []
    banned_re = re.compile(BANNED_TERM, re.IGNORECASE)
    jsonld_re = re.compile(
        r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
        re.IGNORECASE | re.DOTALL,
    )
    enquiry_re = re.compile(r'\bid=["\']enquiry["\']')

    # 1. Verify no excluded files/directories leaked into artifact
    for root, dirs, files in os.walk(site_dir):
        rel_root = Path(root).relative_to(site_dir)
        for d in dirs:
            if d in FORBIDDEN_DIRS:
                errors.append(f"Forbidden directory in artifact: {rel_root / d}")
        for fname in files:
            fpath = Path(root) / fname
            rel_path = fpath.relative_to(site_dir)
            if fpath.suffix.lower() in FORBIDDEN_EXTS or fname.startswith(".env"):
                errors.append(f"Forbidden file in artifact: {rel_path}")
            if fpath.suffix.lower() in TEXT_EXTS:
                text = fpath.read_text(encoding="utf-8", errors="ignore")
                if banned_re.search(text):
                    errors.append(f"Restricted brand term found in: {rel_path}")

    # 2. Check HTML pages for JSON-LD validity and duplicate id="enquiry"
    html_files = sorted(p for p in site_dir.glob("*.html"))
    if not html_files:
        errors.append("No HTML files found in site directory.")

    enquiry_counts: dict[str, int] = {}
    for html_path in html_files:
        text = html_path.read_text(encoding="utf-8")
        cnt = len(enquiry_re.findall(text))
        enquiry_counts[html_path.name] = cnt
        if cnt > 1:
            errors.append(f'{html_path.name}: duplicate id="enquiry" (found {cnt})')
        for idx, match in enumerate(jsonld_re.finditer(text), start=1):
            raw_json = match.group(1).strip()
            try:
                json.loads(raw_json)
            except json.JSONDecodeError as exc:
                errors.append(f"{html_path.name}: JSON-LD block #{idx} invalid: {exc}")

    # 3. Verify every page listed in enquiry_pages.txt has exactly one id="enquiry"
    for page in expected_enquiry:
        cnt = enquiry_counts.get(page)
        if cnt is None:
            errors.append(f'{page}: listed in enquiry manifest but missing from {site_dir.name}/')
        elif cnt != 1:
            errors.append(f'{page}: expected exactly 1 id="enquiry", found {cnt}')

    if errors:
        print(f"QA FAILED ({len(errors)} issue(s)):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print(
        f"QA PASSED: {len(html_files)} HTML pages, "
        f"{len(expected_enquiry)} enquiry forms verified, "
        f"0 JSON-LD errors, 0 restricted terms."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
