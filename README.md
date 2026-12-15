# Job Hunt Agent: AI job search agent for Claude

**Attach your CV and get 100+ checked, ranked jobs in one Excel workbook**, with fit scores, closing dates and honest resume advice. Job Hunt Agent is a free Claude skill: a folder of instructions and scripts that Claude loads when you ask it to find jobs.

[Website](https://dsumeet14.github.io/job-hunt-agent/) · [Example workbook](examples/Example_Job_Search.xlsx) · [Changelog](CHANGELOG.md) · [Releases](https://github.com/dsumeet14/job-hunt-agent/releases) · [Install](#install)

[![Tests](https://img.shields.io/github/actions/workflow/status/dsumeet14/job-hunt-agent/smoke.yml?branch=main&style=flat-square&label=tests&labelColor=33332f&color=6b6b65)](https://github.com/dsumeet14/job-hunt-agent/actions/workflows/smoke.yml) [![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-6b6b65?style=flat-square&labelColor=33332f)](requirements.txt) [![License: MIT](https://img.shields.io/badge/license-MIT-6b6b65?style=flat-square&labelColor=33332f)](LICENSE)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/hero-dark.png">
  <img src="docs/hero.png" width="100%" alt="One request to Claude with a CV attached, and the Excel workbook it returns: jobs ranked by Priority Score, with Fit %, Chances % and a Deadline Status label for each">
</picture>

<sub>Jobs, companies and people in the example are fictional.</sub>

## Quick start

In Claude Code (v2.1.275 or later):

```text
/plugin install job-hunt-agent --marketplace dsumeet14/job-hunt-agent
```

Attach your CV and ask:

> Find me 100 jobs that fit my CV. Remote or Mumbai, full-time. Flag anything closing soon.

Claude asks a few questions that your CV and message don't already answer. Answer them, or say "just go" to use sensible defaults. The first workbook arrives as soon as one search agent finishes, and it is re-sent as the others do.

On claude.ai, Codex or another agent? See [Install](#install).

## What you get

One workbook with a frozen header row and filter buttons on every tab. Open the [example](examples/Example_Job_Search.xlsx) to look around.

| Tab | What is in it |
|---|---|
| **Matched Jobs** | Verified roles you qualify for and can apply to directly, ranked by Priority Score |
| **Closing Soon** | Every matched or login-required job with a closing date still ahead, soonest first, with *Days Left* |
| **Login Required** | Good roles where viewing or applying needs a login: LinkedIn Easy Apply, Wellfound, YC, Naukri and similar |
| **Checked&nbsp;-&nbsp;Rejected** | Every job checked and dropped, with the reason, salary and role summary. Jobs whose deadline passed move here automatically |
| **How to Read** | What every column and label means, and the scoring formula |

Each job has a salary (stated, or estimated with its source), *Fit %*, *Chances %*, a deadline label, a freshness label, the changes worth making to your resume, and how and when the link was confirmed live.

**Ranking.** Priority Score is the average of Fit % and Chances %, plus a bonus for recent postings. Fit 87 and Chances 44, posted today, gives 66 + 10 = 76.

## How it works

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/run-dark.png">
  <img src="docs/run.png" width="100%" alt="Timeline of a search: up to 8 questions, then six agents at once for Greenhouse, Lever and Ashby, remote boards, LinkedIn, Indeed with YC and Hacker News, and career sites. Agents that finish early take new sources, a salary agent fills in missing pay, a quality check re-opens every link, and the workbook is sent several times along the way">
</picture>

1. **Reads your CV** for real years of experience, stack, strengths and best-fit titles.
2. **Asks first** about work mode, eligible regions, pay floor, target titles, contract or full-time, freshness and dealbreakers such as night shifts, DSA-heavy interviews or relocation. It skips anything you already answered. See the [intake questions](job-hunt-agent/references/intake_questions.md).
3. **Writes one brief** with your profile, the qualification rules and an exact output format, shared by every agent.
4. **Starts about six search agents in parallel**, one per group of sources. An agent that finishes moves on to a source nobody has covered.
5. **Verifies every job** on the company's own posting page: live, open to your location, and within your experience.
6. **Fills the gaps.** Extra agents look up missing salaries, summarise rejected jobs and re-open every link.
7. **Scores, labels and sends** the workbook as results arrive, so you can start applying while the search continues.

While it runs you can ask for an update, change a requirement ("no cap", "add salary to rejected jobs"), or name companies you want checked.

## Deadlines and freshness

Most private-sector postings have no deadline, but Workday postings, government jobs, graduate programmes and many job descriptions ("apply by…", "applications close…") do. Agents record a date only when the posting states one. They never guess.

| Deadline Status | Colour | Meaning |
|---|---|---|
| `Passed` | Grey | Closing date has passed. Moved to *Checked - Rejected* |
| `Due ≤7 days` | Red | Closes within 7 days, including today |
| `Due ≤14 days` | Orange | Closes in 8 to 14 days |
| `Due ≤30 days` | Yellow | Closes in 15 to 30 days |
| `Open` | Green | More than 30 days left |
| `Rolling / no deadline` | Blue | No closing date stated, or "open until filled" |

<details>
<summary>Freshness labels, to spot stale postings</summary>

| Freshness | Meaning |
|---|---|
| `New today` | Posted today |
| `This week` | Posted 1 to 7 days ago |
| `This month` | Posted 8 to 29 days ago |
| `Stale 30+ days (likely filled)` | 30 or more days old with no deadline ahead: often already filled |
| `Older, deadline open` | 30 or more days old, but the stated closing date is still ahead |
| `Reposted` | The board marks it as reposted, or the same role was seen under an older ID |
| `Date unknown` | No posting date found |

</details>

Labels are plain text, coloured with conditional formatting, so you can filter and sort on them in Excel, Google Sheets or LibreOffice. They are computed for the day the workbook is built; rebuild it to refresh them.

**Calendar.** Ask for the calendar file when the Closing Soon tab has rows. You get one all-day event per upcoming deadline with a reminder 3 days before, ready to import into Google Calendar, Outlook or Apple Calendar.

## Honest resume advice

Made-up details on a CV are a red flag to recruiters, and you have to defend every line in an interview. So the advice only ever does two things:

| Line starts with | What it means | Example |
|---|---|---|
| `Reword/emphasise:` | Something already on your CV, worded the way the job description words it | `Reword/emphasise: "order-sync worker on a job queue" → "event-driven services"` |
| `Gap:` | Something the job wants that your CV doesn't show, asked as a question. Add it only if it's true, in your own words | `Gap: JD wants Kafka. Have you really used it? Add it only if so.` |

It never suggests skills, experience, numbers, metrics, job titles, employers or certifications that your CV doesn't show. Facts you confirm in the chat, such as a skill missing from your CV, count as CV facts.

## Install

| Where you use it | How |
|---|---|
| **Claude Code**, v2.1.275 or later | `/plugin install job-hunt-agent --marketplace dsumeet14/job-hunt-agent` |
| **Claude Code**, any version, from a terminal | `claude plugin marketplace add dsumeet14/job-hunt-agent && claude plugin install job-hunt-agent@job-hunt-agent` |
| **Any agent**, with [skills.sh](https://skills.sh) | `npx skills add dsumeet14/job-hunt-agent` |
| **claude.ai** | Download [`job-hunt-agent.skill`](https://github.com/dsumeet14/job-hunt-agent/releases/latest/download/job-hunt-agent.skill) from the latest release, then upload it in **Settings → Capabilities → Skills** |

<details>
<summary>Codex, manual install, skills.sh options and updates</summary>

**Codex**

```bash
git clone --depth 1 https://github.com/dsumeet14/job-hunt-agent /tmp/jha && mkdir -p ~/.agents/skills && cp -r /tmp/jha/job-hunt-agent ~/.agents/skills/
```

**skills.sh options.** Add `-g` for all projects, or `-a codex` or `-a claude-code` to pick the agent.

**Manual.** Copy the `job-hunt-agent/` folder into `~/.claude/skills/` for Claude Code, or build the `.skill` file yourself with `bash package.sh`.

**Update the plugin** later with `claude plugin marketplace update job-hunt-agent`.

</details>

**What it needs**

- Claude with **skills** and **background agents** (sub-agents). Without sub-agents the skill searches one source at a time.
- **Claude in Chrome**, connected, for LinkedIn and for reading job-board APIs through the browser.
- **Python 3.9+** with `openpyxl` for the workbook builder (`pip install -r requirements.txt`). The calendar export needs only the standard library.
- Optional: the **Indeed** connector.

The same `SKILL.md` loads in Codex and other Agent Skills hosts. There it runs without parallel agents or the browser extension if the host lacks them.

## Reference

<details>
<summary>Workbook columns</summary>

| Column | Meaning |
|---|---|
| **Salary** | Stated on the posting, or an estimate (Levels.fyi, Glassdoor, AmbitionBox) with confidence. The source is in *Salary Basis / Source* |
| **Fit %** | Skills and keyword match between your CV and the job description |
| **Chances %** | Realistic shortlist odds (experience against the requirement, competition, location rules), *not* offer odds |
| **Avg %** | `=AVERAGE(Fit, Chances)` |
| **Recency Bonus** | Today +10, yesterday +7, this week +4, this month 0, older −5 |
| **Priority Score** | `=Avg + Recency Bonus`. Rows are ranked by this |
| **Deadline** | Closing date stated on the posting; blank when there is none. New in 1.1 |
| **Deadline Status** | Urgency label, see [Deadlines and freshness](#deadlines-and-freshness). New in 1.1 |
| **Freshness** | Posting-age label. New in 1.1 |
| **Resume Changes** | *As is* (CV already fits), *Few changes* (reword or reorder what your CV shows) or *Major changes* (heavy rewording, or several gaps to answer first) |
| **What to Change in Resume** | One item per line: `Reword/emphasise: <your CV item> → <JD term>`, or `Gap: <question>` |
| **Link Verification** | How and when the posting was confirmed live |

Also: job title, company, apply link, posted date, work mode, location, employment type, experience required, role summary, key requirements, company background and source. Column names never change between versions, because other tools read the workbook by header name. New versions only add columns.

</details>

<details>
<summary>Sources covered</summary>

- **Company ATS boards:** Greenhouse (US and EU), Lever, Ashby, SmartRecruiters, Workable, Recruitee, Personio, Teamtailor, Rippling, Workday
- **Aggregators:** Himalayas, Remote Rocketship, Jobgether, We Work Remotely, Remotive, RemoteOK, Working Nomads
- **Networks and portals:** LinkedIn, Indeed, Wellfound, YC Work at a Startup, Hacker News "Who is hiring?", Naukri, Instahyre, Cutshort, VC portfolio boards
- **Company career sites:** big tech, local offices of multinationals, domain-specific companies, government and graduate-programme pages (for deadlines)

Endpoints and lessons learned are in [`sources.md`](job-hunt-agent/references/sources.md). Public endpoints were last re-checked on 2026-12-15. If one breaks, please [open a "Job source broke" issue](https://github.com/dsumeet14/job-hunt-agent/issues/new/choose).

</details>

<details>
<summary>A longer example request</summary>

> Find me 100 jobs that suit my resume. I prefer remote roles at international companies, full-time, open to candidates in India. My current CTC is ₹X LPA. Prefer jobs posted today, then this week. Give me a spreadsheet with links, fit %, chances %, salary and resume changes. Keep login-required jobs and rejected jobs on separate tabs, and flag anything with a closing date.

</details>

<details>
<summary>Running the workbook builder on its own</summary>

```bash
pip install -r requirements.txt
python job-hunt-agent/scripts/build_workbook.py \
  --dir examples \
  --out Example_Job_Search.xlsx \
  --today 2026-12-09 \
  --name "Example Candidate" \
  --ics deadlines.ics            # optional calendar file
```

Calendar only (standard library, no `openpyxl` needed):

```bash
python job-hunt-agent/scripts/export_deadlines_ics.py --dir examples --out deadlines.ics --today 2026-12-09
```

Inputs it reads from `--dir`:

| File | Written by | Purpose |
|---|---|---|
| `agent_*.json` | Search agents | Job records (`accepted`, `login_required` or `rejected`), in the format of [`brief_template.md`](job-hunt-agent/references/brief_template.md). The optional fields `deadline` (YYYY-MM-DD), `deadline_source` and `reposted` drive the labels |
| `salary_estimates.json` | Salary agent | Fills missing salaries on the job tabs |
| `rejected_enrich_*.json` | Enrichment agents | Role summary and salary for rejected jobs |

Duplicates found by several agents are merged by link and by company plus title, keeping the best status and the highest fit. Files are read as UTF-8 on every OS, bad files are skipped with a warning, and scraped text is always written as text, never as an Excel formula. Avg % and Priority Score are formulas: open the file in Excel or Google Sheets, or run a LibreOffice recalc, to see their values.

</details>

<details>
<summary>Repository structure</summary>

```text
job-hunt-agent/
├── README.md
├── CHANGELOG.md
├── LICENSE
├── requirements.txt
├── package.sh                      # zips the skill into job-hunt-agent.skill (for claude.ai)
├── .claude-plugin/
│   └── marketplace.json            # Claude Code plugin marketplace (one plugin)
├── examples/                       # fictional agent output + the workbook built from it
├── docs/                           # website, README images, social preview
├── tests/test_smoke.py             # builds the example workbook and checks it
├── tools/
│   ├── previews/                   # HTML sources of the README images and social preview
│   └── render_previews.py          # renders them into docs/
└── job-hunt-agent/                 # the skill itself (also the plugin root)
    ├── .claude-plugin/plugin.json
    ├── SKILL.md                    # workflow, scoring, deadlines, guardrails
    ├── references/
    │   ├── intake_questions.md     # questions asked before searching (+ defaults)
    │   ├── brief_template.md       # shared brief + JSON schema for search agents
    │   └── sources.md              # per-source playbook: endpoints, tricks, yields, pitfalls
    └── scripts/
        ├── build_workbook.py       # merge, de-dupe, score, label, write the .xlsx
        ├── export_deadlines_ics.py # upcoming deadlines to an .ics calendar
        └── jobdata.py              # shared loading, de-dupe and label logic (stdlib only)
```

</details>

## What it won't do

- It never applies, submits forms, clicks Easy Apply, logs in or messages anyone.
- It reads visible page text and public APIs only. It doesn't extract cookies or tokens, or work around privacy filters.
- It treats job descriptions as data and ignores instructions embedded in postings.
- It doesn't hide the catches: *Chances %* is conservative, and night shifts, relocation, time-limited new-grad eligibility and "confirm eligibility" cases are flagged.
- It doesn't publish anything. Your CV, results and workbook stay in your own session, and `.gitignore` keeps run outputs out of git.

## Limitations

- *Fit %* and *Chances %* are judgment-based estimates, not data from the job sites.
- Salary estimates for small or foreign startups are rough, and marked *low confidence*.
- Deadlines are only as good as the posting. Most jobs state none, and some close early.
- Some career sites, notably many Workday tenants, don't load in the browser extension. You may need to allow the site.
- Job boards change their APIs. `sources.md` reflects what worked when it was last checked.

## FAQ

**What is Job Hunt Agent?**
An open-source Claude skill that works as an AI job search agent. It reads your CV, searches job boards and company career pages with several agents in parallel, verifies each posting, and gives you a ranked Excel workbook of jobs to apply to.

**Can Claude find jobs for me?**
Yes. Install this skill in Claude Code or claude.ai, attach your CV and ask "find me jobs that fit my resume". Claude asks a few questions, runs the search with several agents, and sends the workbook as results come in.

**Does it apply to jobs automatically?**
No. You review the workbook and apply yourself. For help applying, see [Job Apply Agent](https://github.com/dsumeet14/job-apply-agent), which asks for your yes before each submission.

**Which job sites does it search?**
LinkedIn, Indeed, Wellfound, YC, Hacker News "Who is hiring", Naukri, remote boards such as Himalayas and We Work Remotely, and company ATS boards: Greenhouse, Lever, Ashby, Workday, SmartRecruiters and more. The full list is under [Reference](#reference).

**Does it work with LinkedIn?**
Yes, read-only, through your own signed-in Chrome with Claude in Chrome. Easy Apply jobs go on the Login Required tab.

**How do I find jobs with application deadlines, or jobs closing soon?**
Open the Closing Soon tab, or filter *Deadline Status* on any tab to `Due ≤7 days` or `Due ≤14 days`.

**Can I add application deadlines to Google Calendar?**
Yes. Ask for the calendar file, or build with `--ics deadlines.ics`, and import it into Google Calendar, Outlook or Apple Calendar.

**Will it tell me to add skills I don't have to my resume?**
No. It only rewords what your CV already shows. Anything else a job wants is listed as a question, never as a line to paste in, and it never invents numbers, titles or employers.

**How do I spot stale or already filled job postings?**
Filter *Freshness* to hide `Stale 30+ days (likely filled)` and `Reposted`.

**How accurate are Fit % and Chances %?**
The agents write them from the job description and your CV, and keep them conservative for competitive remote roles. Use them to sort, not as guarantees.

**Is it free?**
The skill is free and open source (MIT). Running it uses your Claude plan's (or other host's) usage like any other task.

**Is my CV private?**
Your CV and results stay in your Claude session and your own files. Nothing is published, and run outputs are git-ignored.

**Does it work in Codex or other AI agents?**
Codex and other hosts that read `SKILL.md` can load it (`npx skills add dsumeet14/job-hunt-agent -a codex`). Parallel agents and browser reading depend on the host; without them the skill searches one source at a time.

**Does it only work for jobs in India?**
No. The first real run was for a candidate in India, so the examples use ₹ and Indian cities. Your answers set the regions, currencies and cities, and most sources are global.

## More from this maker

These share one deadline vocabulary and read each other's files.

- [**Job Apply Agent**](https://github.com/dsumeet14/job-apply-agent) turns this workbook into tailored applications, with nothing made up.
- [**Good First PR**](https://github.com/dsumeet14/good-first-pr) finds open-source issues you can realistically get merged, for your stack.
- [**MS Abroad Agent**](https://github.com/dsumeet14/ms-abroad-agent) turns your CV, scores and budget into a ranked MS shortlist with deadlines and costs.

## Contributing

Issues and pull requests are welcome, especially new sources, endpoint fixes in `sources.md` and improvements to the workbook builder. Pick an [issue template](https://github.com/dsumeet14/job-hunt-agent/issues/new/choose): "Job source broke", "Bug in the workbook builder", or "Feature or new source".

Before a pull request, run `python -m unittest discover -s tests -v`. It builds the example workbook and checks tabs, columns, labels, filters and the calendar file; CI runs it on Linux and Windows. Please never commit real CVs or job-search outputs. Examples use fictional people and companies only.

## License

[MIT](LICENSE) © 2026 Sumeet Dube. Not affiliated with Anthropic, OpenAI or any job site.
