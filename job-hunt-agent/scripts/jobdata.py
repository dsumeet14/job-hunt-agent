"""Shared helpers for the job-hunt-agent scripts (Python standard library only).

Loads the agents' agent_*.json files, de-duplicates them, fills salaries from
estimates and works out the deadline and freshness labels. build_workbook.py
(Excel) and export_deadlines_ics.py (calendar) both use it, so the workbook and
the calendar always agree.
"""
import datetime as dt
import glob
import json
import os
import re

# ---------------------------------------------------------------------------
# Label vocabulary. These strings are shared with the other career skills
# (job-apply-agent reads them), so keep them stable: add new ones, never rename.
# ---------------------------------------------------------------------------
PASSED = "Passed"
DUE_7 = "Due ≤7 days"
DUE_14 = "Due ≤14 days"
DUE_30 = "Due ≤30 days"
OPEN = "Open"
ROLLING = "Rolling / no deadline"
DEADLINE_LABELS = (PASSED, DUE_7, DUE_14, DUE_30, OPEN, ROLLING)
UPCOMING = (DUE_7, DUE_14, DUE_30, OPEN)

NEW_TODAY = "New today"
THIS_WEEK = "This week"
THIS_MONTH = "This month"
STALE = "Stale 30+ days (likely filled)"
OLDER_OPEN = "Older, deadline open"
REPOSTED = "Reposted"
DATE_UNKNOWN = "Date unknown"
FRESHNESS_LABELS = (NEW_TODAY, THIS_WEEK, THIS_MONTH, STALE, OLDER_OPEN, REPOSTED, DATE_UNKNOWN)

STATUS_RANK = {"accepted": 0, "login_required": 1, "rejected": 2}
TAB_FOR_STATUS = {"accepted": "Matched Jobs", "login_required": "Login Required", "rejected": "Checked - Rejected"}

_ROLLING_WORDS = re.compile(r"rolling|until filled|no (closing )?(date|deadline)|ongoing|open until", re.I)
_DATE_FORMATS = ("%d %b %Y", "%d %B %Y", "%b %d %Y", "%B %d %Y")


def text(value):
    """Any JSON value -> stripped string ('' for None)."""
    if value is None:
        return ""
    return str(value).strip()


_WEB_URL = re.compile(r"https?://[^\s\x00-\x1f\x7f]+", re.I)


def web_url(value):
    """The value if it is a single http(s) URL with no whitespace or control characters, else ''.

    Links come from scraped pages, so anything that could break out of a hyperlink or
    an .ics content line (CR/LF, spaces, javascript:, file:) is refused.
    """
    s = text(value)
    return s if _WEB_URL.fullmatch(s) else ""


def truthy(value):
    return value is True or text(value).lower() in ("true", "yes", "y", "1")


def norm(value):
    return re.sub(r"[^a-z0-9]", "", text(value).lower())


def key(record):
    """company|title key used to match estimates and enrichments to jobs."""
    return norm(record.get("company")) + "|" + norm(record.get("title"))


def num(value):
    try:
        return int(round(float(text(value).strip("% "))))
    except (TypeError, ValueError):
        return None


def parse_date(value):
    """ISO dates (2026-12-31, 2026-12-31T17:00Z) and '31 Dec 2026' / 'Dec 31, 2026'."""
    s = text(value)
    if not s:
        return None
    try:
        return dt.date.fromisoformat(s[:10])
    except ValueError:
        pass
    s2 = " ".join(re.sub(r"(\d)(st|nd|rd|th)\b", r"\1", s).replace(",", " ").split())
    for fmt in _DATE_FORMATS:
        try:
            return dt.datetime.strptime(s2, fmt).date()
        except ValueError:
            pass
    return None


def posted_date(record):
    s = text(record.get("posted_date"))
    try:
        return dt.date.fromisoformat(s[:10])
    except ValueError:
        return None


def recency(d, today):
    """(Recency label, Recency Bonus) - unchanged from v1.0."""
    if not d:
        return ("Unknown", 0)
    n = (today - d).days
    if n <= 0:
        return ("Today", 10)
    if n == 1:
        return ("Yesterday", 7)
    if n <= 7:
        return ("This week", 4)
    if n <= 30:
        return ("This month", 0)
    return ("Older", -5)


