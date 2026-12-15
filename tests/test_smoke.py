"""Smoke tests: build the example workbook and calendar, check the contract other tools rely on.

Run:  python -m unittest discover -s tests -v      (needs openpyxl)
"""
import datetime as dt
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "job-hunt-agent", "scripts")
EXAMPLES = os.path.join(ROOT, "examples")
TODAY = "2026-12-09"
sys.path.insert(0, SCRIPTS)

import jobdata as jd  # noqa: E402

try:
    import openpyxl
except ImportError:  # pragma: no cover
    openpyxl = None

# v1.0 column names: job-apply-agent reads the workbook by these headers. Never rename or remove.
V1_JOB_COLS = ["Rank", "Job Title", "Company", "Apply Link", "Salary", "Fit %", "Chances %", "Avg %", "Recency",
               "Recency Bonus", "Priority Score", "Posted", "Work Mode", "Location", "International Co.",
               "Employment", "Experience Required", "Resume Changes", "What to Change in Resume",
               "Role / Job Description", "Key Requirements", "About the Company", "Source", "Link Verification",
               "Full URL", "Salary Basis / Source"]
V1_REJ_COLS = ["Job Title", "Company", "Reason Rejected", "Salary", "Role Summary", "Location", "Work Mode",
               "Experience Required", "Posted", "Employment", "About the Company", "Source", "Link"]
V1_1_COLS = ["Deadline", "Deadline Status", "Freshness"]


def run(script, *args):
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    return subprocess.run([sys.executable, os.path.join(SCRIPTS, script)] + list(args),
                          capture_output=True, text=True, encoding="utf-8", env=env)


def rows_by_header(ws):
    header = [c.value for c in ws[1]]
    return header, [dict(zip(header, r)) for r in ws.iter_rows(min_row=2, values_only=True)]


class LabelTests(unittest.TestCase):
    today = dt.date(2026, 12, 9)

    def label(self, deadline):
        return jd.deadline_status({"deadline": deadline}, self.today)[2]

    def test_deadline_boundaries(self):
        cases = {"2026-12-08": jd.PASSED, "2026-12-09": jd.DUE_7, "2026-12-16": jd.DUE_7, "2026-12-17": jd.DUE_14,
                 "2026-12-23": jd.DUE_14, "2026-12-24": jd.DUE_30, "2027-01-08": jd.DUE_30, "2027-01-09": jd.OPEN,
                 "": jd.ROLLING, "Rolling basis": jd.ROLLING, "Open until filled": jd.ROLLING, "soon-ish": ""}
        for deadline, want in cases.items():
            self.assertEqual(self.label(deadline), want, deadline)

    def test_date_formats(self):
        for s in ("2026-12-31", "2026-12-31T23:59:00Z", "31 Dec 2026", "31st December 2026", "Dec 31, 2026",
                  "December 31 2026"):
            self.assertEqual(jd.parse_date(s), dt.date(2026, 12, 31), s)
        self.assertIsNone(jd.parse_date("12/31/2026"))  # ambiguous: agents must send ISO

    def test_freshness(self):
        f = lambda posted, label=jd.ROLLING, **kw: jd.freshness(dict(posted_date=posted, **kw), self.today, label)
        self.assertEqual(f("2026-12-09"), jd.NEW_TODAY)
        self.assertEqual(f("2026-12-02"), jd.THIS_WEEK)
        self.assertEqual(f("2026-12-01"), jd.THIS_MONTH)
        self.assertEqual(f("2026-11-09"), jd.STALE)
        self.assertEqual(f("2026-11-09", jd.DUE_14), jd.OLDER_OPEN)
        self.assertEqual(f("2026-12-09", reposted=True), jd.REPOSTED)
        self.assertEqual(f(""), jd.DATE_UNKNOWN)

    def test_labels_are_the_family_vocabulary(self):
        self.assertEqual(jd.DEADLINE_LABELS, ("Passed", "Due ≤7 days", "Due ≤14 days", "Due ≤30 days", "Open",
                                              "Rolling / no deadline"))


