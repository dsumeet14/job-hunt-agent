#!/usr/bin/env bash
# Build job-hunt-agent.skill (a zip of the skill folder) for uploading to Claude.
set -euo pipefail
cd "$(dirname "$0")"
rm -f job-hunt-agent.skill
zip -r job-hunt-agent.skill job-hunt-agent -x "*/__pycache__/*" "*.pyc" ".DS_Store"
echo "Created job-hunt-agent.skill"
