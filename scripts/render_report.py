"""Render a Markdown report to a self-contained HTML file (images inlined as data URIs).

A .md keeps the source readable and portable; this renderer produces the copy a human actually wants
to read, with the figures embedded so it works with no server and no relative-path assumptions.

    ./.venv/Scripts/python.exe scripts/render_report.py docs/report-TH.md docs/report-TH.html
"""

from __future__ import annotations

import base64
import mimetypes
import re
import sys
from pathlib import Path

import markdown

CSS = """
:root { --ink:#1c1f23; --muted:#5b6570; --line:#d7dde3; --accent:#1f4e79; --bg:#ffffff; }
* { box-sizing: border-box; }
body { margin:0 auto; max-width: 980px; padding: 40px 32px 80px; background: var(--bg); color: var(--ink);
       font-family: "Segoe UI", "Leelawadee UI", "Noto Sans Thai", "Sarabun", system-ui, sans-serif;
       font-size: 16px; line-height: 1.75; }
h1 { font-size: 30px; line-height: 1.3; margin: 0 0 8px; color: var(--accent); }
h2 { font-size: 22px; margin: 44px 0 12px; padding-bottom: 6px; border-bottom: 2px solid var(--line); color: var(--accent); }
h3 { font-size: 18px; margin: 28px 0 8px; }
p, li { color: var(--ink); }
a { color: var(--accent); }
code { background:#f2f5f8; padding: 2px 5px; border-radius: 4px; font-size: 90%;
       font-family: "Cascadia Mono", Consolas, monospace; }
pre { background:#f6f8fa; border:1px solid var(--line); border-radius:8px; padding:14px 16px; overflow-x:auto; }
pre code { background:none; padding:0; font-size: 87%; line-height:1.5; }
table { border-collapse: collapse; width: 100%; margin: 18px 0; font-size: 90%; }
th, td { border: 1px solid var(--line); padding: 7px 10px; vertical-align: top;
         overflow-wrap: anywhere; word-break: break-word; }
th { background:#eef3f8; text-align: left; font-weight: 600; }
td code, th code { overflow-wrap: anywhere; }
tr:nth-child(even) td { background:#fbfcfd; }
blockquote { margin: 18px 0; padding: 10px 16px; border-left: 4px solid var(--accent);
             background:#f4f7fa; color: var(--muted); }
img { max-width: 100%; height: auto; display:block; margin: 22px auto; border:1px solid var(--line);
      border-radius: 8px; background:#fff; }
hr { border:0; border-top:1px solid var(--line); margin: 36px 0; }
"""


def inline_images(text: str, base: Path) -> str:
    def repl(match: re.Match) -> str:
        alt, src = match.group(1), match.group(2)
        if src.startswith(("http://", "https://", "data:")):
            return match.group(0)
        path = (base / src).resolve()
        if not path.exists():
            return match.group(0)
        mime = mimetypes.guess_type(path.name)[0] or "image/png"
        payload = base64.b64encode(path.read_bytes()).decode("ascii")
        return f'<img alt="{alt}" src="data:{mime};base64,{payload}" />'

    return re.sub(r'!\[([^\]]*)\]\(([^)]+)\)', repl, text)


def render(source: Path, target: Path) -> Path:
    raw = source.read_text(encoding="utf-8")
    raw = inline_images(raw, source.parent)
    body = markdown.Markdown(extensions=["tables", "fenced_code", "sane_lists", "attr_list", "toc"]).convert(raw)
    title_match = re.search(r"<h1[^>]*>(.*?)</h1>", body, re.S)
    title = re.sub(r"<[^>]+>", "", title_match.group(1)) if title_match else source.stem
    html = (f"<!doctype html><html lang=\"th\"><head><meta charset=\"utf-8\">"
            f"<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
            f"<title>{title}</title><style>{CSS}</style></head><body>{body}</body></html>")
    target.write_text(html, encoding="utf-8")
    return target


if __name__ == "__main__":
    src = Path(sys.argv[1] if len(sys.argv) > 1 else "docs/report-TH.md")
    dst = Path(sys.argv[2] if len(sys.argv) > 2 else src.with_suffix(".html"))
    out = render(src, dst)
    print(f"wrote {out} ({out.stat().st_size/1e3:.0f} kB)")