def deadline_status(record, today):
    """-> (deadline date or None, raw text, label, days left or None).

    label is one of DEADLINE_LABELS, or '' when a deadline was given but could
    not be read (the raw text is kept so a human can check it).
    """
    raw = text(record.get("deadline"))
    d = parse_date(raw)
    if d is None:
        label = ROLLING if (not raw or _ROLLING_WORDS.search(raw)) else ""
        return None, raw, label, None
    n = (d - today).days
    if n < 0:
        label = PASSED
    elif n <= 7:
        label = DUE_7
    elif n <= 14:
        label = DUE_14
    elif n <= 30:
        label = DUE_30
    else:
        label = OPEN
    return d, raw, label, n


def freshness(record, today, deadline_label=ROLLING):
    """How old the posting is, as a filterable label."""
    if truthy(record.get("reposted")):
        return REPOSTED
    d = posted_date(record)
    if d is None:
        return DATE_UNKNOWN
    n = (today - d).days
    if n <= 0:
        return NEW_TODAY
    if n <= 7:
        return THIS_WEEK
    if n < 30:
        return THIS_MONTH
    # An old posting with a closing date still ahead is not "likely filled".
    return OLDER_OPEN if deadline_label in UPCOMING else STALE


def priority(record, today):
    f, c = num(record.get("fit_pct")) or 0, num(record.get("chances_pct")) or 0
    return (f + c) / 2 + recency(posted_date(record), today)[1]


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------
def read_json(path):
    # utf-8-sig: agents on Windows sometimes write a BOM; the system code page
    # (cp1252) would otherwise turn "₹18–28 LPA" into mojibake.
    with open(path, encoding="utf-8-sig") as fh:
        return json.load(fh)


def as_records(data):
    """Accept a list of jobs, {"jobs": [...]}, or a single job object."""
    if isinstance(data, dict):
        for k in ("jobs", "records", "results", "items"):
            if isinstance(data.get(k), list):
                data = data[k]
                break
        else:
            data = [data]
    if not isinstance(data, list):
        return []
    return [r for r in data if isinstance(r, dict)]


def _load_lookup(paths, warnings):
    out = {}
    for f in paths:
        try:
            for e in as_records(read_json(f)):
                out[key(e)] = e
        except (OSError, ValueError) as ex:
            warnings.append(f"skipped {os.path.basename(f)}: {ex}")
    return out


