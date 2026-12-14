"""Build the readable HTML edition of the final report (final/SILENCE_AI_Final_Report.html).

Usage: python scripts/build_final_report.py
Converts the subset of Markdown used in final/SILENCE_AI_Final_Report.md (headings, paragraphs, lists, tables,
code blocks, images, links, bold, italic, inline code) without extra dependencies. Images are embedded as data
URIs so the HTML file is self-contained and can be opened, printed to PDF or attached on its own.
"""
from __future__ import annotations

import base64
import html
import mimetypes
import re

from silence_ai.utilities.config import ROOT

SRC = ROOT / "final" / "SILENCE_AI_Final_Report.md"
OUT = ROOT / "final" / "SILENCE_AI_Final_Report.html"


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def inline(text: str) -> str:
    codes: list[str] = []

    def keep(m):
        codes.append(f"<code>{html.escape(m.group(1))}</code>")
        return f"\x00{len(codes) - 1}\x00"

    t = re.sub(r"`([^`]+)`", keep, text)
    t = html.escape(t, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![*\w])\*(?!\s)(.+?)(?<!\s)\*(?![*\w])", r"<em>\1</em>", t)
    t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2">\1</a>', t)
    t = re.sub(r"(?<![\"=>])(https?://[^\s<)]+)", r'<a href="\1">\1</a>', t)
    return re.sub(r"\x00(\d+)\x00", lambda m: codes[int(m.group(1))], t)


def image(alt: str, rel: str) -> str:
    path = (SRC.parent / rel).resolve()
    mime = mimetypes.guess_type(path.name)[0] or "image/png"
    data = base64.b64encode(path.read_bytes()).decode()
    return (f'<figure><img src="data:{mime};base64,{data}" alt="{html.escape(alt)}">'
            f"<figcaption>{html.escape(alt)}</figcaption></figure>")


def convert(md: str) -> str:
    lines, out, i = md.splitlines(), [], 0
    while i < len(lines):
        ln = lines[i]
        if not ln.strip():
            i += 1
            continue
        if ln.startswith("```"):
            j = i + 1
            while j < len(lines) and not lines[j].startswith("```"):
                j += 1
            out.append("<pre><code>" + html.escape("\n".join(lines[i + 1:j])) + "</code></pre>")
            i = j + 1
            continue
        if m := re.match(r"(#{1,4}) (.+)", ln):
            n, txt = len(m.group(1)), m.group(2)
            out.append(f'<h{n} id="{slug(txt)}">{inline(txt)}</h{n}>')
            i += 1
            continue
        if ln.strip() == "---":
            out.append("<hr>")
            i += 1
            continue
        if m := re.match(r"!\[([^\]]*)\]\(([^)]+)\)", ln.strip()):
            out.append(image(m.group(1), m.group(2)))
            i += 1
            continue
        if ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            align = ["num" if c.endswith(":") else "" for c in rows[1]]
            head = "".join(f"<th class='{a}'>{inline(c)}</th>" for c, a in zip(rows[0], align))
            body = "".join("<tr>" + "".join(f"<td class='{a}'>{inline(c)}</td>" for c, a in zip(r, align)) + "</tr>"
                           for r in rows[2:])
            out.append(f"<div class='scroll'><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>")
            continue
        if re.match(r"(- |\d+\. )", ln):
            tag = "ol" if re.match(r"\d+\. ", ln) else "ul"
            items: list[str] = []
            while i < len(lines) and lines[i].strip():
                if re.match(r"(- |\d+\. )", lines[i]):
                    items.append(re.sub(r"^(- |\d+\. )", "", lines[i]))
                else:
                    items[-1] += " " + lines[i].strip()
                i += 1
            out.append(f"<{tag}>" + "".join(f"<li>{inline(t)}</li>" for t in items) + f"</{tag}>")
            continue
        para = []
        while i < len(lines) and lines[i].strip() and not re.match(r"(#|\||```|- |\d+\. |!\[|---$)", lines[i]):
            para.append(lines[i].strip())
            i += 1
        out.append(f"<p>{inline(' '.join(para))}</p>")
    return "\n".join(out)


CSS = """
:root{color-scheme:light;--ink:#16202b;--muted:#5d6b79;--line:#dfe3e8;--navy:#102a43;--accent:#b4441e}
*{box-sizing:border-box}
body{margin:0;background:#fff;color:var(--ink);font:16.5px/1.62 Georgia,"Iowan Old Style","Palatino Linotype",serif}
main{max-width:860px;margin:0 auto;padding:48px 24px 80px}
h1,h2,h3,h4,table,figcaption,pre,.meta{font-family:"Helvetica Neue",Arial,system-ui,sans-serif}
h1{font-size:38px;line-height:1.1;color:var(--navy);margin:0 0 8px}
h2{font-size:24px;color:var(--navy);margin:40px 0 10px;padding-top:12px;border-top:1px solid var(--line)}
h3{font-size:18px;color:var(--navy);margin:26px 0 8px}
a{color:#1f5f9e}
code{font-family:Menlo,Consolas,monospace;font-size:13.5px;background:#f1f3f6;padding:1px 4px;border-radius:3px;overflow-wrap:anywhere}
pre{background:#f5f7fa;border:1px solid var(--line);border-radius:6px;padding:12px 14px;overflow-x:auto;font-size:13px;line-height:1.5}
pre code{background:none;padding:0}
.scroll{overflow-x:auto;margin:12px 0}
table{border-collapse:collapse;width:100%;font-size:14px}
th,td{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}
th{background:#f1f3f6} .num{text-align:right;font-variant-numeric:tabular-nums}
figure{margin:20px 0} figure img{width:100%;height:auto;border:1px solid var(--line);border-radius:6px}
figcaption{font-size:13px;color:var(--muted);margin-top:4px}
hr{border:0;border-top:2px solid var(--navy);margin:28px 0}
hr+h2{border-top:0;padding-top:0}
li{margin:4px 0}
@media print{main{padding:0} h2{break-after:avoid} figure,table{break-inside:avoid} a{color:inherit}}
"""


def main() -> None:
    md = SRC.read_text()
    title = re.search(r"^# (.+)$", md, re.MULTILINE).group(1)
    page = (f'<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            f"<title>{html.escape(title)}</title>\n<style>{CSS}</style>\n</head>\n<body>\n<main>\n"
            f"{convert(md)}\n</main>\n</body>\n</html>\n")
    OUT.write_text(page)
    print(f"wrote {OUT.relative_to(ROOT)} ({len(page):,} bytes)")


if __name__ == "__main__":
    main()
