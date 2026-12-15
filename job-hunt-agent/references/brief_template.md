# Job search brief — {{CANDIDATE_NAME}} ({{CITY, COUNTRY}})

<!-- Fill every {{...}} from the CV + the user's answers. Save as <jobs_dir>/BRIEF.md.
     Every search agent reads this first. Keep it under ~1 page. -->

## Candidate
- {{Current title / company / dates}}. ~{{N}} yrs full-time + {{internships}}.
- Highlights: {{3–5 concrete achievements with numbers, from the CV}}.
- Stack: {{languages, frameworks, cloud, tools}}.
- Education: {{degree, year, grade}}. {{papers/certs if any}}.
- Best-fit titles: {{ranked list of 6–10 titles}}.
- Current pay ≈ {{amount}} → only listings that clearly pay more (reject only if stated pay ≤ {{floor}}).
- Facts the user confirmed in chat that are not on the CV (treat as CV facts; nothing else is): {{list, or "none"}}.
- Preferences: {{remote / hybrid / onsite}}, {{international vs local}}, {{full-time vs contract}}, acceptable cities: {{list}}. Interview-style preferences: {{e.g. prefers fewer DSA-heavy processes — note, don't reject}}.

## Rules
- Must be QUALIFIED: reject if required experience is clearly > {{N+1.5}} yrs firm (Senior/Staff/Principal/Lead/Manager titles), or the core stack is one the candidate lacks ({{list}}).
- Reject if location-restricted to a region that excludes {{candidate country}} (US-only, EU-only, "must be in X timezone").
- Reject AI-data-training/annotation gigs (Mercor, Alignerr, Outlier, micro1 tasks, SME Careers, Rise Data Labs…) unless a real full-time engineering job.
- Recency priority: this hour > today > yesterday > this week > older. Older than ~30 days only if excellent fit and still open.
- VERIFY every accepted link: open the actual posting (company ATS/career page preferred over aggregator) and confirm it is live. Cleanest direct URL, no tracking query strings. If viewing/applying needs a login (LinkedIn Easy Apply, Wellfound, Naukri, YC, Himalayas-only) → status "login_required".
- Read pages with the browser (Claude in Chrome) and WebSearch only — do NOT use WebFetch (it triggers a permission prompt per site). Browser: call tabs_context, then CREATE YOUR OWN TAB (other agents share the browser) and close it when done. Never type passwords, never apply, never submit forms, never click Easy Apply. Read visible text and public APIs only — never extract cookies/tokens, and never try to evade a privacy/cookie output filter.
- Fill salary (stated, or a quick market estimate marked "(est.)") and role_summary for EVERY record, including rejections.
- DEADLINES: if the posting states a closing date (Workday "Posting End Date", "apply by", "applications close", government adverts, new-grad/intern windows), put it in `deadline` as YYYY-MM-DD and say where you saw it in `deadline_source`. No stated date → leave both empty. Never guess, and never use a job board's own listing-expiry field (e.g. Himalayas `expiryDate`). A stated date that has already passed → still record it (the builder moves the job to Rejected).
- RESUME ADVICE NEVER INVENTS: `resume_change_details` has one item per line, each either `Reword/emphasise: <item already on the CV> → <JD term>` or `Gap: <question>` (e.g. `Gap: JD wants Kafka. Have you really used it? Add it only if so.`). Never suggest a bullet, skill, number, metric, title, employer or certification that the Candidate section above doesn't show. `resume_changes`: As is (CV already fits) / Few changes (reword or reorder existing items) / Major changes (heavy rewording or several gaps).
- REPOSTS: set `reposted: true` if the board marks the job as reposted (LinkedIn "Reposted …") or you saw the same role under an older ID.

## Output
Write a JSON array to {{jobs_dir}}/agent_<your_name>.json — one object per job checked (accepted, login_required AND rejected):
```json
{
 "status": "accepted | login_required | rejected",
 "reject_reason": "",
 "title": "", "company": "",
 "company_about": "1–2 sentences: what they do, HQ, size/stage",
 "link": "direct verified posting URL",
 "source": "e.g. Greenhouse career page, LinkedIn, Himalayas",
 "work_mode": "Remote | Hybrid | Onsite",
 "location": "e.g. Remote – India, Mumbai (Hybrid)",
 "international": true,
 "employment_type": "Full-time | Contract",
 "posted": "2026-12-09 (today)", "posted_date": "YYYY-MM-DD",
 "deadline": "YYYY-MM-DD or empty (only when the posting states a closing date)",
 "deadline_source": "where the date was stated, e.g. Workday 'Posting End Date'",
 "reposted": false,
 "salary": "stated or '₹X–Y LPA (est.)'",
 "experience_required": "",
 "role_summary": "2–4 sentences",
 "key_requirements": "",
 "fit_pct": 0, "chances_pct": 0,
 "resume_changes": "As is | Few changes | Major changes",
 "resume_change_details": "one per line: 'Reword/emphasise: <CV item> → <JD term>' or 'Gap: <question>'; never invented content",
 "verified": "how/when verified"
}
```
No cap on accepted count, but don't pad with weak fits. Write the file incrementally. Return a short summary (counts + top 5) when done.

## Already covered (do not duplicate unless it is your assigned source)
{{running list — update as agents report}}
