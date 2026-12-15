"""Merge job-search agent results into an Excel workbook.

Usage:
  python build_workbook.py --dir <jobs_dir> --out <file.xlsx> [--today YYYY-MM-DD] [--name "Candidate Name"]
                           [--ics deadlines.ics]

Reads <jobs_dir>/agent_*.json (job records), optional <jobs_dir>/salary_estimates.json
and <jobs_dir>/rejected_enrich_*.json, de-duplicates, scores, labels deadlines and
freshness, and writes 5 tabs: How to Read, Matched Jobs, Closing Soon,
Login Required, Checked - Rejected. Every tab has a filter row and a frozen header.

Column names are a contract: other skills (job-apply-agent) read this workbook by
header name. Add columns freely; never rename or remove one.
"""
import argparse
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jobdata as jd  # noqa: E402  (sibling module, works from any working directory)

try:
    from openpyxl import Workbook
    from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
    from openpyxl.formatting.rule import CellIsRule, ColorScaleRule
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
except ImportError:  # pragma: no cover
    sys.exit("openpyxl is missing: run  pip install openpyxl  (or pip install -r requirements.txt)")

FONT = "Arial"
HDR_FILL = PatternFill("solid", fgColor="1F3864")
HDR_FONT = Font(name=FONT, bold=True, color="FFFFFF", size=10)
BODY = Font(name=FONT, size=10)
LINK_FONT = Font(name=FONT, size=10, color="0563C1", underline="single")
WRAP = Alignment(wrap_text=True, vertical="top")
HDR_ALIGN = Alignment(wrap_text=True, vertical="center", horizontal="center")
_thin = Side(style="thin", color="D9D9D9")
BORDER = Border(left=_thin, right=_thin, top=_thin, bottom=_thin)

# label -> (fill, font colour). Shared colour scheme with the other career skills.
LABEL_STYLE = {
    jd.PASSED: ("D9D9D9", "595959"),        # grey
    jd.DUE_7: ("FFC7CE", "9C0006"),         # red
    jd.DUE_14: ("F8CBAD", "843C0C"),        # orange
    jd.DUE_30: ("FFEB9C", "7F6000"),        # yellow
    jd.OPEN: ("C6EFCE", "006100"),          # green
    jd.ROLLING: ("DDEBF7", "1F4E78"),       # blue
    jd.NEW_TODAY: ("C6EFCE", "006100"),
    jd.THIS_WEEK: ("E2EFDA", "375623"),
    jd.THIS_MONTH: ("F2F2F2", "404040"),
    jd.STALE: ("D9D9D9", "595959"),
    jd.OLDER_OPEN: ("DDEBF7", "1F4E78"),
    jd.REPOSTED: ("E4DFEC", "5B2C6F"),
    jd.DATE_UNKNOWN: ("FFFFFF", "7F7F7F"),
}

# Existing v1.0 columns keep their names; v1.1 added Deadline, Deadline Status, Freshness.
JOB_COLS = [
    ("Rank", 6), ("Job Title", 30), ("Company", 20), ("Apply Link", 14), ("Salary", 22), ("Fit %", 7),
    ("Chances %", 9), ("Avg %", 7), ("Recency", 11), ("Recency Bonus", 9), ("Priority Score", 9),
    ("Posted", 16), ("Deadline", 12), ("Deadline Status", 14), ("Freshness", 15),
    ("Work Mode", 10), ("Location", 20), ("International Co.", 10), ("Employment", 11),
    ("Experience Required", 16), ("Resume Changes", 13), ("What to Change in Resume", 45),
    ("Role / Job Description", 60), ("Key Requirements", 45), ("About the Company", 45),
    ("Source", 16), ("Link Verification", 30), ("Full URL", 40), ("Salary Basis / Source", 45),
]
SOON_COLS = [
    ("Deadline", 12), ("Days Left", 8), ("Deadline Status", 14), ("Job Title", 30), ("Company", 20),
    ("Apply Link", 14), ("Tab", 14), ("Fit %", 7), ("Chances %", 9), ("Salary", 22), ("Work Mode", 10),
    ("Location", 20), ("Posted", 16), ("Freshness", 15), ("Deadline Source", 30), ("Full URL", 40),
]
REJ_COLS = [
    ("Job Title", 32), ("Company", 22), ("Reason Rejected", 50), ("Salary", 24), ("Role Summary", 55),
    ("Location", 22), ("Work Mode", 10), ("Experience Required", 18), ("Posted", 16), ("Employment", 12),
    ("About the Company", 40), ("Source", 16), ("Link", 45), ("Deadline", 12), ("Deadline Status", 14),
    ("Freshness", 15),
]


