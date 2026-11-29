#!/usr/bin/env python
"""Pre-commit guard: block staged additions that look like real credentials.

Scans only added lines in the staged diff. Placeholder-looking values
(*, redact, xxx, example, <...>, ${...}) are allowed.

Bypass for a genuine false positive:  SKIP_SECRET_SCAN=1 git commit ...
"""
import os
import re
import subprocess
import sys

if os.environ.get("SKIP_SECRET_SCAN") == "1":
    sys.exit(0)

diff = subprocess.run(
    ["git", "diff", "--cached", "-U0", "--no-color", "--diff-filter=ACMR"],
    capture_output=True, text=True, encoding="utf-8", errors="replace",
).stdout
if not diff:
    sys.exit(0)

PATTERNS = [
    (re.compile(r'"password"\s*:\s*"([^"]{1,})"', re.I), "JSON password field"),
    (re.compile(r'"(api[_-]?key|token|secret)"\s*:\s*"([^"]{12,})"', re.I), "JSON token/secret field"),
    (re.compile(r'gh[pousr]_[A-Za-z0-9]{20,}'), "GitHub token"),
    (re.compile(r'AKIA[0-9A-Z]{16}'), "AWS access key"),
    (re.compile(r'xox[baprs]-[A-Za-z0-9-]{10,}'), "Slack token"),
    (re.compile(r'sk-[A-Za-z0-9]{32,}'), "OpenAI-style key"),
    (re.compile(r'-----BEGIN (RSA |OPENSSH |EC )?PRIVATE KEY-----'), "private key block"),
]
PLACEHOLDER = re.compile(r'(\*|redact|xxx|example|your[_-]?|change[_-]?me|placeholder|<[^>]*>|\$\{)', re.I)

findings = []
current = None
for line in diff.splitlines():
    if line.startswith("+++ b/"):
        current = line[6:]
        continue
    if not line.startswith("+") or line.startswith("+++"):
        continue
    text = line[1:]
    for rx, label in PATTERNS:
        for m in rx.finditer(text):
            value = m.group(m.lastindex) if m.lastindex else m.group(0)
            if PLACEHOLDER.search(value):
                continue
            findings.append((current or "?", label))

if findings:
    print("SECRET SCAN: commit blocked - possible credential in staged changes:", file=sys.stderr)
    seen = set()
    for path, label in findings:
        key = (path, label)
        if key in seen:
            continue
        seen.add(key)
        print(f"  {path}: {label}", file=sys.stderr)
    print("\nRemove the value, use a placeholder, or bypass with SKIP_SECRET_SCAN=1.", file=sys.stderr)
    sys.exit(1)

sys.exit(0)