@unittest.skipIf(openpyxl is None, "openpyxl not installed")
class ExampleWorkbookTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.xlsx = os.path.join(cls.tmp.name, "Example_Job_Search.xlsx")
        cls.ics = os.path.join(cls.tmp.name, "deadlines.ics")
        res = run("build_workbook.py", "--dir", EXAMPLES, "--out", cls.xlsx, "--today", TODAY,
                  "--name", "Example Candidate", "--ics", cls.ics)
        if res.returncode != 0:
            raise AssertionError(res.stdout + res.stderr)
        cls.stdout = res.stdout
        cls.wb = openpyxl.load_workbook(cls.xlsx)

    @classmethod
    def tearDownClass(cls):
        cls.wb.close()
        cls.tmp.cleanup()

    def test_tabs(self):
        self.assertEqual(self.wb.sheetnames,
                         ["How to Read", "Matched Jobs", "Closing Soon", "Login Required", "Checked - Rejected"])
        self.assertEqual(self.wb.active.title, "Matched Jobs")

    def test_columns_only_added_never_renamed(self):
        for tab in ("Matched Jobs", "Login Required"):
            header = [c.value for c in self.wb[tab][1]]
            for col in V1_JOB_COLS + V1_1_COLS:
                self.assertIn(col, header, f"{tab} lost column {col!r}")
        header = [c.value for c in self.wb["Checked - Rejected"][1]]
        for col in V1_REJ_COLS + V1_1_COLS:
            self.assertIn(col, header)

    def test_every_tab_has_filter_and_frozen_header(self):
        for ws in self.wb.worksheets:
            self.assertTrue(ws.auto_filter.ref, f"{ws.title} has no AutoFilter")
            self.assertTrue(ws.freeze_panes, f"{ws.title} has no frozen header")

    def test_labels_and_fills(self):
        for tab in ("Matched Jobs", "Closing Soon", "Login Required", "Checked - Rejected"):
            ws = self.wb[tab]
            _, rows = rows_by_header(ws)
            for r in rows:
                self.assertIn(r["Deadline Status"], jd.DEADLINE_LABELS, tab)
                self.assertIn(r["Freshness"], jd.FRESHNESS_LABELS, tab)
            self.assertTrue(len(ws.conditional_formatting) > 0, f"{tab} has no conditional fills")
        _, matched = rows_by_header(self.wb["Matched Jobs"])
        seen = {r["Deadline Status"] for r in matched} | {r["Freshness"] for r in matched}
        for want in (jd.DUE_7, jd.DUE_14, jd.DUE_30, jd.OPEN, jd.ROLLING, jd.NEW_TODAY, jd.STALE, jd.OLDER_OPEN):
            self.assertIn(want, seen)

    def test_closing_soon_sorted_and_upcoming_only(self):
        _, rows = rows_by_header(self.wb["Closing Soon"])
        self.assertEqual(len(rows), 4)
        deadlines = [r["Deadline"] for r in rows]
        self.assertEqual(deadlines, sorted(deadlines))
        self.assertTrue(all(r["Deadline Status"] in jd.UPCOMING for r in rows))
        self.assertEqual(rows[0]["Days Left"], 5)

    def test_passed_deadline_moves_to_rejected(self):
        _, rows = rows_by_header(self.wb["Checked - Rejected"])
        passed = [r for r in rows if r["Deadline Status"] == jd.PASSED]
        self.assertEqual(len(passed), 1)
        self.assertTrue(passed[0]["Reason Rejected"].startswith("Closing date passed"))

    def test_dedupe_salary_and_enrichment(self):
        self.assertIn("raw 13 unique 12", self.stdout)
        _, matched = rows_by_header(self.wb["Matched Jobs"])
        by_company = {r["Company"]: r for r in matched}
        self.assertEqual(by_company["Acme Robotics"]["Fit %"], 88)  # best duplicate kept
        self.assertIn("Estimate, medium confidence", by_company["Proseware"]["Salary"])
        self.assertIn("₹", by_company["Woodgrove Bank"]["Salary"])  # UTF-8 read on every OS
        _, rej = rows_by_header(self.wb["Checked - Rejected"])
        aw = [r for r in rej if r["Company"] == "Adventure Works"][0]
        self.assertTrue(aw["Role Summary"].startswith("Java/Spring Boot"))

    def test_formulas_still_point_at_the_right_columns(self):
        ws = self.wb["Matched Jobs"]
        header = [c.value for c in ws[1]]
        col = lambda name: openpyxl.utils.get_column_letter(header.index(name) + 1)
        self.assertEqual(ws[f"{col('Avg %')}2"].value,
                         f'=IFERROR(ROUND(AVERAGE({col("Fit %")}2:{col("Chances %")}2),0),"")')
        self.assertEqual(ws[f"{col('Priority Score')}2"].value, f'=IFERROR({col("Avg %")}2+{col("Recency Bonus")}2,"")')

    def test_ics(self):
        with open(self.ics, "rb") as fh:
            raw = fh.read()
        text = raw.decode("utf-8")
        self.assertTrue(text.startswith("BEGIN:VCALENDAR\r\n") and text.endswith("END:VCALENDAR\r\n"))
        self.assertEqual(text.count("BEGIN:VEVENT"), 4)
        for line in raw.split(b"\r\n"):
            self.assertLessEqual(len(line), 75, line)
        self.assertIn("DTSTART;VALUE=DATE:20261214", text)


