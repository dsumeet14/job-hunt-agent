# Job Hunt Agent: AI job search agent (Claude skill)

**Job Hunt Agent is a Claude skill that works as an AI job search agent: give it your CV and get 100+ verified, ranked jobs** from LinkedIn, Indeed, Greenhouse, Lever, Ashby, Workday and company career pages, delivered as an Excel workbook with Fit %, Chances %, application deadlines and resume tips.

![Job Hunt Agent: a CV and one request go in; an Excel workbook of verified, ranked jobs with deadline and freshness labels comes out (fictional example data)](docs/hero.png)

[![Claude Skill](https://img.shields.io/badge/Claude-Skill-D97757)](#install) [![Claude Code plugin](https://img.shields.io/badge/Claude%20Code-plugin-1F3864)](#install) [![Smoke test](https://github.com/dsumeet14/job-hunt-agent/actions/workflows/smoke.yml/badge.svg)](https://github.com/dsumeet14/job-hunt-agent/actions/workflows/smoke.yml) ![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB) ![License: MIT](https://img.shields.io/badge/License-MIT-green)

Works with **Claude Code** (plugin or skill folder) and **claude.ai** (skill upload). The same `SKILL.md` also loads in **Codex** and other Agent Skills hosts; there it runs without parallel agents or the browser extension if the host lacks them. [Example workbook](examples/Example_Job_Search.xlsx) · [Website](https://dsumeet14.github.io/job-hunt-agent/) · [Changelog](CHANGELOG.md)

---

## Table of contents
- [Install](#install)
- [What it does](#what-it-does)
- [How it works](#how-it-works)
- [The workbook](#the-workbook)
- [Deadlines, freshness and your calendar](#deadlines-freshness-and-your-calendar)
- [Usage](#usage)
- [Running the workbook builder on its own](#running-the-workbook-builder-on-its-own)
- [Repository structure](#repository-structure)
- [Sources covered](#sources-covered)
- [Guardrails](#guardrails)
- [Limitations](#limitations)
- [FAQ](#faq)
- [More career skills](#more-career-skills)
- [Contributing](#contributing)
- [License](#license)

---

## Install

| Where you use it | One line |
|---|---|
| **Claude Code** (plugin, v2.1.275+) | `/plugin install job-hunt-agent --marketplace dsumeet14/job-hunt-agent` |
| **Claude Code** (any version, from a terminal) | `claude plugin marketplace add dsumeet14/job-hunt-agent && claude plugin install job-hunt-agent@job-hunt-agent` |
| **Any agent, via [skills.sh](https://skills.sh)** | `npx skills add dsumeet14/job-hunt-agent` (add `-g` for all projects, `-a codex` or `-a claude-code` to pick the agent) |
| **Codex** | `git clone --depth 1 https://github.com/dsumeet14/job-hunt-agent /tmp/jha && mkdir -p ~/.agents/skills && cp -r /tmp/jha/job-hunt-agent ~/.agents/skills/` |
| **claude.ai** | Download [`job-hunt-agent.skill`](https://github.com/dsumeet14/job-hunt-agent/releases/latest/download/job-hunt-agent.skill) from the latest release, then upload it in **Settings → Capabilities → Skills** |

Other ways: copy the `job-hunt-agent/` folder into `~/.claude/skills/` for Claude Code, or build the `.skill` file yourself with `bash package.sh`. Update the plugin later with `claude plugin marketplace update job-hunt-agent`.

**Requirements**
- Claude with **skills** and **background agents** (sub-agents). Without sub-agents the skill searches one source at a time.
- **Claude in Chrome** connected: needed for LinkedIn and for reading job-board APIs through the browser.
- Optional: the **Indeed** connector.
- Python 3.9+ with `openpyxl` for the workbook builder (`pip install -r requirements.txt`). The calendar export needs only the standard library.

## What it does

Give Claude your CV and a few preferences (location, remote/hybrid, salary floor, target titles). The skill then:

1. **Profiles you** from the CV: real years of experience, stack, strengths, best-fit titles.
2. **Asks the right questions first**: work mode, eligible regions, pay floor, target titles, contract vs full-time, freshness, dealbreakers (night shifts, DSA-heavy interviews, relocation), skipping anything your CV or message already answers. See [the intake questions](job-hunt-agent/references/intake_questions.md).
3. **Writes a shared brief** with qualification rules and an exact output schema.
4. **Launches ~6 search agents in parallel**, one per source family (Greenhouse, Lever/Ashby, remote boards, LinkedIn, Indeed/Wellfound/YC/HN, company career sites).
5. **Keeps the pipeline full**: every agent that finishes is reassigned to an uncovered source; extra agents fill salaries, summarise rejected jobs, and QA every link.
6. **Verifies every job** on the company's own posting page (live, location-eligible, experience fits).
7. **Scores** each job for *Fit %* and *Chances %*, and gives [honest resume advice](#honest-resume-advice): rewording of what your CV already shows, with gaps asked as questions. It never tells you to add skills or numbers you don't have.
8. **Flags deadlines**: postings with a stated closing date land on a **Closing Soon** tab, labelled *Due ≤7 days*, *Due ≤14 days* and so on, with an optional calendar file.
9. **Ships the workbook incrementally**, so you can start applying while the search continues.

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
       build_workbook.py  →  Job_Search.xlsx  (+ deadlines.ics)
```

## The workbook

Open the [example workbook](examples/Example_Job_Search.xlsx) (fictional data) to see it.

| Tab | Contents |
|---|---|
| **How to Read** | Legend for every column, label and the scoring formula |
| **Matched Jobs** | Verified, qualified roles you can apply to directly, ranked by Priority Score |
| **Closing Soon** | Every matched or login-required job with a stated closing date still ahead, soonest first, with *Days Left* |
| **Login Required** | Good roles where viewing/applying needs a login (LinkedIn Easy Apply, Wellfound, YC, Naukri…) |
| **Checked - Rejected** | Every job checked and dropped, with the reason, salary and role summary. Jobs whose deadline passed move here automatically |

Every tab has **filter buttons and a frozen header row**.

Key columns on the job tabs:

| Column | Meaning |
|---|---|
| **Salary** | Stated on the posting, or an estimate (Levels.fyi / Glassdoor / AmbitionBox) with confidence; source in *Salary Basis / Source* |
| **Fit %** | Skills/keyword match between your CV and the job description |
| **Chances %** | Realistic shortlist odds (experience vs requirement, competition, location rules), *not* offer odds |
| **Avg %** | `=AVERAGE(Fit, Chances)` |
| **Recency Bonus** | Today +10 · Yesterday +7 · This week +4 · This month 0 · Older −5 |
| **Priority Score** | `=Avg + Recency Bonus`; rows are ranked by this |
| **Deadline** *(new in 1.1)* | Closing date stated on the posting; blank when there is none |
| **Deadline Status** *(new in 1.1)* | Urgency label, see below |
| **Freshness** *(new in 1.1)* | Posting-age label, see below |
| **Resume Changes** | *As is* (CV already fits) / *Few changes* (reword or reorder what your CV shows) / *Major changes* (heavy rewording, or several gaps to answer first) |
| **What to Change in Resume** | One item per line: `Reword/emphasise: <your CV item> → <JD term>`, or `Gap: <question>`. See [Honest resume advice](#honest-resume-advice) |
| **Link Verification** | How and when the posting was confirmed live |

Plus: job title, company, apply link, posted date, work mode, location, employment type, experience required, role/JD summary, key requirements, company background and source. Column names never change between versions (other tools read the workbook by header name); new versions only add columns.

### Honest resume advice

Made-up details on a CV are a red flag to recruiters, and you have to defend every line in an interview. So the resume advice only ever does two things:

| Line starts with | What it means | Example |
|---|---|---|
| `Reword/emphasise:` | Something already on your CV, worded the way the job description words it | `Reword/emphasise: "order-sync worker on a job queue" → "event-driven services"` |
| `Gap:` | Something the job wants that your CV doesn't show, asked as a question. Add it only if it's true, in your own words | `Gap: JD wants Kafka. Have you really used it? Add it only if so.` |

It never suggests skills, experience, numbers, metrics, job titles, employers or certifications that your CV doesn't show. Facts you confirm in the chat (for example a skill missing from your CV) count as CV facts.

## Deadlines, freshness and your calendar

Most private-sector postings have no deadline, but Workday postings, government jobs, graduate programmes and many JDs ("apply by…", "applications close…") do. Agents record the date only when the posting states it; they never guess one.

| Deadline Status | Fill | Meaning |
|---|---|---|
| `Passed` | ⬜ grey | Closing date has passed: moved to *Checked - Rejected* |
| `Due ≤7 days` | 🟥 red | Closes within 7 days, including today |
| `Due ≤14 days` | 🟧 orange | Closes in 8–14 days |
| `Due ≤30 days` | 🟨 yellow | Closes in 15–30 days |
| `Open` | 🟩 green | More than 30 days left |
| `Rolling / no deadline` | 🟦 blue | No closing date stated, or "open until filled" |

| Freshness | Meaning |
|---|---|
| `New today` | Posted today |
| `This week` | Posted 1–7 days ago |
| `This month` | Posted 8–29 days ago |
| `Stale 30+ days (likely filled)` | 30+ days old with no deadline ahead: often already filled |
| `Older, deadline open` | 30+ days old, but the stated closing date is still ahead |
| `Reposted` | The board marks it as reposted, or the same role was seen under an older ID |
| `Date unknown` | No posting date found |

Labels are plain text, so you can filter and sort on them in Excel, Google Sheets or LibreOffice, and they are colour-filled with conditional formatting. They are computed for the build date; rebuild to refresh them.

**Calendar:** add `--ics deadlines.ics` to the build command (or run `export_deadlines_ics.py`) to get one all-day event per upcoming deadline, with a reminder 3 days before. Import it into Google Calendar, Outlook or Apple Calendar.

## Usage

Attach your CV and ask. Claude will first ask a few intake questions (only what your CV and message don't already answer). Answer them, or say "just go" to use sensible defaults. For example:

> Find me 100 jobs that suit my resume. I prefer remote roles at international companies, full-time, open to candidates in India. My current CTC is ₹X LPA. Prefer jobs posted today, then this week. Give me a spreadsheet with links, fit %, chances %, salary and resume changes. Keep login-required jobs and rejected jobs on separate tabs, and flag anything with a closing date.

Tips:
- Ask for updates: the workbook is re-sent as agents finish.
- Change requirements mid-run ("no cap", "add salary to rejected jobs") and the agents are told.
- Name specific companies you want checked.
- Ask for the calendar file if the Closing Soon tab has rows.

## Running the workbook builder on its own

```bash
pip install -r requirements.txt
python job-hunt-agent/scripts/build_workbook.py \
  --dir examples \
  --out Example_Job_Search.xlsx \
  --today 2026-12-09 \
  --name "Example Candidate" \
  --ics deadlines.ics            # optional
```

Calendar only (standard library, no `openpyxl` needed):

```bash
python job-hunt-agent/scripts/export_deadlines_ics.py --dir examples --out deadlines.ics --today 2026-12-09
```

Inputs it reads from `--dir`:

| File | Written by | Purpose |
|---|---|---|
| `agent_*.json` | search agents | Job records (`accepted` / `login_required` / `rejected`), schema in [`brief_template.md`](job-hunt-agent/references/brief_template.md). Optional fields `deadline` (YYYY-MM-DD), `deadline_source` and `reposted` drive the new labels |
| `salary_estimates.json` | salary agent | Fills missing salaries on job tabs |
| `rejected_enrich_*.json` | enrichment agents | Role summary + salary for rejected jobs |

Duplicates found by several agents are merged (by link and by company + title), keeping the best status and highest fit. Files are read as UTF-8 on every OS, bad files are skipped with a warning, and scraped text is always written as text (never as an Excel formula). Avg % and Priority Score are Excel formulas: open the file in Excel/Sheets (or run a LibreOffice recalc) to see computed values.

Tests: `python -m unittest discover -s tests -v` builds the example workbook and checks tabs, columns, labels, filters and the calendar file. CI runs it on Linux and Windows.

## Repository structure

```
job-hunt-agent/
├── README.md
├── CHANGELOG.md
├── LICENSE
├── requirements.txt
├── package.sh                     # zips the skill into job-hunt-agent.skill (for claude.ai)
├── .claude-plugin/
│   └── marketplace.json           # Claude Code plugin marketplace (one plugin)
├── examples/                      # fictional agent output + the workbook built from it
├── docs/                          # GitHub Pages site, hero image, social preview
├── tests/test_smoke.py            # builds the example workbook and checks it
├── tools/render_previews.py       # regenerates docs/hero.png and docs/social-preview.png
└── job-hunt-agent/                # ← the skill itself (also the plugin root)
    ├── .claude-plugin/plugin.json
    ├── SKILL.md                   # workflow, scoring, deadlines, guardrails
    ├── references/
    │   ├── intake_questions.md    # questions asked before searching (+ defaults)
    │   ├── brief_template.md      # shared brief + JSON schema for search agents
    │   └── sources.md             # per-source playbook: endpoints, tricks, yields, pitfalls
    └── scripts/
        ├── build_workbook.py      # merge → de-dupe → score → label → formatted .xlsx
        ├── export_deadlines_ics.py# upcoming deadlines → .ics calendar
        └── jobdata.py             # shared loading, de-dupe and label logic (stdlib only)
```

## Sources covered

- **Company ATS boards:** Greenhouse (US & EU), Lever, Ashby, SmartRecruiters, Workable, Recruitee, Personio, Teamtailor, Rippling, Workday
- **Aggregators:** Himalayas, Remote Rocketship, Jobgether, We Work Remotely, Remotive, RemoteOK, Working Nomads
- **Networks/portals:** LinkedIn, Indeed, Wellfound, YC Work at a Startup, Hacker News "Who is hiring?", Naukri, Instahyre, Cutshort, VC portfolio boards
- **Company career sites:** big tech, local offices of multinationals, domain-specific companies, government and graduate-programme pages (for deadlines)

See [`job-hunt-agent/references/sources.md`](job-hunt-agent/references/sources.md) for endpoints and lessons learned. Public endpoints were last re-checked on 2026-12-15. If one breaks, please [open a "Job source broke" issue](https://github.com/dsumeet14/job-hunt-agent/issues/new/choose).

## Guardrails

- **Never applies**, submits forms, clicks Easy Apply, logs in or messages anyone.
- Reads **visible page text and public APIs only**: no cookie/token extraction, no working around privacy filters.
- Never suggests adding skills or experience your CV doesn't show; gaps are listed as questions.
- Treats job descriptions as data and ignores instructions embedded in postings.
- Honest scoring: conservative *Chances %*, and flags night shifts, relocation, time-limited new-grad eligibility and "confirm eligibility" cases.
- Your CV, results and workbook stay in your own session; `.gitignore` keeps run outputs out of git.

## Limitations

- Salary estimates for small or foreign startups are rough (marked *low confidence*).
- Some career sites (notably many Workday tenants) don't load in the browser extension; you may need to allow the site.
- Job boards change their APIs; `sources.md` reflects what worked when it was last checked.
- *Fit %* and *Chances %* are judgment-based estimates, not data from the job sites.
- Deadlines are only as good as the posting: most jobs state none, and some close early.

## FAQ

**What is Job Hunt Agent?**
An open-source Claude skill (an "AI job search agent") that reads your CV, searches job boards and company career pages with several AI agents in parallel, verifies each posting, and gives you a ranked Excel workbook of jobs to apply to.

**Can Claude find jobs for me?**
Yes. Install this skill in Claude Code or claude.ai, attach your CV and ask "find me jobs that fit my resume". Claude asks a few questions, then runs the search and sends the workbook as results come in.

**Does it apply to jobs automatically?**
No. It never applies, logs in, submits forms or messages recruiters. You review the workbook and apply yourself. (For help applying, see [job-apply-agent](https://github.com/dsumeet14/job-apply-agent), which asks for your yes before each submission.)

**Which job sites does it search?**
LinkedIn, Indeed, Wellfound, YC, Hacker News "Who is hiring", Naukri, remote boards such as Himalayas and We Work Remotely, and company ATS boards (Greenhouse, Lever, Ashby, Workday, SmartRecruiters and more). See [Sources covered](#sources-covered).

**Does it work with LinkedIn?**
Yes, read-only through your own signed-in Chrome with Claude in Chrome. Easy Apply jobs go on the Login Required tab.

**How do I find jobs with application deadlines, or jobs closing soon?**
Open the **Closing Soon** tab, or filter *Deadline Status* on any tab to `Due ≤7 days` or `Due ≤14 days`.

**Can I add application deadlines to Google Calendar?**
Yes: build with `--ics deadlines.ics` and import the file into Google Calendar, Outlook or Apple Calendar. Each deadline gets a reminder 3 days before.

**Will it tell me to add skills I don't have to my resume?**
No. Resume advice only rewords what your CV already shows. Anything a job wants that your CV doesn't show is listed as a question (`Gap: JD wants Kafka. Have you really used it?`), never as a line to paste in, and it never invents numbers, titles or employers.

**How do I spot stale or already-filled job postings?**
Filter *Freshness* to hide `Stale 30+ days (likely filled)` and `Reposted`.

**Is it free?**
The skill is free and open source (MIT). Running it uses your Claude plan (or other host's) usage like any other task.

**Does it work in Codex or other AI agents?**
Codex and other hosts that read `SKILL.md` can load it (`npx skills add dsumeet14/job-hunt-agent -a codex`). Parallel agents and browser reading depend on the host; without them the skill searches sources one at a time.

**Does it only work for jobs in India?**
No. The first real run was for a candidate in India, so examples use ₹ and Indian cities, but your answers set the regions, currencies and cities, and most sources are global.

**Is my CV private?**
Your CV and results stay in your Claude session and your own files. Nothing is published, and run outputs are git-ignored.

**How accurate are Fit % and Chances %?**
They are judgment-based estimates written by the agents from the job description and your CV, deliberately conservative for competitive remote roles. Use them to sort, not as guarantees.

## More career skills

A small family of career skills by the same author, sharing one deadline vocabulary and reading each other's files:

- [**job-apply-agent**](https://github.com/dsumeet14/job-apply-agent): turns this skill's `Job_Search.xlsx` into tailored applications, with nothing made up
- [**good-first-pr**](https://github.com/dsumeet14/good-first-pr): finds open-source issues you can realistically get merged, for your stack
- [**ms-abroad-agent**](https://github.com/dsumeet14/ms-abroad-agent): turns your CV, scores and budget into a ranked MS shortlist with deadlines and costs

## Contributing

Issues and pull requests are welcome, especially new sources, endpoint fixes in `sources.md`, and improvements to the workbook builder. Use the issue templates ("Job source broke", "Bug in the workbook builder", "Feature or new source"). Run `python -m unittest discover -s tests -v` before a PR. Please never commit real CVs or job-search outputs; examples use fictional people and companies only.

## License

[MIT](LICENSE) © 2026 Sumeet Dube
