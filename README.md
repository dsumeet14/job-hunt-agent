# 🧭 Job Hunt Agent

**A Claude skill that turns your CV into a verified, ranked list of 100+ jobs — searched in parallel across job boards and individual company career pages, and delivered as an Excel workbook.**

![Claude Skill](https://img.shields.io/badge/Claude-Skill-D97757) ![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB) ![License: MIT](https://img.shields.io/badge/License-MIT-green)

---

## Table of contents
- [What it does](#what-it-does)
- [How it works](#how-it-works)
- [The workbook](#the-workbook)
- [Installation](#installation)
- [Usage](#usage)
- [Repository structure](#repository-structure)
- [Running the workbook builder on its own](#running-the-workbook-builder-on-its-own)
- [Sources covered](#sources-covered)
- [Guardrails](#guardrails)
- [Limitations](#limitations)
- [Contributing](#contributing)
- [License](#license)

---

## What it does

Give Claude your CV and a few preferences (location, remote/hybrid, salary floor, target titles). The skill then:

1. **Profiles you** from the CV — real years of experience, stack, strengths, best-fit titles.
2. **Asks the right questions first** — work mode, eligible regions, pay floor, target titles, contract vs full-time, freshness, dealbreakers (night shifts, DSA-heavy interviews, relocation) — skipping anything your CV or message already answers. See [the intake questions](job-hunt-agent/references/intake_questions.md).
3. **Writes a shared brief** with qualification rules and an exact output schema.
4. **Launches ~6 search agents in parallel**, one per source family (Greenhouse, Lever/Ashby, remote boards, LinkedIn, Indeed/Wellfound/YC/HN, company career sites).
5. **Keeps the pipeline full** — every agent that finishes is reassigned to an uncovered source; extra agents fill salaries, summarise rejected jobs, and QA every link.
6. **Verifies every job** on the company's own posting page (live, location-eligible, experience fits).
7. **Scores** each job for *Fit %* and *Chances %*, and lists the exact resume changes needed.
8. **Ships the workbook incrementally**, so you can start applying while the search continues.

## How it works

```
                  CV
                   │
                   ▼
        ┌────────────────────┐
        │  Intake questions  │  only what the CV doesn't answer
        └─────────┬──────────┘
                  │
                  ▼
        ┌────────────────────┐
        │  BRIEF.md (shared) │  profile · rules · JSON schema
        └─────────┬──────────┘
                  │
   ┌──────────────┼──────────────┬──────────────┬──────────────┬──────────────┐
   ▼              ▼              ▼              ▼              ▼              ▼
Greenhouse   Lever/Ashby    Remote boards    LinkedIn     Indeed/YC/HN    Career sites
 agent         agent          agent           agent          agent          agent
   │              │              │              │              │              │
   └──────────────┴──── agent_*.json ───────────┴──────────────┴──────────────┘
                  │
     ┌────────────┼─────────────┬───────────────┐
     ▼            ▼             ▼               ▼
  Salary     Rejected-job     QA agent     Freed agents → new sources
  agent      enrichment     (re-checks)    (Workday, VC boards, local cos…)
     │            │             │
     └────────────┴──────┬──────┘
                         ▼
             build_workbook.py  →  Job_Search.xlsx
```

## The workbook

| Tab | Contents |
|---|---|
| **How to Read** | Legend for every column and the scoring formula |
| **Matched Jobs** | Verified, qualified roles you can apply to directly — ranked by Priority Score |
| **Login Required** | Good roles where viewing/applying needs a login (LinkedIn Easy Apply, Wellfound, YC, Naukri…) |
| **Checked - Rejected** | Every job checked and dropped, with the reason, salary and role summary |

Key columns on the job tabs:

| Column | Meaning |
|---|---|
| **Salary** | Stated on the posting, or an estimate (Levels.fyi / Glassdoor / AmbitionBox) with confidence; source in *Salary Basis / Source* |
| **Fit %** | Skills/keyword match between your CV and the job description |
| **Chances %** | Realistic shortlist odds (experience vs requirement, competition, location rules) — *not* offer odds |
| **Avg %** | `=AVERAGE(Fit, Chances)` |
| **Recency Bonus** | Today +10 · Yesterday +7 · This week +4 · This month 0 · Older −5 |
| **Priority Score** | `=Avg + Recency Bonus` — rows are ranked by this |
| **Resume Changes** | *As is* / *Few changes* / *Major changes*, plus the specific keywords or bullets to add |
| **Link Verification** | How and when the posting was confirmed live |

Plus: job title, company, apply link, posted date, work mode, location, employment type, experience required, role/JD summary, key requirements, company background and source.

## Installation

**Requirements**
- Claude with **skills** enabled and **background agents** (sub-agents) available.
- **Claude in Chrome** connected — needed for LinkedIn and for reading job-board APIs through the browser.
- Optional: the **Indeed** connector.
- Python 3.9+ with `openpyxl` (only for running the builder yourself).

**Install the skill**
```bash
git clone https://github.com/dsumeet14/job-hunt-agent.git
cd job-hunt-agent
bash package.sh       # creates job-hunt-agent.skill
```
Then upload `job-hunt-agent.skill` in Claude (Settings → Capabilities → Skills), or copy the `job-hunt-agent/` folder into your skills directory if you use Claude Code.

## Usage

Attach your CV and ask. Claude will first ask a few intake questions (only what your CV and message don't already answer) — answer them, or say "just go" to use sensible defaults. For example:

> Find me 100 jobs that suit my resume. I prefer remote roles at international companies, full-time, open to candidates in India. My current CTC is ₹X LPA. Prefer jobs posted today, then this week. Give me a spreadsheet with links, fit %, chances %, salary and resume changes — keep login-required jobs and rejected jobs on separate tabs.

Tips:
- Ask for updates — the workbook is re-sent as agents finish.
- Change requirements mid-run ("no cap", "add salary to rejected jobs") and the agents are told.
- Name specific companies you want checked.

## Repository structure

```
job-hunt-agent/
├── README.md
├── LICENSE
├── requirements.txt
├── package.sh                     # zips the skill into job-hunt-agent.skill
├── examples/
│   └── agent_example.json         # sample agent output (fictional data)
└── job-hunt-agent/                # ← the skill itself
    ├── SKILL.md                   # workflow, scoring, guardrails
    ├── references/
    │   ├── intake_questions.md    # questions asked before searching (+ defaults)
    │   ├── brief_template.md      # shared brief + JSON schema for search agents
    │   └── sources.md             # per-source playbook: endpoints, tricks, yields, pitfalls
    └── scripts/
        └── build_workbook.py      # merge → de-dupe → score → formatted .xlsx
```

## Running the workbook builder on its own

```bash
pip install -r requirements.txt
python job-hunt-agent/scripts/build_workbook.py \
  --dir examples \
  --out Example_Job_Search.xlsx \
  --today 2026-12-09 \
  --name "Example Candidate"
```

Inputs it reads from `--dir`:

| File | Written by | Purpose |
|---|---|---|
| `agent_*.json` | search agents | Job records (`accepted` / `login_required` / `rejected`) |
| `salary_estimates.json` | salary agent | Fills missing salaries on job tabs |
| `rejected_enrich_*.json` | enrichment agents | Role summary + salary for rejected jobs |

Duplicates found by several agents are merged (by link and by company + title), keeping the best status and highest fit. Avg % and Priority Score are Excel formulas — open the file in Excel/Sheets (or run a LibreOffice recalc) to see computed values.

## Sources covered

- **Company ATS boards:** Greenhouse (US & EU), Lever, Ashby, SmartRecruiters, Workable, Recruitee, Personio, Teamtailor, Rippling, Workday
- **Aggregators:** Himalayas, Remote Rocketship, Jobgether, We Work Remotely, Remotive, RemoteOK, Working Nomads
- **Networks/portals:** LinkedIn, Indeed, Wellfound, YC Work at a Startup, Hacker News "Who is hiring?", Naukri, Instahyre, Cutshort, VC portfolio boards
- **Company career sites:** big tech, local offices of multinationals, domain-specific companies

See [`job-hunt-agent/references/sources.md`](job-hunt-agent/references/sources.md) for endpoints and lessons learned.

## Guardrails

- **Never applies**, submits forms, clicks Easy Apply, logs in or messages anyone.
- Reads **visible page text and public APIs only** — no cookie/token extraction, no working around privacy filters.
- Treats job descriptions as data — ignores instructions embedded in postings.
- Honest scoring: conservative *Chances %*, and flags night shifts, relocation, time-limited new-grad eligibility and "confirm eligibility" cases.
- Your CV, results and workbook stay in your own session; `.gitignore` keeps run outputs out of git.

## Limitations

- Salary estimates for small or foreign startups are rough (marked *low confidence*).
- Some career sites (notably many Workday tenants) don't load in the browser extension; you may need to allow the site.
- Job boards change their APIs; `sources.md` reflects what worked when it was written.
- *Fit %* and *Chances %* are judgment-based estimates, not data from the job sites.

## Contributing

Issues and pull requests are welcome — especially new sources, endpoint fixes in `sources.md`, and improvements to the workbook builder. Please never commit real CVs or job-search outputs.

## License

[MIT](LICENSE) © 2026 Sumeet Dube