class Formula(str):
    """A value we generated that must be written as an Excel formula."""


def safe_text(s):
    s = ILLEGAL_CHARACTERS_RE.sub("", s)
    return s if len(s) <= 32767 else s[:32760] + " […]"


def put(ws, row, col, value):
    c = ws.cell(row=row, column=col)
    if isinstance(value, Formula):
        c.value = str(value)
    elif isinstance(value, str):
        c.value = safe_text(value)
        c.data_type = "s"  # scraped text is never allowed to become a formula ("=HYPERLINK(...")
    else:
        c.value = value
    return c


def is_web_link(link):
    return bool(jd.web_url(link))


def write_table(ws, cols, rows, row_height, freeze):
    """cols: [(name, width)]; rows: list of {name: value}. Returns {name: column letter}."""
    letters = {}
    for i, (name, width) in enumerate(cols, 1):
        c = put(ws, 1, i, name)
        c.fill, c.font, c.alignment = HDR_FILL, HDR_FONT, HDR_ALIGN
        ws.column_dimensions[get_column_letter(i)].width = width
        letters[name] = get_column_letter(i)
    for r_idx, values in enumerate(rows, start=2):
        for i, (name, _) in enumerate(cols, 1):
            c = put(ws, r_idx, i, values.get(name))
            c.font, c.alignment, c.border = BODY, WRAP, BORDER
            if isinstance(c.value, dt.date):
                c.number_format = "yyyy-mm-dd"
        ws.row_dimensions[r_idx].height = row_height
        for name in ("Apply Link", "Full URL", "Link"):
            link = values.get("_link") or ""
            if name in letters and is_web_link(link):
                c = ws[f"{letters[name]}{r_idx}"]
                c.hyperlink, c.font = link, LINK_FONT
    last = max(len(rows) + 1, 2)
    ws.freeze_panes = freeze
    ws.auto_filter.ref = f"A1:{get_column_letter(len(cols))}{last}"
    ws.row_dimensions[1].height = 32
    if rows:
        for name in ("Deadline Status", "Freshness"):
            if name in letters:
                add_label_rules(ws, f"{letters[name]}2:{letters[name]}{len(rows) + 1}")
    return letters


def add_label_rules(ws, rng):
    for label, (fill, font) in LABEL_STYLE.items():
        ws.conditional_formatting.add(rng, CellIsRule(
            operator="equal", formula=[f'"{label}"'],
            fill=PatternFill("solid", fgColor=fill, bgColor=fill), font=Font(color=font, bold=True)))


def deadline_cell(r):
    return r["_deadline"] if r["_deadline"] else (r["_deadline_raw"] or None)


