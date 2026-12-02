#!/usr/bin/env python3
"""Compile SongketMail Operations Handbook into printer-friendly PDF & EPUB 3.0.

Sources:
  - docs/how-to/OPERATIONS-RUNBOOK.md
  - docs/how-to/dovecot-keycloak-sso.md
  - docs/ansible-playbook-map.md

Outputs (in docs/dist/):
  - SongketMail-Operations-Handbook.pdf  (A4 portrait, pure-white print-safe, WeasyPrint)
  - SongketMail-Operations-Handbook.epub (EPUB 3.0 ebook with embedded vector SVGs)
"""

from __future__ import annotations

import datetime
import html
import os
import re
import tempfile
import textwrap
import uuid
import zipfile
from pathlib import Path

import weasyprint
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import BashLexer, JsonLexer, TextLexer, YamlLexer, get_lexer_by_name

REPO_ROOT = Path(__file__).resolve().parent.parent
DIST_DIR = REPO_ROOT / "docs" / "dist"
PDF_OUT = DIST_DIR / "SongketMail-Operations-Handbook.pdf"
EPUB_OUT = DIST_DIR / "SongketMail-Operations-Handbook.epub"

CHAPTER_SOURCES = [
    ("part1", "Part I — Day-0 to Day-2 Operations Runbook", REPO_ROOT / "docs/how-to/OPERATIONS-RUNBOOK.md"),
    ("part2", "Part II — Dovecot & Roundcube Keycloak 26 SSO Guide", REPO_ROOT / "docs/how-to/dovecot-keycloak-sso.md"),
    ("part3", "Part III — Ansible Playbook & SemaphoreUI Matrix", REPO_ROOT / "docs/ansible-playbook-map.md"),
]


def strip_frontmatter_and_footer(text: str) -> str:
    """Remove YAML OKF frontmatter, Jekyll raw/endraw wrappers, and trailing DSOM footer."""
    text = re.sub(r"\A---\s*\n.*?\n---\s*\n", "", text, flags=re.S)
    text = re.sub(r"^\{\%\s*(?:raw|endraw)\s*\%\}\s*$", "", text, flags=re.M)
    text = re.sub(r"\n---\s*\n\*Deep State of Mind.*\Z", "", text, flags=re.S)
    # Remove top H1 title (rendered cleanly by chapter banner)
    text = re.sub(r"\A\s*#\s+[^\n]+\n+", "", text)
    return text.strip()


def strip_emojis(s: str) -> str:
    """Strip decorative emoji prefixes for clean monochrome/print typography."""
    return re.sub(
        r"[\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F]+\s*",
        "",
        s,
    ).strip()


def inline_md(s: str) -> str:
    """Convert inline markdown (code, bold, italic, links) to safe XHTML."""
    tokens: list[str] = []

    def stash(fragment: str) -> str:
        idx = len(tokens)
        tokens.append(fragment)
        return f"\x00TOK{idx}\x00"

    # Inline code spans first
    def repl_code(m: re.Match[str]) -> str:
        return stash(f"<code>{html.escape(m.group(1))}</code>")

    s = re.sub(r"`([^`]+)`", repl_code, s)

    # Markdown links [label](url) -> keep readable label (avoid file:// or broken relative links in PDF/EPUB)
    def repl_link(m: re.Match[str]) -> str:
        label = m.group(1)
        url = m.group(2)
        if url.startswith(("http://", "https://")):
            return stash(f'<a href="{html.escape(url, quote=True)}">{inline_md(label)}</a>')
        return stash(f"<strong>{inline_md(label)}</strong>")

    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", repl_link, s)

    # Escape remaining raw HTML characters
    s = html.escape(s)

    # Bold & italic
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", s)

    # Restore stashed tokens
    for idx, frag in enumerate(tokens):
        s = s.replace(f"\x00TOK{idx}\x00", frag)
    return s


