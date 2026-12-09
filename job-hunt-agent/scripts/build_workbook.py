"""Merge job-search agent results into an Excel workbook.

Usage:
  python build_workbook.py --dir <jobs_dir> --out <file.xlsx> [--today YYYY-MM-DD] [--name "Candidate Name"]

Reads <jobs_dir>/agent_*.json (job records), optional <jobs_dir>/salary_estimates.json
and <jobs_dir>/rejected_enrich_*.json, de-duplicates, scores and writes 4 tabs:
How to Read, Matched Jobs, Login Required, Checked - Rejected.
"""
import json, glob, re, datetime as dt, sys, argparse
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.formatting.rule import ColorScaleRule

ap = argparse.ArgumentParser()
ap.add_argument("--dir", default=".")
ap.add_argument("--out", default="Job_Search.xlsx")
ap.add_argument("--today", default=dt.date.today().isoformat())
ap.add_argument("--name", default="the candidate")
A = ap.parse_args()
JOBS_DIR = A.dir.rstrip("/")
TODAY = dt.date.fromisoformat(A.today)
OUT = A.out

rows = []
for f in sorted(glob.glob(JOBS_DIR + "/agent_*.json")):
    try:
        data = json.load(open(f))
    except Exception as e:
        print("bad json", f, e); continue
    for r in data:
        r["_agent"] = f.split("/")[-1][:-5]
        rows.append(r)

def norm(s): return re.sub(r"[^a-z0-9]", "", (s or "").lower())

def pdate(r):
    s = (r.get("posted_date") or "").strip()
    try: return dt.date.fromisoformat(s[:10])
    except Exception: return None

def recency(d):
    if not d: return ("Unknown", 0)
    n = (TODAY - d).days
    if n <= 0: return ("Today", 10)
    if n == 1: return ("Yesterday", 7)
    if n <= 7: return ("This week", 4)
    if n <= 30: return ("This month", 0)
    return ("Older", -5)

def num(v):
    try: return int(round(float(str(v).strip("% "))))
    except Exception: return None

# dedupe: keep best status (accepted > login_required > rejected), then highest fit
rank_status = {"accepted": 0, "login_required": 1, "rejected": 2}
parent = list(range(len(rows)))
def find(i):
    while parent[i] != i:
        parent[i] = parent[parent[i]]; i = parent[i]
    return i
seen_keys = {}
for i, r in enumerate(rows):
    st = (r.get("status") or "rejected").lower()
    r["status"] = st if st in rank_status else "rejected"
    link = re.sub(r"/(apply|application)$", "", (r.get("link") or "").split("?")[0].rstrip("/").lower())
    comp = re.sub(r"\(.*?\)", "", r.get("company") or "")
    keys = [norm(comp) + "|" + norm(r.get("title"))]
    if len(link) > 30 and not re.search(r"/(careers|jobs)/?$", link): keys.append("L:" + link)
    for k in keys:
        if k in seen_keys: parent[find(i)] = find(seen_keys[k])
        else: seen_keys[k] = i
groups = {}
for i in range(len(rows)): groups.setdefault(find(i), []).append(rows[i])
best = {}
for g, members in groups.items():
    members.sort(key=lambda r: (rank_status[r["status"]], -(num(r.get("fit_pct")) or 0)))
    best[g] = (0, members[0])
uniq = [v[1] for v in best.values()]
try:
    est = {norm(e.get("company"))+"|"+norm(e.get("title")): e for e in json.load(open(JOBS_DIR + "/salary_estimates.json"))}
except Exception:
    est = {}
filled = 0
for r in uniq:
    sal = (r.get("salary") or "").strip()
    e = est.get(norm(r.get("company"))+"|"+norm(r.get("title")))
    if e and (not sal or sal.lower().startswith("not stated") or sal.lower().startswith("n/a")):
        src = e.get("salary_source") or ""
        conf = e.get("confidence") or ""
        sal0 = re.sub(r"\s*\((est\.?|stated)[^)]*\)\s*$", "", str(e.get('salary') or ""), flags=re.I)
        tag = "Stated" if e.get("salary_type") == "Stated" else (f"Estimate, {conf.lower()} confidence" if conf else "Estimate")
        r["salary"] = f"{sal0} ({tag})"
        r["_salsrc"] = src
        filled += 1
print("salary filled from estimates:", filled)
print("raw", len(rows), "unique", len(uniq))

