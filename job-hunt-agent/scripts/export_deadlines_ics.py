"""Export application deadlines to a calendar file (.ics). Standard library only.

Usage:
  python export_deadlines_ics.py --dir <jobs_dir> [--out deadlines.ics] [--today YYYY-MM-DD] [--remind-days 3]

Reads the same agent_*.json files as build_workbook.py and writes one all-day
event per Matched / Login Required job whose posting states a closing date that
has not passed yet (the "Closing Soon" tab). Import the file into Google
Calendar, Outlook or Apple Calendar.
"""
import argparse
import datetime as dt
import hashlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jobdata  # noqa: E402  (sibling module, works from any working directory)


def _escape(value):
    """RFC 5545 TEXT escaping."""
    s = jobdata.text(value).replace("\r\n", "\n").replace("\r", "\n")
    return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def _fold(line):
    """Fold a content line to at most 75 octets (RFC 5545 section 3.1)."""
    out, cur, size = [], "", 0
    for ch in line:
        n = len(ch.encode("utf-8"))
        limit = 75 if not out else 74  # continuation lines start with a space
        if size + n > limit:
            out.append(cur)
            cur, size = ch, n
        else:
            cur += ch
            size += n
    out.append(cur)
    return "\r\n ".join(out)


def build_ics(closing_soon, today, remind_days=3, now=None):
    """closing_soon: records from jobdata.split_tabs(...)[3]. Returns the .ics text."""
    now = now or dt.datetime.now(dt.timezone.utc)
    stamp = now.strftime("%Y%m%dT%H%M%SZ")
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//job-hunt-agent//Application deadlines//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "X-WR-CALNAME:Job application deadlines",
    ]
    for r in closing_soon:
        d = r["_deadline"]
        title, company = jobdata.text(r.get("title")), jobdata.text(r.get("company"))
        link = jobdata.web_url(r.get("link"))  # never write an unchecked value into a content line
        uid_src = (link or f"{company}|{title}") + "|" + d.isoformat()
        uid = hashlib.sha1(uid_src.encode("utf-8")).hexdigest()[:20] + "@job-hunt-agent"
        tab = jobdata.TAB_FOR_STATUS.get(r["status"], "")
        source = jobdata.text(r.get("deadline_source"))
        desc = [f"{r['_deadline_label']} (as of {today.isoformat()})."
                + (f" Closing date from: {source}." if source else ""),
                f"Fit {jobdata.text(r.get('fit_pct')) or '?'}% / Chances {jobdata.text(r.get('chances_pct')) or '?'}%"
                f" - {tab} tab of your job-hunt-agent workbook."]
        if link:
            desc.append("Apply: " + link)
        event = [
            "BEGIN:VEVENT",
            "UID:" + uid,
            "DTSTAMP:" + stamp,
            "DTSTART;VALUE=DATE:" + d.strftime("%Y%m%d"),
            "DTEND;VALUE=DATE:" + (d + dt.timedelta(days=1)).strftime("%Y%m%d"),
            "SUMMARY:" + _escape(f"Applications close: {title} - {company}"),
            "DESCRIPTION:" + _escape("\n".join(desc)),
            "CATEGORIES:Job applications",
            "TRANSP:TRANSPARENT",
        ]
        if link:
            event.append("URL:" + link)
        if remind_days and remind_days > 0:
            event += ["BEGIN:VALARM", "ACTION:DISPLAY",
                      "DESCRIPTION:" + _escape(f"{remind_days} days left to apply: {title} - {company}"),
                      f"TRIGGER:-P{int(remind_days)}D", "END:VALARM"]
        event.append("END:VEVENT")
        lines += event
    lines.append("END:VCALENDAR")
    return "\r\n".join(_fold(line) for line in lines) + "\r\n"


def write_ics(path, closing_soon, today, remind_days=3):
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(build_ics(closing_soon, today, remind_days))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Export job application deadlines to an .ics calendar file.")
    ap.add_argument("--dir", default=".", help="folder with the agents' agent_*.json files")
    ap.add_argument("--out", default="deadlines.ics")
    ap.add_argument("--today", default=dt.date.today().isoformat(), type=dt.date.fromisoformat,
                    help="date the labels are computed for (default: today)")
    ap.add_argument("--remind-days", default=3, type=int, help="reminder this many days before (0 = none)")
    a = ap.parse_args(argv)
    data = jobdata.load_jobs(a.dir, a.today)
    for w in data["warnings"]:
        print("warning:", w, file=sys.stderr)
    soon = jobdata.split_tabs(data["jobs"], a.today)[3]
    write_ics(a.out, soon, a.today, a.remind_days)
    print(f"saved {a.out} ({len(soon)} deadline{'s' if len(soon) != 1 else ''})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