def job_row(r, idx, today, letters):
    d = jd.posted_date(r)
    rec, bonus = jd.recency(d, today)
    link = jd.text(r.get("link"))
    salary = jd.text(r.get("salary")) or "Not stated"
    F, G, H, J = (letters[n] for n in ("Fit %", "Chances %", "Avg %", "Recency Bonus"))
    return {
        "_link": link,
        "Rank": idx - 1, "Job Title": jd.text(r.get("title")), "Company": jd.text(r.get("company")),
        "Apply Link": "Open job ↗" if link else "", "Salary": salary,
        "Fit %": jd.num(r.get("fit_pct")), "Chances %": jd.num(r.get("chances_pct")),
        "Avg %": Formula(f'=IFERROR(ROUND(AVERAGE({F}{idx}:{G}{idx}),0),"")'),
        "Recency": rec, "Recency Bonus": bonus,
        "Priority Score": Formula(f'=IFERROR({H}{idx}+{J}{idx},"")'),
        "Posted": jd.text(r.get("posted")) or (d.isoformat() if d else ""),
        "Deadline": deadline_cell(r), "Deadline Status": r["_deadline_label"], "Freshness": r["_freshness"],
        "Work Mode": jd.text(r.get("work_mode")), "Location": jd.text(r.get("location")),
        "International Co.": "Yes" if jd.truthy(r.get("international")) else "No",
        "Employment": jd.text(r.get("employment_type")),
        "Experience Required": jd.text(r.get("experience_required")),
        "Resume Changes": jd.text(r.get("resume_changes")),
        "What to Change in Resume": jd.text(r.get("resume_change_details")),
        "Role / Job Description": jd.text(r.get("role_summary")),
        "Key Requirements": jd.text(r.get("key_requirements")),
        "About the Company": jd.text(r.get("company_about")), "Source": jd.text(r.get("source")),
        "Link Verification": jd.text(r.get("verified")), "Full URL": link,
        "Salary Basis / Source": r.get("_salsrc") or ("From the job posting" if salary != "Not stated" else ""),
    }


def write_jobs(ws, items, today):
    letters = {name: get_column_letter(i) for i, (name, _) in enumerate(JOB_COLS, 1)}
    rows = [job_row(r, idx, today, letters) for idx, r in enumerate(items, start=2)]
    write_table(ws, JOB_COLS, rows, 90, "D2")
    if items:
        last = len(items) + 1
        for name in ("Fit %", "Chances %", "Avg %", "Priority Score"):
            col = letters[name]
            ws.conditional_formatting.add(f"{col}2:{col}{last}", ColorScaleRule(
                start_type="num", start_value=30, start_color="F8696B", mid_type="num", mid_value=60,
                mid_color="FFEB84", end_type="num", end_value=90, end_color="63BE7B"))


def write_soon(ws, items):
    rows = []
    for r in items:
        link = jd.text(r.get("link"))
        d = jd.posted_date(r)
        rows.append({
            "_link": link, "Deadline": r["_deadline"], "Days Left": r["_days_left"],
            "Deadline Status": r["_deadline_label"], "Job Title": jd.text(r.get("title")),
            "Company": jd.text(r.get("company")), "Apply Link": "Open job ↗" if link else "",
            "Tab": jd.TAB_FOR_STATUS[r["status"]], "Fit %": jd.num(r.get("fit_pct")),
            "Chances %": jd.num(r.get("chances_pct")), "Salary": jd.text(r.get("salary")) or "Not stated",
            "Work Mode": jd.text(r.get("work_mode")), "Location": jd.text(r.get("location")),
            "Posted": jd.text(r.get("posted")) or (d.isoformat() if d else ""), "Freshness": r["_freshness"],
            "Deadline Source": jd.text(r.get("deadline_source")), "Full URL": link,
        })
    write_table(ws, SOON_COLS, rows, 45, "D2")


def write_rejected(ws, items, renrich, est):
    rows = []
    for r in items:
        link = jd.text(r.get("link"))
        rows.append({
            "_link": link, "Job Title": jd.text(r.get("title")), "Company": jd.text(r.get("company")),
            "Reason Rejected": jd.text(r.get("reject_reason")), "Salary": jd.rejected_salary(r, renrich, est),
            "Role Summary": jd.rejected_summary(r, renrich), "Location": jd.text(r.get("location")),
            "Work Mode": jd.text(r.get("work_mode")), "Experience Required": jd.text(r.get("experience_required")),
            "Posted": jd.text(r.get("posted")), "Employment": jd.text(r.get("employment_type")),
            "About the Company": jd.text(r.get("company_about")), "Source": jd.text(r.get("source")),
            "Link": link, "Deadline": deadline_cell(r), "Deadline Status": r["_deadline_label"],
            "Freshness": r["_freshness"],
        })
    write_table(ws, REJ_COLS, rows, 60, "C2")


