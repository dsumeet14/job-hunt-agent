# Source playbook

What worked, what didn't, and how to read each source. Yields are from a real run (remote, early-career full-stack candidate in India) — adjust for other profiles.

## General technique (browser)
- The shell usually has no internet. Use the browser (Claude in Chrome) for everything — APIs and plain pages — plus WebSearch for discovery. Avoid WebFetch: each new domain raises a permission prompt, which floods the user when many agents visit hundreds of career sites (it also sometimes returns stale cached pages).
- Pattern for bulk JSON: navigate to the API's own origin (same-origin fetch, no CORS issues), run one `javascript_tool` call that fetches many companies with `Promise.all`, filters in JS, then **writes a condensed TSV into `document.body` as `<pre>`** and read it with `get_page_text`. `javascript_tool` return values are truncated at ~1–2 KB, so never return big data directly.
- If an output is blocked by a cookie/query-string privacy filter: return only the fields you need (ids, titles) and build clean URLs yourself. Do **not** try to strip or encode data to slip past the filter — that gets the action denied.
- Every agent must open its own tab and close it at the end; several agents share one browser.

## Company ATS boards (individual career pages) — highest quality
| ATS | Endpoint (fetch from that origin) | Notes |
|---|---|---|
| Greenhouse (US) | `boards-api.greenhouse.io/v1/boards/<slug>/jobs` ; detail `/jobs/<id>` (field `content`) | ~170 of ~600 guessed slugs live. Good: GitLab, Twilio, Canonical, Coinbase, dscout, Newsweek, Stripe (new-grad). |
| Greenhouse (EU) | open `job-boards.eu.greenhouse.io/<slug>`, then fetch `/<slug>?_data=routes%2F%24url_token&page=N` | Few boards; US API can't read EU boards. |
| Lever | `api.lever.co/v0/postings/<co>?mode=json` | ~25 live of ~420. HighLevel (remote India) was the standout. |
| Ashby | `api.ashbyhq.com/posting-api/job-board/<co>?includeCompensation=true` | ~120 live of ~450; compensation field often hidden on the page but present in API. Many US AI startups are US/EU-only. |
| SmartRecruiters | `api.smartrecruiters.com/v1/companies/<co>/postings?country=in` | |
| Workable | API rate-limits (429) quickly → browse `apply.workable.com/<co>/` pages slowly, or jobs.workable.com search | |
| Recruitee / Personio / Teamtailor | `<co>.recruitee.com/api/offers/`, `<co>.jobs.personio.de/xml`, Teamtailor RSS | Readable cross-origin from a CSP-free page (e.g. example.com). Low yield for India. |
| Rippling ATS | `ats.rippling.com/api/v2/board/<slug>/jobs` | |
| Workday | POST `https://<tenant>.wd<N>.myworkdayjobs.com/wday/cxs/<tenant>/<site>/jobs` `{"appliedFacets":{},"limit":20,"offset":0,"searchText":"..."}` | Many tenants never load / freeze in the extension — user may need to allow the site. WebFetch returns stale cached pages; only trust live browser loads. |
| Kula / Keka / Darwinbox / Trakstar | browse careers page text | Common for Indian SaaS. |

Slugs are guesses (company name lowercased, no spaces); a 404 just means "not on this ATS".

## Aggregators (discovery → then verify on company page)
- **Himalayas API** (best aggregator): `himalayas.app/jobs/api/search?q=<q>&country=IN&sort=recent&page=N` (20/page). Fields: title, companyName, guid, applicationLink, pubDate (unix), seniority, locationRestrictions, employmentType, min/maxSalary. Jobs with no company page → login_required (Himalayas apply needs sign-up).
- **Remote Rocketship**: very productive with India-Remote + junior/mid filters.
- **Jobgether**, **We Work Remotely** ("Anywhere" is mostly US-only in practice), **Remotive / RemoteOK / Working Nomads**: low yield for India.
- **Indeed connector** (`mcp__Indeed__search_jobs`): mostly small local firms and stale posts; still worth one pass.
- **Wellfound** ("Remote only • Everywhere/India" filter): good startup yield; login_required.
- **YC Work at a Startup / ycombinator.com/jobs**: login_required; the "US citizen/visa" field often contradicts the location — flag "confirm India eligibility".
- **Hacker News "Ask HN: Who is hiring? (<Month Year>)"**: a few gems that accept email applications.
- **VC portfolio boards** (Getro/Consider: Accel, Lightspeed, a16z, Sequoia, Peak XV…): patchy; many Indian VCs have no public board.
- **Naukri**: the remote filter is mostly small local firms; the **"Foreign MNC" company-type filter** (`qbusinessSize=213` in the URL) surfaces international companies' local roles. Job pages open at `naukri.com/job-listings-x-<jobId>`; find the company's own posting for the link. **Instahyre / Foundit / Hirist / Cutshort**: thin, often login-gated, Cutshort mixes in very old posts.

## LinkedIn (user's signed-in browser)
- `/jobs/search/` redirects to a new `/jobs/search-results/` UI that may drop filters and add a saved salary filter (`f_SAL`); fix via the filter chips after a screenshot.
- Cards don't expose job links; clicking a card sets `currentJobId=<id>` in the tab URL → build `https://www.linkedin.com/jobs/view/<id>/`.
- The guest jobs API is off-limits (scraping it from JS was denied) — use the normal UI.
- Remote-India past-week pool is small (~60 distinct) and full of reposts/staffing; widen to 2–4 weeks if needed. Easy Apply → login_required; external Apply → find the company ATS link.

## Big-company career sites
Google, Microsoft, Amazon, Salesforce, Atlassian, PayPal: plenty of roles but mostly onsite/hybrid in big tech hubs and LeetCode-heavy; "remote" roles skew senior. Salesforce AMTS / Stripe new-grad have hard caps on graduation year or months of experience — flag these as time-sensitive.

## Recurring rejection reasons (pre-filter these)
Senior/4–5+ yrs hard requirement · region-locked remote (US/EU/LATAM/UK-only) · wrong core stack (Java/Spring, .NET, PHP, Ruby, Go, Rust, native iOS) · AI-training gigs · night-shift US hours (note, don't always reject) · staffing reposts · closed postings still on aggregators.