def render_code_block(code: str, lang: str) -> str:
    """Syntax-highlight code using Pygments tango light palette."""
    lang_clean = (lang or "").strip().lower()
    if lang_clean in ("bash", "sh", "shell"):
        lexer = BashLexer()
    elif lang_clean in ("yaml", "yml"):
        lexer = YamlLexer()
    elif lang_clean == "json":
        lexer = JsonLexer()
    else:
        try:
            lexer = get_lexer_by_name(lang_clean) if lang_clean else TextLexer()
        except Exception:
            lexer = TextLexer()

    formatter = HtmlFormatter(nowrap=True, style="tango")
    highlighted = highlight(textwrap.dedent(code).rstrip("\n"), lexer, formatter)
    badge = f'<div class="code-lang">{html.escape(lang_clean.upper())}</div>' if lang_clean else ""
    return f'<div class="code-box">{badge}<pre><code>{highlighted}</code></pre></div>'


def compute_col_widths(headers: list[str], rows: list[list[str]]) -> list[int]:
    """Compute proportional integer percentage widths summing to 100 for fixed tables."""
    ncols = len(headers)
    if ncols <= 1:
        return [100]
    scores = []
    for c in range(ncols):
        h_len = len(re.sub(r"[`*\[\]()]", "", headers[c]))
        cell_lens = [len(re.sub(r"[`*\[\]()]", "", r[c])) if c < len(r) else 0 for r in rows]
        avg_len = (sum(cell_lens) / max(len(cell_lens), 1)) if cell_lens else h_len
        score = max(min(max(h_len, avg_len * 0.85), 55), 8)
        scores.append(score)
    total = sum(scores)
    raw = [max(11, int(round(100 * sc / total))) for sc in scores]
    diff = 100 - sum(raw)
    # Adjust widest column to hit exactly 100%
    widest = max(range(ncols), key=lambda i: raw[i])
    raw[widest] += diff
    return raw


def render_table(lines: list[str]) -> str:
    """Render a GFM pipe table with explicit <colgroup> fixed widths."""
    def split_row(row: str) -> list[str]:
        row = row.strip().strip("|")
        # Split on unescaped pipes
        parts = re.split(r"(?<!\\)\|", row)
        return [p.replace(r"\|", "|").strip() for p in parts]

    headers = split_row(lines[0])
    body_rows = [split_row(ln) for ln in lines[2:] if ln.strip()]
    widths = compute_col_widths(headers, body_rows)

    colgroup = "<colgroup>" + "".join(f'<col style="width: {w}%;"/>' for w in widths) + "</colgroup>"
    thead = (
        "<thead><tr>"
        + "".join(f"<th>{inline_md(strip_emojis(h))}</th>" for h in headers)
        + "</tr></thead>"
    )
    tbody_rows = []
    for row in body_rows:
        cells = []
        for idx in range(len(headers)):
            val = row[idx] if idx < len(row) else ""
            val = val.replace("<br>", " · ")
            cells.append(f"<td>{inline_md(strip_emojis(val))}</td>")
        tbody_rows.append("<tr>" + "".join(cells) + "</tr>")
    tbody = "<tbody>" + "".join(tbody_rows) + "</tbody>"
    return f"<table>{colgroup}{thead}{tbody}</table>"