def write_how_to_read(ws, name, today):
    title = f"Job search for {name}, built {today.strftime('%d %b %Y')}"
    entries = [
        ("Tabs", None),
        ("Matched Jobs", "Verified, qualified roles you can apply to directly, sorted by Priority Score."),
        ("Closing Soon", "Every Matched or Login Required job whose posting states a closing date that has not "
                         "passed, soonest first. Apply to the red and orange rows first."),
        ("Login Required", "Good roles where viewing or applying needs a login (LinkedIn Easy Apply, Wellfound, "
                           "YC, Naukri, etc.)."),
        ("Checked - Rejected", "Every listing checked and dropped, with the reason. Jobs whose closing date has "
                               "passed are moved here automatically."),
        ("Columns", None),
        ("Fit %", "How well your CV's skills and keywords match the job description (estimate)."),
        ("Chances %", "Estimated odds of being shortlisted given your experience, competition and location "
                      "rules. Not offer odds."),
        ("Avg %", "Formula: average of Fit % and Chances %."),
        ("Recency / Recency Bonus", "Today +10, Yesterday +7, This week +4, This month 0, Older -5, Unknown 0."),
        ("Priority Score", "Formula: Avg % + Recency Bonus. Rank follows this score (fresh + good fit first)."),
        ("Deadline", "Closing date stated on the posting (Workday posting end date, 'apply by', government "
                     "jobs, new-grad windows). Blank when the posting states none."),
        ("Deadline Status", "Label as of the build date:"),
        (jd.PASSED, "Closing date has passed (these rows sit on Checked - Rejected)."),
        (jd.DUE_7, "Closes within 7 days, including today."),
        (jd.DUE_14, "Closes in 8 to 14 days."),
        (jd.DUE_30, "Closes in 15 to 30 days."),
        (jd.OPEN, "Closes in more than 30 days."),
        (jd.ROLLING, "No closing date stated, or the posting says it is open until filled."),
        ("Freshness", "How old the posting is, as of the build date:"),
        (jd.NEW_TODAY, "Posted today."),
        (jd.THIS_WEEK, "Posted 1 to 7 days ago."),
        (jd.THIS_MONTH, "Posted 8 to 29 days ago."),
        (jd.STALE, "Posted 30+ days ago with no closing date ahead: often already filled. Apply only if "
                   "it is a great fit."),
        (jd.OLDER_OPEN, "Posted 30+ days ago, but its stated closing date is still ahead."),
        (jd.REPOSTED, "The board marks it as reposted, or the same role was seen under an older ID."),
        (jd.DATE_UNKNOWN, "The posting date could not be found."),
        ("Resume Changes", "As is = your CV already fits. Few changes = reword or reorder what your CV already "
                           "shows. Major changes = heavy rewording, or several gaps to answer first."),
        ("What to Change in Resume", "One item per line. 'Reword/emphasise: <your CV item> → <JD term>' uses only "
                                     "what your CV already shows. 'Gap: ...?' is a question: add that skill only if "
                                     "you really have it, in your own words. Nothing here is a bullet to paste in, "
                                     "and no numbers, titles or employers are ever suggested that your CV lacks."),
        ("Salary", "'Stated' = from the posting. 'Estimate' = market range from Glassdoor, AmbitionBox, "
                   "Levels.fyi etc., with source and confidence. Estimates are guides, not offers."),
        ("Link Verification", "How and when the posting was confirmed live. Postings can close any time; "
                              "apply early."),
        ("Filters", None),
        ("Filter buttons", "Every tab has filter buttons on its header row: e.g. show only 'Due ≤7 days', or "
                           "hide 'Stale 30+ days (likely filled)'."),
        ("Labels are text", "Deadline Status and Freshness are plain text, so they filter and sort in Excel, "
                            "Google Sheets and LibreOffice. Rebuild the workbook to refresh them."),
        ("Calendar", "export_deadlines_ics.py (or build_workbook.py --ics) writes deadlines.ics for Google, "
                     "Outlook or Apple Calendar."),
        ("Note", "Scores are judgment-based estimates, not data from the job sites."),
    ]
    c = ws.cell(row=1, column=1, value=title)
    c.font = Font(name=FONT, size=13, bold=True)
    ws.merge_cells("A1:B1")
    ws.row_dimensions[1].height = 24
    for i, h in enumerate(("Item", "What it means"), 1):
        c = put(ws, 2, i, h)
        c.fill, c.font, c.alignment = HDR_FILL, HDR_FONT, HDR_ALIGN
    ws.column_dimensions["A"].width = 30
    ws.column_dimensions["B"].width = 110
    for i, (item, meaning) in enumerate(entries, start=3):
        a, b = put(ws, i, 1, item), put(ws, i, 2, meaning or "")
        for c in (a, b):
            c.alignment = Alignment(wrap_text=True, vertical="top")
            c.font = Font(name=FONT, size=10, bold=meaning is None)
        if meaning is None:
            for c in (a, b):
                c.fill = PatternFill("solid", fgColor="D9E1F2")
        if item in LABEL_STYLE:
            fill, font = LABEL_STYLE[item]
            a.fill = PatternFill("solid", fgColor=fill)
            a.font = Font(name=FONT, size=10, bold=True, color=font)
    ws.freeze_panes = "A3"
    ws.auto_filter.ref = f"A2:B{len(entries) + 2}"


