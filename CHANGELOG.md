# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/). Workbook column names are a public
contract: minor versions only add columns.

## [1.1.0] - Unreleased

### Added
- **Application deadlines.** Agents record a closing date when the posting states one
  (`deadline`, `deadline_source` in the agent JSON). New columns **Deadline**,
  **Deadline Status** (`Passed`, `Due ≤7 days`, `Due ≤14 days`, `Due ≤30 days`, `Open`,
  `Rolling / no deadline`) and **Freshness** (`New today`, `This week`, `This month`,
  `Stale 30+ days (likely filled)`, `Older, deadline open`, `Reposted`, `Date unknown`),
  as filterable text with conditional colour fills.
- **Closing Soon** tab: every matched or login-required job with an upcoming deadline,
  soonest first, with *Days Left*.
- `scripts/export_deadlines_ics.py` and `build_workbook.py --ics`: upcoming deadlines as an
  `.ics` calendar file with a reminder 3 days before (standard library only).
- `reposted` flag in the agent JSON.
- Filter buttons and a frozen header row on every tab, including How to Read.
- Claude Code plugin marketplace (`.claude-plugin/marketplace.json`,
  `job-hunt-agent/.claude-plugin/plugin.json`): install with
  `/plugin install job-hunt-agent --marketplace dsumeet14/job-hunt-agent`.
- GitHub Pages site in `docs/`, README hero image, social preview, FAQ.
- Smoke tests (`tests/test_smoke.py`) and a CI workflow on Linux and Windows; a release
  workflow that attaches `job-hunt-agent.skill` to each GitHub release.
- Issue templates: "Job source broke", builder bug, feature or new source.
- More fictional examples: Workday, government and new-grad postings with deadlines, a
  reposted job, a duplicate, a salary estimate and a rejected-job enrichment.

### Changed
- Jobs whose stated closing date has passed move to **Checked - Rejected** with the reason
  "Closing date passed (YYYY-MM-DD)".
- **Resume advice never invents.** *What to Change in Resume* now holds only
  `Reword/emphasise: <item already on the CV> → <JD term>` lines and `Gap: <question>` lines
  ("JD wants Kafka. Have you really used it? Add it only if so."). The brief forbids suggesting
  skills, numbers, metrics, titles, employers or certifications the CV doesn't show; facts the
  user confirms in chat count as CV facts. Column names are unchanged.
- How to Read is now a two-column, filterable legend that explains every label.
- SKILL.md description rewritten to trigger on everyday job-search requests; new sections on
  deadlines and on running in hosts without sub-agents or a browser.
- `sources.md`: endpoints re-checked on 2026-12-15, where closing dates appear per source,
  Himalayas `expiryDate` is not a deadline, Workday detail endpoint fields.
- Builder split into `jobdata.py` (stdlib loading, de-dupe, labels) and
  `build_workbook.py` (Excel output); formula cells are located by header name.
- `package.sh` works without `zip` (falls back to Python) and leaves the plugin manifest
  out of the `.skill` file.

### Fixed
- On Windows, agent JSON was read with the system code page, so `₹18–28 LPA` became
  `â‚¹18â€“28 LPA`. Files are now read as UTF-8 (BOM tolerated).
- Text scraped from job postings that starts with `=` is stored as text, never as an Excel
  formula; control characters are stripped and over-long cells truncated instead of
  crashing openpyxl.
- Only a single well-formed `http(s)` URL becomes a hyperlink or a calendar `URL:` line; links
  with whitespace or control characters (which could inject extra `.ics` lines) are dropped.
- Malformed files (bad JSON, `{"jobs": [...]}` wrappers, non-object records, numbers where
  text was expected) are handled with a warning instead of a crash; an empty folder is a
  clear error instead of an empty workbook.

## [1.0.0] - 2026-12-09

### Added
- First release: intake questions, shared brief, parallel search agents across ATS boards,
  aggregators, LinkedIn, Indeed and career sites, and `build_workbook.py` producing
  Matched Jobs, Login Required, Checked - Rejected and How to Read tabs.

[1.1.0]: https://github.com/dsumeet14/job-hunt-agent/compare/3954a9c...v1.1.0
[1.0.0]: https://github.com/dsumeet14/job-hunt-agent/tree/3954a9c
