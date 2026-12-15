# Intake questions — ask these BEFORE any searching

The search is only as good as the brief. **Never ask anything the CV already answers** (experience, stack, education, current role, location, achievements) — read it from the CV. Ask only the most relevant things a resume can't tell you: preferences, constraints and dealbreakers. Before launching a single agent:

1. **Read the CV first** and pre-fill everything it already answers (years of experience, stack, education, current title, location). Also use anything the user already said in the conversation or memory.
2. **Ask only what is still unknown**, in short rounds. Use the multiple-choice question tool when available (max ~4 questions per round, most important first, offer sensible options + "Other"). Otherwise ask in plain text as a compact numbered list.
3. **Confirm the pre-filled facts in one line** (e.g. "I read you as ~2 yrs full-time, Node/TS/React, based in Pune — correct?") so a CV misread doesn't poison every agent.
4. If the user says "just go" or doesn't answer, use the defaults below, state them at the top of the first update, and proceed.

**Don't overload.** Hard limit: **2 rounds, ≤ 8 questions total.** Round 1 is always asked (minus anything already answered). From Rounds 2–3 pick only the questions whose answer would actually change the search for *this* candidate (e.g. ask about night shifts only if remote-abroad is in scope; ask about visas only if onsite-abroad is in scope). Everything else uses its default — list the defaults you assumed in one line so the user can correct them. Round 4 is confirm-only: state the defaults, don't ask.

---

## Round 1 — must-haves (always ask if not known)

| # | Question | Why it matters | Default if unanswered |
|---|---|---|---|
| 1 | **Where can you work?** Remote / Hybrid / Onsite — and which cities are acceptable for hybrid/onsite? | Filters most postings | Remote first; hybrid only in the home city |
| 2 | **Which companies?** International (HQ abroad) / Indian-HQ / any — remote roles must be open to candidates in your country | The biggest source of rejections is region-locked "remote" | International preferred, any accepted |
| 3 | **Current pay (CTC) and minimum acceptable pay** (and currency) | Salary floor; flags under-paid listings | Must clearly exceed current pay |
| 4 | **Target roles** — confirm or edit the titles derived from your CV | Drives search keywords | Top 6–10 titles from the CV |

## Round 2 — fit and preferences (pick the relevant ones)

| # | Question | Why it matters | Default |
|---|---|---|---|
| 5 | **Employment type:** Full-time only, or contract/freelance OK? | Many remote "jobs" are contracts or AI-training gigs | Full-time; contract only if excellent fit, marked |
| 6 | **Freshness:** how recent? (this hour > today > yesterday > this week > older) | Ranking + cut-off | Prefer newest; older than ~30 days only if excellent fit |
| 7 | **How many jobs?** Any cap, or include every qualified match? | Scope | No cap; quality over quantity |
| 8 | **Experience stretch:** apply to roles asking for more years than you have? (e.g. up to +1.5 yrs) | Qualification rule | Up to ~+1.5 yrs if "soft" requirement |

## Round 3 — dealbreakers and edges (ask only the ones relevant to this candidate)

| # | Question | Why it matters | Default |
|---|---|---|---|
| 9 | **Working hours:** OK with US/EU-overlap or night shifts? | Many remote-from-India roles are US hours | Note it, don't reject |
| 10 | **Interview style to avoid?** (e.g. heavy DSA/LeetCode rounds, take-home tests) | Flag in notes / chances | Note it, don't reject |
| 11 | **Relocation:** willing to move? Where? | Bangalore/Hyderabad-only roles | No; relocation roles low priority |
| 12 | **Companies to exclude / include** (current employer, clients, dream companies to check by name) | Avoid awkward applications; target picks | Exclude current employer |
| 13 | **Industries or domains** to prefer or avoid (e.g. crypto, gambling, defence; or a domain where you have an edge) | Domain edge raises chances | No restriction; highlight domain matches |
| 14 | **Company size/stage** preference (early startup / growth / big tech) | Chances and culture | Any |
| 15 | **Work authorisation / visa** (for onsite abroad) and **notice period / earliest start** | Eligibility; "join in 15 days" roles | Home country only; standard notice |
| 16 | **Anything in your CV you'd rather not lead with, or skills you have that aren't on it?** | Better Fit % and honest resume-change advice | Use the CV as written |

## Round 4 — output (confirm-only: state these defaults, don't ask)

| # | Question | Default |
|---|---|---|
| 17 | Output format: Excel workbook vs Google Sheet vs other | Excel workbook (.xlsx) |
| 18 | Tabs: Matched / Login Required / Rejected (with reasons) | All three + How to Read |
| 19 | Columns wanted beyond the standard set (salary, role summary, resume changes are standard) | Standard set |
| 20 | May agents use your signed-in browser (LinkedIn, job sites)? They never apply, log in or submit anything. | Yes, read-only |
| 21 | Run sources in parallel with multiple agents? | Yes |
| 22 | Calendar file (.ics) of application deadlines? | Offered when the Closing Soon tab has rows |

---

## Standard requirements to apply even if the user doesn't mention them
These came up as explicit asks in real runs — build them in by default:
- Every job is **qualified** for the candidate (experience + core stack), with **verified, clean links** (company career page preferred).
- Search **LinkedIn, Indeed and similar boards _and_ individual company career pages** (ATS boards, big-tech sites).
- For each job: company name + short company background, remote/hybrid, location, role and JD summary, salary (stated or estimated, with source), Fit %, Chances %, and **how much the resume needs to change** (As is / Few / Major): rewording of what the CV already shows, with gaps asked as questions. Never suggest skills, numbers, titles or employers the CV doesn't show ("no details made up: that's a red flag").
- Separate tab for **login-required** jobs, and a tab of **checked-but-rejected** jobs with the reason, salary and role summary.
- Prefer the freshest postings, but only when they're also a good fit with good chances.
- **Flag application deadlines**: record closing dates the postings state, so urgent jobs show on the Closing Soon tab, and label stale or reposted postings.
- Send the workbook **incrementally** so the user can start applying early.
