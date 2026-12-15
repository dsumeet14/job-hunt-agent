#!/usr/bin/env bash
# Build job-hunt-agent.skill (a zip of the skill folder) for uploading to claude.ai.
# Uses `zip` when available, otherwise Python's zipfile (e.g. Git Bash on Windows).
set -euo pipefail
cd "$(dirname "$0")"
rm -f job-hunt-agent.skill
if command -v zip >/dev/null 2>&1; then
  zip -qr job-hunt-agent.skill job-hunt-agent \
    -x "*/__pycache__/*" "*.pyc" "*.DS_Store" "job-hunt-agent/.claude-plugin/*"
else
  PY=$(command -v python3 || command -v python)
  "$PY" - <<'EOF'
import os, zipfile
with zipfile.ZipFile("job-hunt-agent.skill", "w", zipfile.ZIP_DEFLATED) as z:
    for root, dirs, files in os.walk("job-hunt-agent"):
        dirs[:] = sorted(d for d in dirs if d not in ("__pycache__", ".claude-plugin"))
        for f in sorted(files):
            if not f.endswith(".pyc") and f != ".DS_Store":
                z.write(os.path.join(root, f), os.path.join(root, f).replace(os.sep, "/"))
EOF
fi
echo "Created job-hunt-agent.skill"