def md_to_xhtml(md_text: str, part_id: str, toc_entries: list[tuple[str, str, int]], img_prefix: str = "") -> str:
    """Convert cleaned Markdown into print-safe XHTML, replacing Mermaid blocks with standalone vector SVGs."""
    lines = md_text.splitlines()
    out: list[str] = []
    i = 0
    n = len(lines)
    sec_counter = 0

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped or stripped == "---":
            i += 1
            continue

        # Fenced code block (including mermaid replacement)
        m_fence = re.match(r"^```([a-zA-Z0-9_-]*)\s*$", stripped)
        if m_fence:
            lang = m_fence.group(1).lower()
            i += 1
            buf: list[str] = []
            while i < n and not lines[i].strip().startswith("```"):
                buf.append(lines[i])
                i += 1
            i += 1  # consume closing fence
            code_body = "\n".join(buf)
            if lang == "mermaid":
                if "sequenceDiagram" in code_body:
                    svg_file = f"{img_prefix}songketmail-sso-auth-flow.svg"
                    caption = "Figure 2: End-to-End OIDC / XOAUTH2 SSO Sequence (Keycloak 26 + Dovecot 2.3 + Roundcube 1.6)"
                else:
                    svg_file = f"{img_prefix}songketmail-fabric-topology.svg"
                    caption = "Figure 1: SongketMail 14-Service Sovereign Fabric Topology (Ops Control Plane + Mail Data Plane)"
                out.append(
                    f'<figure class="diagram-frame">'
                    f'<img src="{svg_file}" class="diagram-img" alt="{html.escape(caption)}"/>'
                    f'<figcaption>{html.escape(caption)}</figcaption>'
                    f"</figure>"
                )
            else:
                out.append(render_code_block(code_body, lang))
            continue

        # Headings (H2 / H3)
        m_head = re.match(r"^(#{2,4})\s+(.+)$", stripped)
        if m_head:
            level = len(m_head.group(1))
            title = strip_emojis(m_head.group(2).strip())
            sec_counter += 1
            anchor = f"{part_id}-s{sec_counter}"
            if level == 2:
                toc_entries.append((anchor, title, 2))
            out.append(f'<h{level} id="{anchor}">{inline_md(title)}</h{level}>')
            i += 1
            continue

        # Blockquote -> styled printer-friendly callout
        if stripped.startswith(">"):
            q_lines: list[str] = []
            while i < n and lines[i].strip().startswith(">"):
                q_lines.append(lines[i].strip().lstrip(">").strip())
                i += 1
            joined = " ".join(q_lines)
            cls = "callout-warn" if any(k in joined.lower() for k in ("never", "governance", "protected", "critical")) else "callout-note"
            out.append(f'<div class="{cls}"><p>{inline_md(strip_emojis(joined))}</p></div>')
            continue

        # GFM Table
        if "|" in stripped and i + 1 < n and re.match(r"^\s*\|?\s*:?-{2,}:?\s*\|", lines[i + 1]):
            t_lines = [lines[i], lines[i + 1]]
            i += 2
            while i < n and "|" in lines[i] and lines[i].strip():
                t_lines.append(lines[i])
                i += 1
            out.append(render_table(t_lines))
            continue

        # Unordered list
        if re.match(r"^[-*]\s+", stripped):
            items: list[str] = []
            while i < n and re.match(r"^\s*[-*]\s+", lines[i]):
                item_txt = re.sub(r"^\s*[-*]\s+", "", lines[i]).strip()
                i += 1
                # Collect indented sub-items or continuation lines
                sub_items: list[str] = []
                while i < n and lines[i].startswith(("  ", "\t")) and lines[i].strip():
                    sub_strip = lines[i].strip()
                    if re.match(r"^(?:[-*]|\d+\.)\s+", sub_strip):
                        sub_items.append(re.sub(r"^(?:[-*]|\d+\.)\s+", "", sub_strip))
                    else:
                        item_txt += " " + sub_strip
                    i += 1
                li_html = inline_md(strip_emojis(item_txt))
                if sub_items:
                    li_html += "<ul>" + "".join(f"<li>{inline_md(strip_emojis(si))}</li>" for si in sub_items) + "</ul>"
                items.append(f"<li>{li_html}</li>")
            out.append("<ul>" + "".join(items) + "</ul>")
            continue

        # Ordered list (preserving start number across interrupted code blocks)
        m_ol = re.match(r"^(\d+)\.\s+", stripped)
        if m_ol:
            start_num = int(m_ol.group(1))
            items = []
            while i < n and re.match(r"^\s*\d+\.\s+", lines[i]):
                item_txt = re.sub(r"^\s*\d+\.\s+", "", lines[i]).strip()
                i += 1
                while i < n and lines[i].startswith(("  ", "\t")) and lines[i].strip() and not re.match(r"^\s*\d+\.\s+", lines[i]):
                    if lines[i].strip().startswith("```"):
                        break
                    item_txt += " " + lines[i].strip()
                    i += 1
                items.append(f"<li>{inline_md(strip_emojis(item_txt))}</li>")
            ol_tag = f'<ol start="{start_num}" style="counter-reset: list-item {start_num - 1};">' if start_num > 1 else "<ol>"
            out.append(ol_tag + "".join(items) + "</ol>")
            continue

        # Paragraph
        p_lines = [stripped]
        i += 1
        while i < n:
            nxt = lines[i].strip()
            if (
                not nxt
                or nxt == "---"
                or nxt.startswith(("#", ">", "```"))
                or re.match(r"^[-*]\s+", nxt)
                or re.match(r"^\d+\.\s+", nxt)
                or ("|" in nxt and i + 1 < n and re.match(r"^\s*\|?\s*:?-{2,}:?\s*\|", lines[i + 1]))
            ):
                break
            p_lines.append(nxt)
            i += 1
        out.append(f"<p>{inline_md(strip_emojis(' '.join(p_lines)))}</p>")

    return "\n".join(out)