def load_jobs(jobs_dir, today):
    """Read, de-duplicate and label every job in jobs_dir.

    Returns a dict with:
      jobs      - unique records, each with derived fields (_deadline, _deadline_label, ...)
      raw       - number of records read
      files     - agent files read
      warnings  - human-readable problems (bad JSON, unreadable deadlines, ...)
      est, renrich - salary estimates and rejected-job enrichments (by company|title)
      salary_filled, moved_passed - counters
    """
    warnings = []
    files = sorted(glob.glob(os.path.join(glob.escape(jobs_dir), "agent_*.json")))
    rows = []
    for f in files:
        try:
            data = read_json(f)
        except (OSError, ValueError) as e:
            warnings.append(f"skipped {os.path.basename(f)}: {e}")
            continue
        for r in as_records(data):
            if not (text(r.get("title")) or text(r.get("company"))):
                warnings.append(f"{os.path.basename(f)}: record without title/company skipped")
                continue
            r = dict(r)
            r["_agent"] = os.path.splitext(os.path.basename(f))[0]
            rows.append(r)

    # De-dupe: same company+title, or same posting URL. Keep the best status
    # (accepted > login_required > rejected), then the highest fit.
    parent = list(range(len(rows)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    seen = {}
    for i, r in enumerate(rows):
        st = text(r.get("status") or "rejected").lower()
        r["status"] = st if st in STATUS_RANK else "rejected"
        link = re.sub(r"/(apply|application)$", "", text(r.get("link")).split("?")[0].rstrip("/").lower())
        comp = re.sub(r"\(.*?\)", "", text(r.get("company")))
        keys = [norm(comp) + "|" + norm(r.get("title"))]
        if len(link) > 30 and not re.search(r"/(careers|jobs)/?$", link):
            keys.append("L:" + link)
        for k in keys:
            if k in seen:
                parent[find(i)] = find(seen[k])
            else:
                seen[k] = i
    groups = {}
    for i in range(len(rows)):
        groups.setdefault(find(i), []).append(rows[i])
    jobs = []
    for members in groups.values():
        members.sort(key=lambda r: (STATUS_RANK[r["status"]], -(num(r.get("fit_pct")) or 0)))
        best = members[0]
        # New optional fields: take them from a duplicate if the kept record lacks them.
        for field in ("deadline", "deadline_source", "reposted"):
            if not text(best.get(field)):
                for m in members[1:]:
                    if text(m.get(field)):
                        best[field] = m[field]
                        break
        jobs.append(best)

    est = _load_lookup(glob.glob(os.path.join(glob.escape(jobs_dir), "salary_estimates.json")), warnings)
    renrich = _load_lookup(sorted(glob.glob(os.path.join(glob.escape(jobs_dir), "rejected_enrich_*.json"))), warnings)

    filled = 0
    for r in jobs:
        sal = text(r.get("salary"))
        e = est.get(key(r))
        if e and (not sal or sal.lower().startswith(("not stated", "n/a"))):
            conf = text(e.get("confidence"))
            sal0 = re.sub(r"\s*\((est\.?|stated)[^)]*\)\s*$", "", text(e.get("salary")), flags=re.I)
            tag = "Stated" if e.get("salary_type") == "Stated" else (
                f"Estimate, {conf.lower()} confidence" if conf else "Estimate")
            r["salary"] = f"{sal0} ({tag})"
            r["_salsrc"] = text(e.get("salary_source"))
            filled += 1

    moved = 0
    for r in jobs:
        d, raw, label, days_left = deadline_status(r, today)
        if raw and not label:
            warnings.append(f"unreadable deadline {raw!r} for {text(r.get('title'))} at {text(r.get('company'))} "
                            "(use YYYY-MM-DD)")
        r["_deadline"], r["_deadline_raw"], r["_deadline_label"], r["_days_left"] = d, raw, label, days_left
        r["_freshness"] = freshness(r, today, label)
        if label == PASSED and r["status"] != "rejected":
            note = f"Closing date passed ({d.isoformat()})"
            old = text(r.get("reject_reason"))
            r["reject_reason"] = note + ("; " + old if old else "")
            r["_moved_from"] = r["status"]
            r["status"] = "rejected"
            moved += 1

    return {"jobs": jobs, "raw": len(rows), "files": files, "warnings": warnings, "est": est,
            "renrich": renrich, "salary_filled": filled, "moved_passed": moved}


def split_tabs(jobs, today):
    """-> (matched, login_required, rejected, closing_soon) in display order."""
    acc = sorted([r for r in jobs if r["status"] == "accepted"], key=lambda r: -priority(r, today))
    login = sorted([r for r in jobs if r["status"] == "login_required"], key=lambda r: -priority(r, today))
    rej = sorted([r for r in jobs if r["status"] == "rejected"], key=lambda r: text(r.get("company")).lower())
    soon = sorted([r for r in acc + login if r["_deadline_label"] in UPCOMING],
                  key=lambda r: (r["_deadline"], -priority(r, today)))
    return acc, login, rej, soon


def rejected_salary(r, renrich, est):
    sal = text(r.get("salary"))
    e = renrich.get(key(r)) or est.get(key(r))
    if e and (not sal or sal.lower().startswith(("not stated", "n/a"))):
        sal0 = re.sub(r"\s*\((est\.?|stated)[^)]*\)\s*$", "", text(e.get("salary")), flags=re.I)
        return f"{sal0} ({'Stated' if e.get('salary_type') == 'Stated' else 'Estimate'})"
    return sal or "Not stated"


def rejected_summary(r, renrich):
    s0 = text(r.get("role_summary"))
    e = renrich.get(key(r))
    if len(s0) < 20 and e:
        return text(e.get("role_summary"))
    return s0