@unittest.skipIf(openpyxl is None, "openpyxl not installed")
class RobustnessTests(unittest.TestCase):
    def test_untrusted_text_never_becomes_a_formula(self):
        with tempfile.TemporaryDirectory() as d:
            job = {"status": "accepted", "title": "=HYPERLINK(\"http://evil.example\",\"x\")", "company": "Evil\x0bCo",
                   "link": "javascript:alert(1)", "posted_date": TODAY, "deadline": "not a date",
                   "role_summary": "x" * 40000, "fit_pct": "85%", "chances_pct": None}
            with open(os.path.join(d, "agent_bad.json"), "w", encoding="utf-8") as fh:
                json.dump({"jobs": [job, "not a record", {"note": "no title"}]}, fh)
            with open(os.path.join(d, "agent_broken.json"), "w", encoding="utf-8") as fh:
                fh.write("{not json")
            out = os.path.join(d, "out.xlsx")
            res = run("build_workbook.py", "--dir", d, "--out", out, "--today", TODAY)
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("unreadable deadline", res.stderr)
            self.assertIn("agent_broken.json", res.stderr)
            wb = openpyxl.load_workbook(out)
            header, rows = rows_by_header(wb["Matched Jobs"])
            ws = wb["Matched Jobs"]
            title_cell = ws.cell(row=2, column=header.index("Job Title") + 1)
            self.assertEqual(title_cell.data_type, "s")
            self.assertEqual(rows[0]["Company"], "EvilCo")
            self.assertIsNone(ws.cell(row=2, column=header.index("Apply Link") + 1).hyperlink)
            self.assertLessEqual(len(rows[0]["Role / Job Description"]), 32767)
            self.assertEqual(rows[0]["Fit %"], 85)
            self.assertEqual(rows[0]["Deadline"], "not a date")
            wb.close()

    def test_links_cannot_inject_calendar_lines(self):
        self.assertEqual(jd.web_url("https://example.com/jobs/1"), "https://example.com/jobs/1")
        for bad in ("https://example.com/x\r\nBEGIN:VEVENT", "https://a.example/ b", "javascript:alert(1)",
                    "file:///etc/passwd", "https://a.example/\x00"):
            self.assertEqual(jd.web_url(bad), "", repr(bad))
        with tempfile.TemporaryDirectory() as d:
            job = {"status": "accepted", "title": "Dev\r\nX-INJECTED:1", "company": "Co", "posted_date": TODAY,
                   "deadline": "2026-12-12", "link": "https://example.com/j\r\nBEGIN:VEVENT\r\nSUMMARY:spoof"}
            with open(os.path.join(d, "agent_x.json"), "w", encoding="utf-8") as fh:
                json.dump([job], fh)
            out = os.path.join(d, "d.ics")
            res = run("export_deadlines_ics.py", "--dir", d, "--out", out, "--today", TODAY)
            self.assertEqual(res.returncode, 0, res.stderr)
            with open(out, encoding="utf-8", newline="") as fh:
                ics = fh.read()
            self.assertEqual(ics.count("BEGIN:VEVENT"), 1)
            self.assertNotIn("\r\nSUMMARY:spoof", ics)
            self.assertNotIn("\r\nX-INJECTED", ics)
            self.assertNotIn("URL:", ics)

    def test_empty_dir_is_a_clear_error(self):
        with tempfile.TemporaryDirectory() as d:
            res = run("build_workbook.py", "--dir", d, "--out", os.path.join(d, "x.xlsx"))
            self.assertEqual(res.returncode, 2)
            self.assertIn("No agent_*.json files", res.stderr)


