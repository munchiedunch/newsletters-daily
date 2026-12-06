#!/usr/bin/env python3
"""Build the CTI Daily email (email-safe HTML) for one issue.

Usage: python3 tools/build_email.py issues/<DATE> [--push-failed] > email.html

Reads <issue>/data.json (stories, storylines) and <issue>/newsletter.json:
{
  "top_line": "2-3 sentences",
  "notices": [{"level": "warn|error|info", "text": "..."}],
  "why": {"s1": "why it matters (HTML allowed; '<b>Analysis:</b>' becomes a badge)"},
  "connections": ["<b>Sourced:</b> ...", "<b>Analysis:</b> ..."],
  "markets": [{"label": "S&P 500", "figure": "7,297.07 (-1.5%)", "as_of": "close Dec 4",
               "source_name": "Reuters", "source_url": "https://..."}],
  "markets_unavailable": "reason shown if markets is empty"
}
Everything is inline-styled, table-based, single column, max-width 640px. Colours are
mid-tone so Gmail's dark-mode inversion keeps them legible; a <style> block adds proper
dark mode for clients that honour prefers-color-scheme (Apple Mail, Outlook.com).
"""
import html
import json
import sys
from pathlib import Path

SITE = "https://news.trillsquad.xyz"
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif"

# Category scheme: (label, accent, tint background, short code)
CATS = {
    "threat-intel": ("Threat intel & actors", "#c2410c", "#fff4ed", "THREAT"),
    "research": ("Research", "#4338ca", "#eef0ff", "RESEARCH"),
    "defense": ("Defense & detection", "#15803d", "#ecfdf3", "DEFENSE"),
    "cyber-finance": ("Cyber x finance", "#a16207", "#fefbe8", "FINANCE"),
}
STORYLINE_COLORS = ["#d97706", "#2563eb", "#059669", "#dc2626", "#7c3aed"]
NOTICE = {
    "error": ("#991b1b", "#fef2f2", "#fca5a5"),
    "warn": ("#92400e", "#fffbeb", "#fcd34d"),
    "info": ("#1e40af", "#eff6ff", "#93c5fd"),
}
INK, SUB, LINE, PAGE = "#0f172a", "#475569", "#e2e8f0", "#eef2f7"


def esc(s):
    return html.escape(str(s), quote=True)


def badge(text, fg, bg):
    return (f'<span style="display:inline-block;padding:2px 8px;border-radius:999px;'
            f'background:{bg};color:{fg};font-size:11px;font-weight:700;letter-spacing:.04em;'
            f'line-height:16px;white-space:nowrap;font-family:{FONT}">{text}</span>')


ANALYSIS = badge("ANALYSIS", "#6b21a8", "#f3e8ff")
SOURCED = badge("SOURCED", "#334155", "#e2e8f0")


def badgify(s):
    return (s.replace("<b>Analysis:</b>", ANALYSIS + "&nbsp;")
             .replace("<b>Sourced:</b>", SOURCED + "&nbsp;"))


def section_title(text, kicker=None):
    k = (f'<div style="font-size:11px;font-weight:700;letter-spacing:.12em;color:#64748b;'
         f'text-transform:uppercase;margin:0 0 2px;font-family:{FONT}">{esc(kicker)}</div>') if kicker else ""
    return (f'<tr><td class="pad" style="padding:28px 28px 10px">{k}'
            f'<h2 class="ink" style="margin:0;font-size:20px;line-height:26px;color:{INK};'
            f'font-family:{FONT}">{esc(text)}</h2></td></tr>')


def button(href, text, bg="#0b1f3a", fg="#ffffff"):
    return (f'<a href="{esc(href)}" style="display:inline-block;background:{bg};color:{fg};'
            f'text-decoration:none;font-weight:700;font-size:14px;padding:10px 18px;'
            f'border-radius:8px;font-family:{FONT}">{text}</a>')