def build(jobs_dir, out, today, name, ics=None):
    data = jd.load_jobs(jobs_dir, today)
    for w in data["warnings"]:
        print("warning:", w, file=sys.stderr)
    if not data["files"]:
        print(f"No agent_*.json files in {jobs_dir!r} yet: nothing to build.", file=sys.stderr)
        return 2
    acc, login, rej, soon = jd.split_tabs(data["jobs"], today)
    print("salary filled from estimates:", data["salary_filled"])
    print("raw", data["raw"], "unique", len(data["jobs"]))
    print("accepted", len(acc), "login", len(login), "rejected", len(rej),
          "closing soon", len(soon), "deadline passed -> rejected", data["moved_passed"])

    wb = Workbook()
    write_how_to_read(wb.active, name, today)
    wb.active.title = "How to Read"
    write_jobs(wb.create_sheet("Matched Jobs"), acc, today)
    write_soon(wb.create_sheet("Closing Soon"), soon)
    write_jobs(wb.create_sheet("Login Required"), login, today)
    write_rejected(wb.create_sheet("Checked - Rejected"), rej, data["renrich"], data["est"])
    wb.active = 1
    folder = os.path.dirname(os.path.abspath(out))
    os.makedirs(folder, exist_ok=True)
    try:
        wb.save(out)
    except PermissionError:
        print(f"Cannot write {out}: is it open in Excel? Close it or use another --out name.", file=sys.stderr)
        return 1
    print("saved", out)
    if ics:
        from export_deadlines_ics import write_ics
        write_ics(ics, soon, today)
        print("saved", ics, f"({len(soon)} deadlines)")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Merge job-search agent results into an Excel workbook.")
    ap.add_argument("--dir", default=".", help="folder with the agents' agent_*.json files")
    ap.add_argument("--out", default="Job_Search.xlsx")
    ap.add_argument("--today", default=dt.date.today().isoformat(), type=dt.date.fromisoformat,
                    help="date the recency, deadline and freshness labels are computed for (default: today)")
    ap.add_argument("--name", default="the candidate")
    ap.add_argument("--ics", help="also write the upcoming deadlines to this .ics calendar file")
    a = ap.parse_args(argv)
    return build(a.dir, a.out, a.today, a.name, a.ics)


if __name__ == "__main__":
    sys.exit(main())