def get_css() -> str:
    pyg_css = HtmlFormatter(style="tango").get_style_defs(".code-box")
    return f"""
@page {{
  size: A4 portrait;
  margin: 13mm 13mm 14mm 13mm;
  background: #ffffff;
  @top-left {{
    content: "SONGKETMAIL OPERATIONS HANDBOOK (DAY-0 TO DAY-2)";
    font-family: "DejaVu Sans", Arial, sans-serif;
    font-size: 6.8pt;
    font-weight: 700;
    color: #475569;
    letter-spacing: 0.3px;
  }}
  @top-right {{
    content: "SOVEREIGN EDITION · GNU GPL v3.0";
    font-family: "DejaVu Sans", Arial, sans-serif;
    font-size: 6.8pt;
    font-weight: 700;
    color: #1e3a8a;
    letter-spacing: 0.3px;
  }}
  @bottom-left {{
    content: "Compile by: Harisfazillah Jamel";
    font-family: "DejaVu Sans", Arial, sans-serif;
    font-size: 7pt;
    color: #475569;
  }}
  @bottom-right {{
    content: "Page " counter(page) " of " counter(pages);
    font-family: "DejaVu Sans", Arial, sans-serif;
    font-size: 7pt;
    font-weight: 600;
    color: #475569;
  }}
}}

@page :first {{
  @top-left {{ content: none; }}
  @top-right {{ content: none; }}
  @bottom-left {{ content: none; }}
  @bottom-right {{ content: none; }}
}}

*, *::before, *::after {{ box-sizing: border-box; }}

html, body {{
  background: #ffffff;
  color: #0f172a;
  font-family: "DejaVu Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
  font-size: 8.6pt;
  line-height: 1.42;
  margin: 0;
  padding: 0;
}}

/* Cover Page (Pure White Print-Safe) */
.cover {{
  border: 1.5px solid #cbd5e1;
  border-top: 6px solid #1e3a8a;
  border-radius: 6px;
  padding: 24px 26px;
  background: #ffffff;
  page-break-after: always;
}}
.cover-kicker {{
  font-size: 8.5pt;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 1.2px;
  color: #047857;
  margin-bottom: 10px;
}}
.cover-title {{
  font-size: 22pt;
  font-weight: 800;
  color: #1e3a8a;
  line-height: 1.18;
  margin: 0 0 10px 0;
  break-before: avoid;
}}
.cover-subtitle {{
  font-size: 11pt;
  color: #334155;
  margin: 0 0 18px 0;
  line-height: 1.45;
}}
.badge-row {{
  margin: 0 0 20px 0;
}}
.badge {{
  display: inline-block;
  font-size: 7.4pt;
  font-weight: 700;
  padding: 3px 8px;
  border-radius: 3px;
  margin-right: 6px;
  margin-bottom: 4px;
  background: #f8fafc;
  border: 1px solid #cbd5e1;
  color: #1e3a8a;
}}
.badge-green {{ border-color: #86efac; color: #065f46; background: #f0fdf4; }}
.badge-purple {{ border-color: #c4b5fd; color: #5b21b6; background: #f5f3ff; }}
.meta-card {{
  border: 1px solid #cbd5e1;
  border-left: 4px solid #0284c7;
  background: #f8fafc;
  padding: 12px 14px;
  border-radius: 4px;
  margin: 14px 0 18px 0;
}}
.meta-card table {{
  margin: 0;
  border: none;
  font-size: 8pt;
}}
.meta-card td {{
  border: none;
  border-bottom: 1px solid #e2e8f0;
  padding: 4px 6px;
  background: transparent !important;
}}
.meta-card tr:last-child td {{ border-bottom: none; }}
.cover-footer {{
  margin-top: 22px;
  padding-top: 10px;
  border-top: 1px solid #cbd5e1;
  font-size: 8.2pt;
  color: #475569;
}}

/* Table of Contents */
.toc-box {{
  border: 1px solid #cbd5e1;
  border-left: 4px solid #1e3a8a;
  background: #f8fafc;
  padding: 12px 16px;
  border-radius: 4px;
  margin-bottom: 14px;
  page-break-after: always;
}}
.toc-box h2 {{
  margin-top: 0;
  border-bottom: 1px solid #cbd5e1;
  padding-bottom: 5px;
}}
.toc-list {{ list-style: none; padding-left: 0; margin: 6px 0 0 0; }}
.toc-part {{ font-weight: 700; color: #1e3a8a; margin-top: 7px; font-size: 8.8pt; }}
.toc-sec {{ padding-left: 14px; margin: 2px 0; font-size: 8pt; }}
.toc-list a {{ color: #0f172a; text-decoration: none; }}

/* Chapter Banners */
.chapter-break {{ page-break-before: always; }}
.chapter-banner {{
  border: 1px solid #bfdbfe;
  border-left: 5px solid #2563eb;
  background: #eff6ff;
  padding: 8px 12px;
  border-radius: 4px;
  margin: 0 0 10px 0;
  break-after: avoid;
}}
.chapter-banner h1 {{
  margin: 0;
  font-size: 13.5pt;
  font-weight: 800;
  color: #1e3a8a;
  line-height: 1.25;
}}

/* Headings */
h2 {{
  color: #047857;
  font-size: 10.8pt;
  font-weight: 700;
  margin: 13px 0 6px 0;
  padding-bottom: 3px;
  border-bottom: 1px solid #d1fae5;
  break-after: avoid;
}}
h3 {{
  color: #6d28d9;
  font-size: 9.4pt;
  font-weight: 700;
  margin: 9px 0 4px 0;
  break-after: avoid;
}}
h4 {{
  color: #334155;
  font-size: 8.8pt;
  font-weight: 700;
  margin: 7px 0 3px 0;
  break-after: avoid;
}}

p {{ margin: 0 0 6px 0; }}
ul, ol {{ margin: 0 0 7px 0; padding-left: 18px; }}
li {{ margin-bottom: 3px; }}
a {{ color: #1d4ed8; text-decoration: none; }}

/* Inline code */
code {{
  font-family: "DejaVu Sans Mono", "Courier New", monospace;
  font-size: 7.5pt;
  background: #f8fafc;
  color: #0f172a;
  border: 1px solid #e2e8f0;
  border-radius: 2px;
  padding: 0.5px 3px;
  word-break: break-word;
}}

/* Light-Mode Print-Safe Code Blocks */
.code-box {{
  position: relative;
  background: #f8fafc;
  border: 1px solid #cbd5e1;
  border-left: 4px solid #0284c7;
  border-radius: 4px;
  padding: 7px 10px;
  margin: 6px 0 9px 0;
  page-break-inside: avoid;
}}
.code-lang {{
  font-size: 6.4pt;
  font-weight: 700;
  color: #0369a1;
  letter-spacing: 0.5px;
  margin-bottom: 3px;
}}
.code-box pre {{
  margin: 0;
  padding: 0;
  white-space: pre-wrap;
  word-wrap: break-word;
  overflow-wrap: break-word;
  font-family: "DejaVu Sans Mono", "Courier New", monospace;
  font-size: 7.2pt;
  line-height: 1.38;
  color: #0f172a;
}}
.code-box pre code {{
  background: transparent;
  border: none;
  padding: 0;
  font-size: 7.2pt;
}}

/* Callouts */
.callout-note {{
  background: #f0f9ff;
  border: 1px solid #bae6fd;
  border-left: 4px solid #0284c7;
  border-radius: 4px;
  padding: 7px 11px;
  margin: 6px 0 9px 0;
  page-break-inside: avoid;
}}
.callout-warn {{
  background: #fffbeb;
  border: 1px solid #fde68a;
  border-left: 4px solid #d97706;
  border-radius: 4px;
  padding: 7px 11px;
  margin: 6px 0 9px 0;
  page-break-inside: avoid;
}}
.callout-note p, .callout-warn p {{ margin: 0; font-size: 8.1pt; }}

/* Fixed-Layout Print-Safe Tables (Rule 11.24) */
table {{
  width: 100% !important;
  min-width: 100% !important;
  table-layout: fixed;
  border-collapse: collapse;
  font-size: 7.1pt;
  border: 1px solid #cbd5e1;
  margin: 6px 0 10px 0;
}}
thead {{ display: table-header-group; }}
tr {{ page-break-inside: avoid; }}
th {{
  background: #f8fafc;
  color: #0f172a;
  font-weight: 700;
  text-align: left;
  padding: 4px 5px;
  border: 1px solid #cbd5e1;
  word-wrap: break-word;
  overflow-wrap: break-word;
  word-break: normal;
  line-height: 1.32;
}}
td {{
  padding: 4px 5px;
  border: 1px solid #e2e8f0;
  color: #1e293b;
  vertical-align: top;
  word-wrap: break-word;
  overflow-wrap: break-word;
  word-break: break-word;
  line-height: 1.34;
}}
tbody tr:nth-child(even) {{ background-color: #fcfcfd; }}
td code, th code {{ font-size: 6.7pt; padding: 0 2px; }}

/* Standalone Vector SVG Framing */
.diagram-frame {{
  width: 100%;
  margin: 8px 0 10px 0;
  padding: 6px;
  border: 1px solid #cbd5e1;
  border-radius: 4px;
  background: #ffffff;
  text-align: center;
  page-break-inside: avoid;
}}
.diagram-img {{
  width: 100%;
  height: auto;
  display: block;
  margin: 0 auto;
}}
.diagram-frame figcaption {{
  font-size: 7.4pt;
  font-weight: 600;
  color: #475569;
  margin-top: 5px;
}}

.footer-sig {{
  margin-top: 14px;
  border-top: 1px solid #cbd5e1;
  padding-top: 6px;
  font-size: 7.6pt;
  color: #475569;
  text-align: right;
}}

{pyg_css}
"""