FONT = "Arial"
hdr_fill = PatternFill("solid", fgColor="1F3864")
hdr_font = Font(name=FONT, bold=True, color="FFFFFF", size=10)
body = Font(name=FONT, size=10)
link_font = Font(name=FONT, size=10, color="0563C1", underline="single")
wrap = Alignment(wrap_text=True, vertical="top")
thin = Side(style="thin", color="D9D9D9")
border = Border(left=thin, right=thin, top=thin, bottom=thin)

JOB_COLS = [
    ("Rank", 6), ("Job Title", 30), ("Company", 20), ("Apply Link", 14), ("Salary", 22), ("Fit %", 7), ("Chances %", 9),
    ("Avg %", 7), ("Recency", 11), ("Recency Bonus", 9), ("Priority Score", 9), ("Posted", 16),
    ("Work Mode", 10), ("Location", 20), ("International Co.", 10), ("Employment", 11),
    ("Experience Required", 16), ("Resume Changes", 13), ("What to Change in Resume", 45),
    ("Role / Job Description", 60), ("Key Requirements", 45), ("About the Company", 45),
    ("Source", 16), ("Link Verification", 30), ("Full URL", 40), ("Salary Basis / Source", 45),
]

def write_jobs(ws, items, title_note):
    ws.append([c for c, _ in JOB_COLS])
    for i, (c, w) in enumerate(JOB_COLS, 1):
        cell = ws.cell(row=1, column=i)
        cell.fill, cell.font, cell.alignment = hdr_fill, hdr_font, Alignment(wrap_text=True, vertical="center", horizontal="center")
        ws.column_dimensions[get_column_letter(i)].width = w
    for idx, r in enumerate(items, start=2):
        d = pdate(r); rec, bonus = recency(d)
        link = (r.get("link") or "").strip()
        posted = r.get("posted") or (d.isoformat() if d else "")
        vals = [
            idx - 1, r.get("title"), r.get("company"), "Open job ↗" if link else "",
            r.get("salary") or "Not stated",
            num(r.get("fit_pct")), num(r.get("chances_pct")),
            f"=IFERROR(ROUND(AVERAGE(F{idx}:G{idx}),0),\"\")", rec, bonus,
            f"=IFERROR(H{idx}+J{idx},\"\")", posted, r.get("work_mode"), r.get("location"),
            "Yes" if r.get("international") in (True, "true", "Yes", "yes") else "No",
            r.get("employment_type"), r.get("experience_required"),
            r.get("resume_changes"), r.get("resume_change_details"), r.get("role_summary"),
            r.get("key_requirements"), r.get("company_about"), r.get("source"), r.get("verified"), link,
            r.get("_salsrc") or ("From the job posting" if (r.get("salary") or "Not stated") != "Not stated" else ""),
        ]
        ws.append(vals)
        for col in range(1, len(JOB_COLS) + 1):
            c = ws.cell(row=idx, column=col); c.font = body; c.alignment = wrap; c.border = border
        if link:
            c = ws.cell(row=idx, column=4); c.hyperlink = link; c.font = link_font
            c2 = ws.cell(row=idx, column=25); c2.hyperlink = link; c2.font = link_font
        ws.row_dimensions[idx].height = 90
    last = len(items) + 1
    ws.freeze_panes = "D2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(JOB_COLS))}{max(last,2)}"
    if last >= 2:
        for colL in ("F", "G", "H", "K"):
            ws.conditional_formatting.add(f"{colL}2:{colL}{last}", ColorScaleRule(start_type="num", start_value=30, start_color="F8696B", mid_type="num", mid_value=60, mid_color="FFEB84", end_type="num", end_value=90, end_color="63BE7B"))
    ws.row_dimensions[1].height = 32

def prio(r):
    f, c = num(r.get("fit_pct")) or 0, num(r.get("chances_pct")) or 0
    return (f + c) / 2 + recency(pdate(r))[1]

acc = sorted([r for r in uniq if r["status"] == "accepted"], key=lambda r: -prio(r))
login = sorted([r for r in uniq if r["status"] == "login_required"], key=lambda r: -prio(r))
rej = [r for r in uniq if r["status"] == "rejected"]
print("accepted", len(acc), "login", len(login), "rejected", len(rej))

wb = Workbook()
ws = wb.active; ws.title = "Matched Jobs"
write_jobs(ws, acc, "")
ws2 = wb.create_sheet("Login Required"); write_jobs(ws2, login, "")

ws3 = wb.create_sheet("Checked - Rejected")
RC = [("Job Title", 32), ("Company", 22), ("Reason Rejected", 50), ("Salary", 24), ("Role Summary", 55),
      ("Location", 22), ("Work Mode", 10), ("Experience Required", 18), ("Posted", 16), ("Employment", 12),
      ("About the Company", 40), ("Source", 16), ("Link", 45)]
