"""Render the README hero image and the social preview from the example workbook.

Maintainer tool (not part of the skill). Rebuild the example workbook first, then:

  python tools/render_previews.py --xlsx examples/Example_Job_Search.xlsx --out build/previews

and screenshot the two HTML files with a headless Chromium browser (Chrome or Edge):

  chrome --headless=new --hide-scrollbars --force-device-scale-factor=2 --window-size=1200,680 \
         --screenshot=docs/hero.png build/previews/hero.html
  chrome --headless=new --hide-scrollbars --force-device-scale-factor=1 --window-size=1280,640 \
         --screenshot=docs/social-preview.png build/previews/social.html
"""
import argparse
import html
import os

from openpyxl import load_workbook

STYLE = {  # label -> (fill, text colour); same as build_workbook.LABEL_STYLE
    "Passed": ("#D9D9D9", "#595959"), "Due ≤7 days": ("#FFC7CE", "#9C0006"),
    "Due ≤14 days": ("#F8CBAD", "#843C0C"), "Due ≤30 days": ("#FFEB9C", "#7F6000"),
    "Open": ("#C6EFCE", "#006100"), "Rolling / no deadline": ("#DDEBF7", "#1F4E78"),
    "New today": ("#C6EFCE", "#006100"), "This week": ("#E2EFDA", "#375623"),
    "This month": ("#F2F2F2", "#404040"), "Stale 30+ days (likely filled)": ("#D9D9D9", "#595959"),
    "Older, deadline open": ("#DDEBF7", "#1F4E78"), "Reposted": ("#E4DFEC", "#5B2C6F"),
    "Date unknown": ("#FFFFFF", "#7F7F7F"),
}


def scale(v):
    """Excel 3-colour scale used in the workbook: 30 red, 60 yellow, 90 green."""
    if v is None:
        return "#FFFFFF"
    stops = [(30, (0xF8, 0x69, 0x6B)), (60, (0xFF, 0xEB, 0x84)), (90, (0x63, 0xBE, 0x7B))]
    v = max(30, min(90, v))
    (a, ca), (b, cb) = (stops[0], stops[1]) if v <= 60 else (stops[1], stops[2])
    t = (v - a) / (b - a)
    rgb = [round(x + (y - x) * t) for x, y in zip(ca, cb)]
    # soften so text stays readable
    rgb = [round(c + (255 - c) * 0.35) for c in rgb]
    return "#%02X%02X%02X" % tuple(rgb)


def rows(ws):
    header = [c.value for c in ws[1]]
    for r in ws.iter_rows(min_row=2, values_only=True):
        d = dict(zip(header, r))
        fit, ch = d.get("Fit %"), d.get("Chances %")
        avg = round((fit + ch) / 2 + 1e-9) if fit is not None and ch is not None else None
        d["Priority"] = avg + (d.get("Recency Bonus") or 0) if avg is not None else None
        yield d


def e(s):
    return html.escape("" if s is None else str(s))


def label_cell(v):
    fill, col = STYLE.get(v, ("#FFFFFF", "#222"))
    return f'<td class="lab" style="background:{fill};color:{col}">{e(v)}</td>'


def num_cell(v):
    return f'<td class="num" style="background:{scale(v)}">{e(v)}</td>'


def sheet_html(matched, soon_count, cols, max_rows, title="Example_Job_Search.xlsx"):
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    head = "".join(f'<th style="width:{w}px">{e(n)}</th>' for n, w, _ in cols)
    letter_row = "".join(f"<td>{letters[i]}</td>" for i in range(len(cols)))
    body = []
    for i, d in enumerate(matched[:max_rows], start=2):
        cells = []
        for name, _, kind in cols:
            v = d.get(name)
            if kind == "label":
                cells.append(label_cell(v))
            elif kind == "num":
                cells.append(num_cell(v))
            elif kind == "date":
                cells.append(f'<td class="c">{e(v.strftime("%d %b") if v else "")}</td>')
            elif kind == "strong":
                cells.append(f'<td class="t">{e(v)}</td>')
            else:
                cells.append(f"<td>{e(v)}</td>")
        body.append(f'<tr><td class="rn">{i}</td>{"".join(cells)}</tr>')
    names = [n for n, _, _ in cols]
    ds = names.index("Deadline Status") if "Deadline Status" in names else 0
    first = matched[0].get(names[ds]) if matched else ""
    tabs = ('<span>How to Read</span><span class="on">Matched Jobs</span>'
            f'<span>Closing Soon <b class="badge">{soon_count}</b></span><span>Login Required</span>'
            '<span>Checked - Rejected</span>')
    return f"""
<div class="win">
  <div class="bar"><span class="xl">X</span>{e(title)}</div>
  <div class="fx"><span class="name">{letters[ds]}2</span><span class="fxi">fx</span>{e(first)}<span class="filt">▼ Filters on every column</span></div>
  <table class="grid">
    <colgroup><col style="width:34px">{''.join(f'<col style="width:{w}px">' for _, w, _ in cols)}</colgroup>
    <tr class="letters"><td class="rn"></td>{letter_row}</tr>
    <tr class="hdr"><td class="rn">1</td>{head}</tr>
    {''.join(body)}
  </table>
  <div class="tabs">{tabs}</div>
</div>"""