def build_document_body(img_prefix: str = "") -> tuple[str, list[tuple[str, str, int]]]:
    toc_entries: list[tuple[str, str, int]] = []
    chapters_html: list[str] = []

    for idx, (part_id, part_title, path) in enumerate(CHAPTER_SOURCES):
        raw = path.read_text(encoding="utf-8")
        cleaned = strip_frontmatter_and_footer(raw)
        toc_entries.append((part_id, part_title, 1))
        body_xhtml = md_to_xhtml(cleaned, part_id, toc_entries, img_prefix=img_prefix)
        break_cls = " chapter-break" if idx > 0 else ""
        chapters_html.append(
            f'<section id="{part_id}" class="chapter{break_cls}">'
            f'<div class="chapter-banner"><h1>{html.escape(part_title)}</h1></div>'
            f"{body_xhtml}"
            f"</section>"
        )

    return "\n".join(chapters_html), toc_entries


def build_cover_and_toc(toc_entries: list[tuple[str, str, int]]) -> str:
    today = datetime.date.today().isoformat()
    cover = f"""
<section class="cover">
  <div class="cover-kicker">Sovereign Email Infrastructure · Operations Manual</div>
  <h1 class="cover-title">SongketMail Comprehensive Operations Handbook</h1>
  <p class="cover-subtitle">Day-0 Deployment, Day-2 Lifecycle Management, SemaphoreUI &amp; ARA GitOps Orchestration, PostgreSQL-Backed Keycloak 26 SSO, Backup/DR Proof Drills, and Incident Troubleshooting for Rootless Podman 5+ Quadlets.</p>
  <div class="badge-row">
    <span class="badge">14-Service Rootless Fabric</span>
    <span class="badge badge-green">9 Mail Pods + 5 Ops Quadlets</span>
    <span class="badge badge-purple">Keycloak 26 · Dovecot 2.3 · Roundcube 1.6</span>
    <span class="badge">SemaphoreUI + ARA + Gitea</span>
  </div>
  <div class="meta-card">
    <table>
      <colgroup><col style="width: 32%;"/><col style="width: 68%;"/></colgroup>
      <tbody>
        <tr><td><strong>Document Edition</strong></td><td>Single-Node Sovereign Production Baseline (2026-12-02)</td></tr>
        <tr><td><strong>Compiled By</strong></td><td>Harisfazillah Jamel</td></tr>
        <tr><td><strong>Container Runtime</strong></td><td>Rootless Podman 5+ with User Systemd Quadlets (<code>Linger=yes</code>)</td></tr>
        <tr><td><strong>Orchestration &amp; Audit</strong></td><td>Ansible (FQCN), Sovereign Gitea, SemaphoreUI (9 Templates), ARA</td></tr>
        <tr><td><strong>Identity &amp; Storage</strong></td><td>PostgreSQL 16 (<code>mail</code> + <code>keycloak</code> + Ops), Keycloak 26, RustFS S3, Smallstep ACMEv2</td></tr>
        <tr><td><strong>RPO / RTO Gate</strong></td><td>Verified &lt; 15 minutes (8 seconds live canary restore drill)</td></tr>
        <tr><td><strong>Licence &amp; Language</strong></td><td>GNU General Public License v3.0 · UK English · Pure-White Print Edition</td></tr>
      </tbody>
    </table>
  </div>
  <div class="callout-note">
    <p><strong>Scope of This Handbook:</strong> Consolidates the Day-0 to Day-2 Operations Runbook (Part I), PostgreSQL-Backed Keycloak 26 + Dovecot 2.3 + Roundcube 1.6 SSO Integration Guide (Part II), and the complete Ansible Playbook &amp; SemaphoreUI Template Matrix (Part III) into a single offline-readable, printer-friendly reference.</p>
  </div>
  <div class="cover-footer">
    Compile by: Harisfazillah Jamel · Compiled on {today} · SongketMail Sovereign Email Fabric
  </div>
</section>
"""
    toc_items = []
    for anchor, label, lvl in toc_entries:
        cls = "toc-part" if lvl == 1 else "toc-sec"
        toc_items.append(f'<li class="{cls}"><a href="#{anchor}">{inline_md(label)}</a></li>')

    toc = f"""
<nav class="toc-box" id="toc">
  <h2>Table of Contents</h2>
  <ul class="toc-list">
    {''.join(toc_items)}
  </ul>
</nav>
"""
    return cover + toc