class ResumeAdviceTests(unittest.TestCase):
    """Resume advice may only reword what the CV shows, or ask about a gap. Never 'add X'."""

    def test_examples_use_only_reword_and_gap_lines(self):
        seen = set()
        for name in sorted(os.listdir(EXAMPLES)):
            if not (name.startswith("agent_") and name.endswith(".json")):
                continue
            with open(os.path.join(EXAMPLES, name), encoding="utf-8") as fh:
                records = json.load(fh)
            for r in records:
                self.assertIn(r.get("resume_changes", ""), ("", "As is", "Few changes", "Major changes"))
                for line in filter(None, (r.get("resume_change_details") or "").split("\n")):
                    kind = line.split(":", 1)[0]
                    self.assertIn(kind, ("Reword/emphasise", "Gap"), f"{name}: {line!r}")
                    seen.add(kind)
                    if kind == "Reword/emphasise":
                        self.assertIn("→", line, line)
                    else:
                        self.assertIn("?", line, f"a Gap must be a question: {line!r}")
        self.assertEqual(seen, {"Reword/emphasise", "Gap"})

    def test_brief_and_skill_forbid_invented_content(self):
        for rel in ("job-hunt-agent/SKILL.md", "job-hunt-agent/references/brief_template.md"):
            with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
                body = fh.read()
            self.assertIn("Reword/emphasise:", body, rel)
            self.assertIn("Gap:", body, rel)
            self.assertNotIn("keywords/bullets to add", body, rel)


class PackagingTests(unittest.TestCase):
    def test_plugin_manifests_match_skill(self):
        with open(os.path.join(ROOT, "job-hunt-agent", "SKILL.md"), encoding="utf-8") as fh:
            front = fh.read().split("---")[1]
        name = re.search(r"^name:\s*(\S+)", front, re.M).group(1)
        desc = re.search(r"^description:\s*(.+)$", front, re.M).group(1)
        self.assertLessEqual(len(desc), 1024)
        with open(os.path.join(ROOT, ".claude-plugin", "marketplace.json"), encoding="utf-8") as fh:
            market = json.load(fh)
        with open(os.path.join(ROOT, "job-hunt-agent", ".claude-plugin", "plugin.json"), encoding="utf-8") as fh:
            plugin = json.load(fh)
        entry = market["plugins"][0]
        self.assertEqual(entry["name"], plugin["name"])
        self.assertEqual(plugin["name"], name)
        self.assertEqual(entry["source"], "./job-hunt-agent")
        self.assertEqual(entry.get("version", plugin["version"]), plugin["version"])


if __name__ == "__main__":
    unittest.main()