renrich = {}
for f in glob.glob(JOBS_DIR + "/rejected_enrich_*.json"):
    try:
        for e in json.load(open(f)):
            renrich[norm(e.get("company"))+"|"+norm(e.get("title"))] = e
    except Exception as ex:
        print("bad enrich", f, ex)
def rsal(r):
    sal = (r.get("salary") or "").strip()
    e = renrich.get(norm(r.get("company"))+"|"+norm(r.get("title"))) or est.get(norm(r.get("company"))+"|"+norm(r.get("title")))
    if e and (not sal or sal.lower().startswith(("not stated","n/a"))):
        t = e.get("salary_type",""); src = e.get("salary_source","")
        sal0 = re.sub(r"\s*\((est\.?|stated)[^)]*\)\s*$", "", str(e.get('salary') or ""), flags=re.I)
        return f"{sal0} ({'Stated' if t=='Stated' else 'Estimate'})"
    return sal or "Not stated"
def rsum(r):
    s0 = (r.get("role_summary") or "").strip()
    e = renrich.get(norm(r.get("company"))+"|"+norm(r.get("title")))
    if len(s0) < 20 and e: return e.get("role_summary")
    return s0
ws3.append([c for c, _ in RC])
for i, (c, w) in enumerate(RC, 1):
    cell = ws3.cell(row=1, column=i); cell.fill, cell.font = hdr_fill, hdr_font
    cell.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
    ws3.column_dimensions[get_column_letter(i)].width = w
for j, r in enumerate(sorted(rej, key=lambda r: (r.get("company") or "").lower()), start=2):
    link = (r.get("link") or "").strip()
    ws3.append([r.get("title"), r.get("company"), r.get("reject_reason"), rsal(r), rsum(r), r.get("location"),
                r.get("work_mode"), r.get("experience_required"), r.get("posted"), r.get("employment_type"),
                r.get("company_about"), r.get("source"), link])
    for col in range(1, len(RC) + 1):
        c = ws3.cell(row=j, column=col); c.font = body; c.alignment = wrap; c.border = border
    if link:
        c = ws3.cell(row=j, column=13); c.hyperlink = link; c.font = link_font
    ws3.row_dimensions[j].height = 60
ws3.freeze_panes = "C2"; ws3.auto_filter.ref = f"A1:M{max(len(rej)+1,2)}"

ws4 = wb.create_sheet("How to Read")
notes = [
    (f"Job search for {A.name} — built {TODAY.strftime('%d %b %Y')}", True),
    ("", False),
    ("Tabs", True),
    ("Matched Jobs — verified, qualified roles you can apply to directly (sorted by Priority Score).", False),
    ("Login Required — good roles where viewing/applying needs a login (LinkedIn Easy Apply, Wellfound, YC, Naukri, etc.).", False),
    ("Checked - Rejected — every listing checked and dropped, with the reason.", False),
    ("", False),
    ("Columns", True),
    ("Fit % — how well your CV's skills/keywords match the job description (estimate).", False),
    ("Chances % — estimated odds of being shortlisted given the candidate's experience, competition and location rules. Not offer odds.", False),
    ("Avg % — formula: average of Fit % and Chances %.", False),
    ("Recency Bonus — assumption used for ranking: Today +10, Yesterday +7, This week +4, This month 0, Older −5, Unknown 0.", False),
    ("Priority Score — formula: Avg % + Recency Bonus. Rank is ordered by this score (fresh + good fit first).", False),
    ("Resume Changes — As is / Few changes / Major changes, with the specific keywords or bullets to add next to it. Only add skills you can defend in an interview.", False),
    ("Salary — 'Stated' = from the posting itself. 'Estimated' = market range for that company/level in India from Glassdoor, AmbitionBox, Levels.fyi etc., with source and confidence. Estimates are guides, not offers.", False),
    ("Link Verification — how and when the posting was confirmed live. Postings can close any time; apply early.", False),
    ("", False),
    ("Scores are judgment-based estimates, not data from the job sites. Salary is shown as stated or estimated (see Salary Basis / Source).", False),
]
ws4.column_dimensions["A"].width = 140
for i, (t, b) in enumerate(notes, 1):
    c = ws4.cell(row=i, column=1, value=t); c.font = Font(name=FONT, size=11 if not b else 12, bold=b); c.alignment = Alignment(wrap_text=True)
wb.move_sheet("How to Read", offset=-3)
wb.active = 1
wb.save(OUT)
print("saved", OUT)