def build_pdf(css: str) -> None:
    chapters_xhtml, toc_entries = build_document_body(img_prefix="")
    cover_toc = build_cover_and_toc(toc_entries)
    full_html = f"""<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" lang="en-GB">
<head>
  <meta charset="utf-8"/>
  <title>SongketMail Comprehensive Operations Handbook</title>
  <style>{css}</style>
</head>
<body>
{cover_toc}
{chapters_xhtml}
<div class="footer-sig">Compile by: Harisfazillah Jamel · SongketMail Operations Handbook · GNU General Public License v3.0</div>
</body>
</html>
"""
    with tempfile.NamedTemporaryFile("w", suffix=".html", dir=DIST_DIR, delete=False, encoding="utf-8") as tmp:
        tmp.write(full_html)
        tmp_path = Path(tmp.name)
    try:
        weasyprint.HTML(filename=str(tmp_path), base_url=str(DIST_DIR)).write_pdf(str(PDF_OUT))
    finally:
        tmp_path.unlink(missing_ok=True)


def build_epub(css: str) -> None:
    """Package a standards-compliant EPUB 3.0 archive with embedded vector SVGs."""
    chapters_xhtml, toc_entries = build_document_body(img_prefix="images/")
    cover_toc = build_cover_and_toc(toc_entries)
    book_uuid = f"urn:uuid:{uuid.uuid5(uuid.NAMESPACE_URL, 'https://github.com/SongketMail/songketmail/operations-handbook')}"
    modified_iso = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    content_xhtml = f"""<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="en-GB" lang="en-GB">
<head>
  <meta charset="utf-8"/>
  <title>SongketMail Comprehensive Operations Handbook</title>
  <link rel="stylesheet" type="text/css" href="style.css"/>
</head>
<body>
{cover_toc}
{chapters_xhtml}
<div class="footer-sig">Compile by: Harisfazillah Jamel · SongketMail Operations Handbook · GNU General Public License v3.0</div>
</body>
</html>
"""

    nav_links = "\n".join(
        f'        <li><a href="handbook.xhtml#{anchor}">{html.escape(label.replace("`", ""))}</a></li>'
        for anchor, label, lvl in toc_entries
        if lvl == 1
    )
    nav_xhtml = f"""<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="en-GB" lang="en-GB">
<head>
  <meta charset="utf-8"/>
  <title>Table of Contents</title>
  <link rel="stylesheet" type="text/css" href="style.css"/>
</head>
<body>
  <nav epub:type="toc" id="toc">
    <h1>Contents</h1>
    <ol>
{nav_links}
    </ol>
  </nav>
</body>
</html>
"""

    container_xml = """<?xml version="1.0" encoding="utf-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
  <rootfiles>
    <rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/>
  </rootfiles>
</container>
"""

    content_opf = f"""<?xml version="1.0" encoding="utf-8"?>
<package xmlns="http://www.idpf.org/2007/opf" unique-identifier="bookid" version="3.0" xml:lang="en-GB">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
    <dc:identifier id="bookid">{book_uuid}</dc:identifier>
    <dc:title>SongketMail Comprehensive Operations Handbook</dc:title>
    <dc:creator>Harisfazillah Jamel</dc:creator>
    <dc:language>en-GB</dc:language>
    <dc:rights>GNU General Public License v3.0</dc:rights>
    <meta property="dcterms:modified">{modified_iso}</meta>
  </metadata>
  <manifest>
    <item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>
    <item id="handbook" href="handbook.xhtml" media-type="application/xhtml+xml"/>
    <item id="css" href="style.css" media-type="text/css"/>
    <item id="svg-topology" href="images/songketmail-fabric-topology.svg" media-type="image/svg+xml"/>
    <item id="svg-sso" href="images/songketmail-sso-auth-flow.svg" media-type="image/svg+xml"/>
  </manifest>
  <spine>
    <itemref idref="handbook"/>
  </spine>
</package>
"""

    with zipfile.ZipFile(EPUB_OUT, "w") as zf:
        # EPUB spec mandates 'mimetype' as first entry, stored uncompressed
        zf.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        zf.writestr("META-INF/container.xml", container_xml, compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("OEBPS/content.opf", content_opf, compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("OEBPS/nav.xhtml", nav_xhtml, compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("OEBPS/handbook.xhtml", content_xhtml, compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("OEBPS/style.css", css, compress_type=zipfile.ZIP_DEFLATED)
        zf.write(DIST_DIR / "songketmail-fabric-topology.svg", "OEBPS/images/songketmail-fabric-topology.svg", compress_type=zipfile.ZIP_DEFLATED)
        zf.write(DIST_DIR / "songketmail-sso-auth-flow.svg", "OEBPS/images/songketmail-sso-auth-flow.svg", compress_type=zipfile.ZIP_DEFLATED)


def main() -> None:
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    css = get_css()
    build_pdf(css)
    build_epub(css)
    print(f"Built PDF : {PDF_OUT} ({PDF_OUT.stat().st_size:,} bytes)")
    print(f"Built EPUB: {EPUB_OUT} ({EPUB_OUT.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