CSS = """
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:"Segoe UI",system-ui,-apple-system,Roboto,Helvetica,Arial,sans-serif;color:#1d1d1f;
  background:#F7F5F0;-webkit-font-smoothing:antialiased}
.win{background:#fff;border-radius:10px;overflow:hidden;box-shadow:0 18px 50px rgba(31,56,100,.18),0 2px 6px rgba(0,0,0,.08);
  border:1px solid #d9d6ce}
.bar{background:#1E6B44;color:#fff;font-size:14px;font-weight:600;padding:9px 14px;display:flex;align-items:center;gap:10px}
.xl{background:#fff;color:#1E6B44;font-weight:800;border-radius:3px;width:20px;height:20px;display:inline-flex;
  align-items:center;justify-content:center;font-size:13px}
.fx{font-size:12.5px;color:#444;border-bottom:1px solid #e3e3e3;padding:6px 10px;display:flex;align-items:center;gap:10px;background:#fafafa}
.fx .name{border:1px solid #d6d6d6;padding:1px 10px;background:#fff}
.fx .fxi{color:#888;font-style:italic}
.fx .filt{margin-left:auto;color:#1F3864;font-weight:600}
.grid{border-collapse:collapse;table-layout:fixed;width:100%;font-size:13px}
.grid td,.grid th{border:1px solid #e1e1e1;padding:7px 8px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;vertical-align:middle}
.letters td{background:#f1f1f1;color:#777;text-align:center;font-size:11px;padding:3px}
.hdr th{background:#1F3864;color:#fff;font-weight:700;font-size:12.5px;text-align:center;position:relative;padding-right:14px}
.hdr th::after{content:"▾";position:absolute;right:4px;bottom:3px;font-size:9px;color:#c9d3ea}
.rn{background:#f1f1f1;color:#777;text-align:center;width:34px;font-size:11px}
td.t{font-weight:600}
td.num{text-align:center;font-weight:600}
td.c{text-align:center}
td.lab{font-weight:700;text-align:center;font-size:12.5px}
.tabs{display:flex;gap:2px;background:#f1f1f1;border-top:1px solid #ddd;padding:0 8px;font-size:12.5px}
.tabs span{padding:7px 14px;color:#555}
.tabs .on{background:#fff;color:#1E6B44;font-weight:700;border-bottom:3px solid #1E6B44}
.badge{background:#C00000;color:#fff;border-radius:9px;padding:0 6px;font-size:11px;margin-left:4px}
"""

HERO_CSS = """
body{width:1200px;height:680px;padding:28px 32px}
.top{display:flex;align-items:baseline;justify-content:space-between;margin-bottom:16px}
.top h1{font-size:31px;letter-spacing:-.5px;font-weight:800}
.top h1 em{font-style:normal;color:#C0532F}
.top .sub{color:#6b6b6b;font-size:14px}
.flow{display:flex;align-items:stretch;gap:10px;margin-bottom:16px}
.card{background:#fff;border:1px solid #e2ded5;border-radius:12px;padding:12px 15px;box-shadow:0 6px 18px rgba(0,0,0,.05)}
.flow .card{flex:1}
.step{flex:none;align-self:center;color:#C0532F;font-size:26px}
.k{font-size:10.5px;letter-spacing:.08em;text-transform:uppercase;font-weight:700;margin-bottom:6px;color:#1F3864}
.cv .who{display:flex;gap:10px;align-items:center}
.av{width:34px;height:34px;border-radius:50%;background:#1F3864;color:#fff;display:flex;align-items:center;justify-content:center;font-weight:700;font-size:13px;flex:none}
.cv b{display:block;font-size:14px}.cv small{color:#666;font-size:12px}
.chips{display:flex;flex-wrap:wrap;gap:5px;margin-top:8px}
.chips i{font-style:normal;font-size:11.5px;background:#F1EEE7;border-radius:10px;padding:2px 8px;color:#444}
.ask{background:#FBEDE6;border-color:#F0CDBD;font-size:13.5px;line-height:1.4}
.ask .k{color:#C0532F}
.agents ul{list-style:none;display:grid;grid-template-columns:1fr 1fr;gap:3px 8px;font-size:12.5px}
.agents li::before{content:"●";color:#3A8A5C;margin-right:5px;font-size:9px}
.foot{margin-top:12px;display:flex;gap:8px;flex-wrap:wrap}
.foot span{font-size:12.5px;background:#fff;border:1px solid #e2ded5;border-radius:14px;padding:4px 11px;color:#333}
.foot b{color:#C0532F}
"""