def build(issue_dir, push_failed=False):
    issue = Path(issue_dir)
    d = json.loads((issue / "data.json").read_text())
    n = json.loads((issue / "newsletter.json").read_text())
    date = d["date"]
    page = f"{SITE}/issues/{date}/"
    stories = d["stories"]
    sls = d["storylines"]
    sl_color = {t["id"]: STORYLINE_COLORS[i % len(STORYLINE_COLORS)] for i, t in enumerate(sls)}

    def chips(sid):
        out = []
        for t in sls:
            if sid in t["story_ids"]:
                c = sl_color[t["id"]]
                out.append(f'<span style="display:inline-block;margin:0 6px 4px 0;padding:2px 9px;'
                           f'border:1px solid {c};border-radius:999px;color:{c};font-size:12px;'
                           f'line-height:16px">&#9679; {esc(t["name"])}</span>')
        return "".join(out)

    rows = []
    P = f'style="margin:0 0 12px;font-size:15px;line-height:24px;color:#1e293b;font-family:{FONT}"'

    # Header band
    counts = f'{len(stories)} stories &middot; {len(sls)} storylines'
    rows.append(f'''<tr><td bgcolor="#0b1f3a" style="background:#0b1f3a;padding:26px 28px 22px;border-radius:12px 12px 0 0">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>
<td style="font-family:{FONT}"><div style="font-size:12px;letter-spacing:.2em;font-weight:700;color:#7dd3fc">CYBER THREAT INTELLIGENCE</div>
<div style="font-size:30px;line-height:36px;font-weight:800;color:#ffffff;margin-top:2px">CTI Daily</div></td>
<td align="right" valign="bottom" style="font-family:{FONT};color:#cbd5e1;font-size:13px;line-height:20px">{esc(date)}<br><span style="color:#94a3b8">{counts}</span></td>
</tr></table></td></tr>''')
    # Category colour strip
    strip = "".join(f'<td height="4" bgcolor="{c[1]}" style="background:{c[1]};font-size:0;line-height:0">&nbsp;</td>'
                    for c in CATS.values())
    rows.append(f'<tr><td style="padding:0"><table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>{strip}</tr></table></td></tr>')

    # Notices
    notices = list(n.get("notices", []))
    if push_failed:
        notices.insert(0, {"level": "error", "text": "<b>Publishing failed:</b> the push to GitHub was rejected, so this issue and its connection map are not on the website yet."})
    for no in notices:
        fg, bg, bd = NOTICE.get(no.get("level", "info"), NOTICE["info"])
        rows.append(f'<tr><td class="pad" style="padding:18px 28px 0"><div style="background:{bg};border:1px solid {bd};'
                    f'border-radius:8px;padding:10px 14px;color:{fg};font-size:13px;line-height:20px;font-family:{FONT}">{no["text"]}</div></td></tr>')

    # Top line
    rows.append(section_title("Top line"))
    rows.append(f'<tr><td class="pad" style="padding:0 28px"><div style="border-left:4px solid #0ea5e9;padding:2px 0 2px 14px;'
                f'font-size:17px;line-height:27px;color:{INK};font-family:{FONT}" class="ink">{esc(n["top_line"])}</div></td></tr>')

    # Map
    if not push_failed:
        rows.append(section_title("Connection map", "Today's knowledge graph"))
        rows.append(f'''<tr><td class="pad" style="padding:0 28px"><a href="{page}"><img src="{page}map.png" width="584" alt="Connection map for {esc(date)}"
style="display:block;width:100%;max-width:584px;height:auto;border:1px solid {LINE};border-radius:10px;background:#ffffff"></a>
<div style="padding:14px 0 0">{button(page, "Open the interactive map &rarr;")}</div></td></tr>''')

    # In this issue (index)
    idx = []
    for key, (label, acc, tint, code) in CATS.items():
        for s in (x for x in stories if x["category"] == key):
            idx.append(f'<tr><td valign="top" style="padding:6px 10px 6px 0;width:78px">{badge(code, acc, tint)}</td>'
                       f'<td style="padding:6px 0;font-size:14px;line-height:20px;color:#1e293b;font-family:{FONT}">'
                       f'<b>{esc(s["id"].upper())}</b> &nbsp;{esc(s["title"])}</td></tr>')
    rows.append(section_title("In this issue"))
    rows.append(f'<tr><td class="pad" style="padding:0 28px"><table role="presentation" width="100%" cellpadding="0" cellspacing="0">{"".join(idx)}</table></td></tr>')

    # Storylines
    rows.append(section_title("Storylines", "Today's themes"))
    for t in sls:
        c = sl_color[t["id"]]
        ids = ", ".join(x.upper() for x in t["story_ids"])
        rows.append(f'''<tr><td class="pad" style="padding:0 28px 10px"><table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>
<td width="6" bgcolor="{c}" style="background:{c};border-radius:4px 0 0 4px;font-size:0">&nbsp;</td>
<td class="card" bgcolor="#f8fafc" style="background:#f8fafc;padding:12px 14px;border-radius:0 8px 8px 0;font-family:{FONT}">
<div style="font-size:15px;font-weight:700;color:{c}">{esc(t["name"])} <span style="font-weight:400;color:#64748b;font-size:12px">&nbsp;{ids}</span></div>
<div style="font-size:14px;line-height:22px;color:#334155;margin-top:2px">{esc(t["summary"])}</div></td></tr></table></td></tr>''')

    # Items by category
    rows.append(section_title("The stories"))
    for key, (label, acc, tint, code) in CATS.items():
        ss = [s for s in stories if s["category"] == key]
        rows.append(f'<tr><td class="pad" style="padding:14px 28px 8px"><table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>'
                    f'<td style="border-bottom:2px solid {acc};padding:0 0 4px;font-family:{FONT};font-size:13px;font-weight:800;'
                    f'letter-spacing:.1em;color:{acc};text-transform:uppercase">{esc(label)}</td></tr></table></td></tr>')
        if not ss:
            rows.append(f'<tr><td class="pad" style="padding:0 28px 8px"><p style="margin:0;font-size:14px;color:#64748b;font-style:italic;font-family:{FONT}">No items this issue.</p></td></tr>')
            continue
        for s in ss:
            why = badgify(n.get("why", {}).get(s["id"], ""))
            srcs = " ".join(
                f'<a href="{esc(x["url"])}" style="display:inline-block;margin:4px 6px 0 0;padding:5px 11px;border:1px solid {acc};'
                f'border-radius:6px;color:{acc};text-decoration:none;font-size:13px;font-weight:600">{esc(x["name"])} &#8599;</a>'
                for x in s["sources"])
            upd = badge("UPDATE", "#ffffff", "#dc2626") + "&nbsp;" if s.get("update") else ""
            rows.append(f'''<tr><td class="pad" style="padding:0 28px 14px"><table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border:1px solid {LINE};border-radius:10px">
<tr><td width="5" bgcolor="{acc}" style="background:{acc};border-radius:10px 0 0 10px;font-size:0">&nbsp;</td>
<td class="card2" style="padding:16px 18px;font-family:{FONT}">
<div style="margin-bottom:6px">{upd}{badge(esc(s["id"].upper()), "#ffffff", acc)}</div>
<div class="ink" style="font-size:17px;line-height:24px;font-weight:700;color:{INK};margin:0 0 8px">{esc(s["title"])}</div>
<div>{chips(s["id"])}</div>
<p {P}>{esc(s["summary"])}</p>
{f'<div style="background:{tint};border-radius:8px;padding:10px 12px;margin:0 0 10px;font-size:14px;line-height:22px;color:#1e293b"><b style="color:{acc}">Why it matters &mdash;</b> {why}</div>' if why else ''}
<div>{srcs}</div></td></tr></table></td></tr>''')

    # Connections
    rows.append(section_title("How today's stories connect"))
    for c in n.get("connections", []):
        rows.append(f'<tr><td class="pad" style="padding:0 28px 10px"><div style="font-size:14px;line-height:22px;color:#1e293b;'
                    f'border-bottom:1px dashed {LINE};padding:0 0 10px;font-family:{FONT}">{badgify(c)}</div></td></tr>')
    rows.append(f'<tr><td class="pad" style="padding:0 28px"><div style="font-size:12px;color:#64748b;font-family:{FONT}">'
                f'{SOURCED} stated in a source &nbsp; {ANALYSIS} editor inference</div></td></tr>')

    # Markets
    rows.append(section_title("Markets brief", "Previous session"))
    mk = n.get("markets", [])
    if mk:
        tr = "".join(
            f'<tr><td style="padding:9px 8px 9px 0;border-bottom:1px solid {LINE};font-size:14px;font-weight:700;color:{INK}">{esc(m["label"])}</td>'
            f'<td style="padding:9px 8px;border-bottom:1px solid {LINE};font-size:14px;color:#1e293b">{esc(m["figure"])}'
            f'<div style="font-size:12px;color:#64748b">{esc(m["as_of"])}</div></td>'
            f'<td align="right" style="padding:9px 0;border-bottom:1px solid {LINE};font-size:12px"><a href="{esc(m["source_url"])}" style="color:#2563eb">{esc(m["source_name"])}</a></td></tr>'
            for m in mk)
        rows.append(f'<tr><td class="pad" style="padding:0 28px"><table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="font-family:{FONT}">{tr}</table></td></tr>')
    else:
        rows.append(f'<tr><td class="pad" style="padding:0 28px"><p style="margin:0;font-size:14px;color:#64748b;font-style:italic;font-family:{FONT}">'
                    f'Not available this issue. {esc(n.get("markets_unavailable", ""))}</p></td></tr>')

    # Footer
    rows.append(f'''<tr><td style="padding:28px 0 0"></td></tr>
<tr><td bgcolor="#0b1f3a" style="background:#0b1f3a;padding:20px 28px;border-radius:0 0 12px 12px;font-family:{FONT};font-size:13px;line-height:20px;color:#cbd5e1">
<a href="{SITE}/" style="color:#7dd3fc;font-weight:700;text-decoration:none">Archive of all issues</a>{"" if push_failed else f' &nbsp;&middot;&nbsp; <a href="{page}" style="color:#7dd3fc;text-decoration:none">This issue online</a>'}<br>
<span style="color:#94a3b8">Markets content is informational, not investment advice.</span></td></tr>''')

    body = "\n".join(rows)
    return f'''<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light dark"><meta name="supported-color-schemes" content="light dark">
<style>
@media (prefers-color-scheme: dark) {{
  .bg {{ background:#020617 !important; }} .wrap {{ background:#0f172a !important; }}
  .ink {{ color:#f1f5f9 !important; }} .card {{ background:#1e293b !important; }}
  .card2 {{ background:#0f172a !important; }} p {{ color:#cbd5e1 !important; }}
}}
@media (max-width:620px) {{ .pad {{ padding-left:16px !important; padding-right:16px !important; }} }}
</style></head>
<body style="margin:0;padding:0;background:{PAGE}">
<table role="presentation" class="bg" width="100%" cellpadding="0" cellspacing="0" bgcolor="{PAGE}" style="background:{PAGE}"><tr><td align="center" style="padding:16px 8px">
<table role="presentation" class="wrap" width="100%" cellpadding="0" cellspacing="0" bgcolor="#ffffff" style="max-width:640px;background:#ffffff;border-radius:12px">
{body}
</table></td></tr></table></body></html>'''


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    sys.stdout.write(build(args[0], push_failed="--push-failed" in sys.argv))