SOCIAL_CSS = """
body{width:1280px;height:640px;padding:0;overflow:hidden;background:#F7F5F0}
.wrap{display:flex;height:640px}
.l{width:560px;flex:none;padding:62px 0 0 64px;display:flex;flex-direction:column}
.k{font-size:15px;letter-spacing:.12em;text-transform:uppercase;color:#C0532F;font-weight:700}
h1{font-size:68px;line-height:1.02;letter-spacing:-1.5px;margin:14px 0 18px;font-weight:800;color:#1F2A44}
.tag{font-size:27px;line-height:1.3;color:#333}
.tag b{color:#1F3864}
.pills{display:flex;flex-wrap:wrap;gap:8px;margin-top:26px}
.pills span{font-size:15px;border-radius:16px;padding:6px 13px;font-weight:600}
.url{margin-top:auto;margin-bottom:48px;font-size:18px;color:#555}
.r{flex:1;position:relative;overflow:hidden}
.r .win{position:absolute;left:10px;top:70px;width:900px;transform:rotate(-2deg);transform-origin:top left}
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--xlsx", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    wb = load_workbook(a.xlsx)
    matched = list(rows(wb["Matched Jobs"]))
    soon = wb["Closing Soon"].max_row - 1
    os.makedirs(a.out, exist_ok=True)

    hero_cols = [("Job Title", 232, "strong"), ("Company", 132, ""), ("Fit %", 58, "num"),
                 ("Chances %", 88, "num"), ("Priority", 74, "num"), ("Deadline Status", 150, "label"),
                 ("Freshness", 215, "label"), ("Salary", 160, "")]
    hero = f"""<!doctype html><html><head><meta charset="utf-8"><style>{CSS}{HERO_CSS}</style></head><body>
<div class="top"><h1>Your CV in. <em>Verified, ranked jobs</em> out.</h1>
<span class="sub">Job Hunt Agent, a Claude skill &middot; fictional example data</span></div>
<div class="flow">
 <div class="card cv"><div class="k">1 &middot; Your CV</div><div class="who"><div class="av">EC</div><div><b>Example Candidate</b>
  <small>Full-stack developer &middot; 2 yrs &middot; Mumbai</small></div></div>
  <div class="chips"><i>Node.js</i><i>React</i><i>TypeScript</i><i>PostgreSQL</i></div></div>
 <div class="step">&rarr;</div>
 <div class="card ask"><div class="k">2 &middot; You ask Claude</div>&ldquo;Find me 100 jobs that fit my CV. Remote or Mumbai,
  full-time. Flag anything closing soon.&rdquo;</div>
 <div class="step">&rarr;</div>
 <div class="card agents"><div class="k">3 &middot; Parallel search agents</div><ul>
  <li>Greenhouse</li><li>Lever &amp; Ashby</li><li>Workday</li><li>LinkedIn</li><li>Indeed &amp; YC</li>
  <li>Career pages</li></ul></div>
</div>
{sheet_html(matched, soon, hero_cols, 7)}
<div class="foot"><span><b>Every link verified</b> on the company's own page</span>
 <span><b>Closing Soon</b> tab + calendar export</span><span>Fit % &middot; Chances % &middot; resume changes</span>
 <span>Filters on every tab</span></div>
</body></html>"""

    soc_cols = [("Job Title", 215, "strong"), ("Company", 135, ""), ("Deadline Status", 150, "label"),
                ("Fit %", 62, "num"), ("Chances %", 90, "num"), ("Freshness", 190, "label")]
    pills = "".join(f'<span style="background:{STYLE[k][0]};color:{STYLE[k][1]}">{e(k)}</span>'
                    for k in ("Due ≤7 days", "Due ≤14 days", "Due ≤30 days", "Open", "New today"))
    social = f"""<!doctype html><html><head><meta charset="utf-8"><style>{CSS}{SOCIAL_CSS}</style></head><body>
<div class="wrap"><div class="l"><div class="k">Claude skill &middot; AI job search agent</div>
<h1>Job Hunt Agent</h1>
<div class="tag">Your CV &rarr; <b>100+ verified, ranked jobs</b> in an Excel workbook, with deadlines flagged.</div>
<div class="pills">{pills}</div>
<div class="url">github.com/dsumeet14/job-hunt-agent</div></div>
<div class="r">{sheet_html(matched, soon, soc_cols, 7)}</div></div></body></html>"""

    for name, doc in (("hero.html", hero), ("social.html", social)):
        with open(os.path.join(a.out, name), "w", encoding="utf-8") as fh:
            fh.write(doc)
        print("wrote", os.path.join(a.out, name))


if __name__ == "__main__":
    main()
