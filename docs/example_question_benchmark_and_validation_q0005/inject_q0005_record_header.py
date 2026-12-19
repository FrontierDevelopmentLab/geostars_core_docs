#!/usr/bin/env python3
"""Inject the full q0005 benchmark record from data/eoqa_benchmark.json at the top of every HTML and Markdown report under q0005/."""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

REPO_SRC = Path("/usr/local/google/home/raulramos/projects/geostars_separated/src")
if str(REPO_SRC) not in sys.path:
    sys.path.insert(0, str(REPO_SRC))

from geostars_core.reporting import render_help_link, render_md_help_link  # noqa: E402

ROOT = Path("/usr/local/google/home/raulramos/tmp/q0005")
RECORD_PATH = ROOT / "q0005_record.json"
MARKER_HTML = "<!-- GEOSTARS_Q0005_FULL_RECORD_HEADER -->"
MARKER_MD = "<!-- GEOSTARS_Q0005_FULL_RECORD_HEADER_MD -->"


def build_html_banner(rec: dict) -> str:
    raw_json = json.dumps(rec, indent=2, ensure_ascii=False)
    sp = rec["source_paper"]
    help_badge = render_help_link(
        "Complete, unmodified benchmark record q0005 from data/eoqa_benchmark.json, including "
        "question ID, source publication metadata, benchmark question, ground-truth reference "
        "answer, domain, and source collection. Note: GeoSTARS validation pipelines execute "
        "strictly reference-free (ground_truth=null) and never see the reference answer during auditing.",
        title="Full Benchmark Question Record (q0005)",
    )
    return f"""{MARKER_HTML}
<section class="q0005-full-record-banner" style="background:#101726;border:1px solid rgba(148,163,184,0.16);border-top:3px solid #14B8A6;border-radius:16px;padding:18px 22px;margin:0 0 20px 0;font-family:'DM Sans',system-ui,sans-serif;color:#F1F5F9;box-shadow:0 10px 30px rgba(0,0,0,0.28);">
  <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:10px;padding-bottom:8px;border-bottom:1px solid rgba(148,163,184,0.16);">
    <div style="font-family:'JetBrains Mono',monospace;font-size:0.76rem;font-weight:700;text-transform:uppercase;letter-spacing:0.08em;color:#14B8A6;">
      Full Benchmark Question Record · <code>data/eoqa_benchmark.json</code> · <code>{html.escape(rec['id'])}</code> {help_badge}
    </div>
    <div style="display:flex;gap:6px;flex-wrap:wrap;font-family:'JetBrains Mono',monospace;font-size:0.74rem;">
      <span style="background:rgba(56,189,248,0.14);color:#38BDF8;padding:2px 9px;border-radius:999px;border:1px solid rgba(56,189,248,0.36);">id: {html.escape(rec['id'])}</span>
      <span style="background:rgba(34,197,94,0.14);color:#22C55E;padding:2px 9px;border-radius:999px;border:1px solid rgba(34,197,94,0.34);">domain: {html.escape(rec['domain'])}</span>
      <span style="background:#162033;color:#94A3B8;padding:2px 9px;border-radius:999px;border:1px solid rgba(148,163,184,0.22);">collection: {html.escape(rec['source_collection'])}</span>
    </div>
  </div>
  <div style="display:grid;grid-template-columns:1fr;gap:10px;font-size:0.88rem;line-height:1.52;">
    <div><strong>Question:</strong> {html.escape(rec['question'])}</div>
    <div style="background:#162033;border:1px solid rgba(148,163,184,0.16);border-left:3px solid #14B8A6;padding:10px 13px;border-radius:10px;color:#F1F5F9;">
      <strong>Reference Ground-Truth Answer (<code>answer</code>):</strong> {html.escape(rec['answer'])}
    </div>
    <div style="font-size:0.83rem;color:#94A3B8;">
      <strong>Source Paper:</strong> <em>{html.escape(sp['title'])}</em> — {html.escape(sp['authors'])} ({sp['year']}) ·
      <a href="{html.escape(sp['url'])}" target="_blank" rel="noopener" style="color:#38BDF8;">{html.escape(sp['url'])}</a>
    </div>
    <details style="margin-top:2px;">
      <summary style="cursor:pointer;font-family:'JetBrains Mono',monospace;font-size:0.78rem;color:#14B8A6;font-weight:600;">
        Verbatim JSON Record from data/eoqa_benchmark.json (click to collapse/expand)
      </summary>
      <pre style="margin:8px 0 0 0;padding:12px 14px;background:#0B1120;color:#E2E8F0;border:1px solid rgba(148,163,184,0.16);border-radius:10px;overflow-x:auto;font-family:'JetBrains Mono',monospace;font-size:0.78rem;line-height:1.5;">{html.escape(raw_json)}</pre>
    </details>
  </div>
</section>
<!-- /GEOSTARS_Q0005_FULL_RECORD_HEADER -->
"""


def build_md_banner(rec: dict) -> str:
    raw_json = json.dumps(rec, indent=2, ensure_ascii=False)
    sp = rec["source_paper"]
    mh = render_md_help_link(
        "Complete, unmodified benchmark record q0005 from data/eoqa_benchmark.json placed at the top of every generated report.",
        title="Full Benchmark Question Record (q0005)",
    )
    return f"""{MARKER_MD}
## Full Question Record (`q0005` — `data/eoqa_benchmark.json`) {mh}

- **ID:** `{rec['id']}` | **Domain:** `{rec['domain']}` | **Source Collection:** `{rec['source_collection']}`
- **Source Paper:** *{sp['title']}* — {sp['authors']} ({sp['year']}) — <{sp['url']}>
- **Question:** {rec['question']}
- **Reference Answer (`answer`):** {rec['answer']}

```json
{raw_json}
```

---

"""


def _safe_write(path: Path, content: str) -> None:
    try:
        path.write_text(content, encoding="utf-8")
    except PermissionError:
        tmp = path.parent / f".tmp_{path.name}"
        tmp.write_text(content, encoding="utf-8")
        path.unlink()
        tmp.rename(path)


def inject_html(path: Path, banner: str) -> bool:
    txt = path.read_text(encoding="utf-8")
    if MARKER_HTML in txt:
        txt = re.sub(
            r"<!-- GEOSTARS_Q0005_FULL_RECORD_HEADER -->.*?<!-- /GEOSTARS_Q0005_FULL_RECORD_HEADER -->\n?",
            "",
            txt,
            flags=re.DOTALL,
        )
    # Skip full-screen Leaflet/geemap maps
    if path.name.endswith("map.html") or "leaflet" in txt[:2000].lower():
        return False
    m = re.search(r"(<main\b[^>]*>)", txt, flags=re.IGNORECASE)
    if m:
        idx = m.end()
        new_txt = txt[:idx] + "\n" + banner + txt[idx:]
        _safe_write(path, new_txt)
        return True
    m2 = re.search(r'(<div\s+class="wrap"[^>]*>)', txt, flags=re.IGNORECASE)
    if m2:
        idx = m2.end()
        new_txt = txt[:idx] + "\n" + banner + txt[idx:]
        _safe_write(path, new_txt)
        return True
    m3 = re.search(r"(<body\b[^>]*>)", txt, flags=re.IGNORECASE)
    if m3:
        idx = m3.end()
        new_txt = txt[:idx] + "\n" + banner + txt[idx:]
        _safe_write(path, new_txt)
        return True
    return False


def inject_md(path: Path, md_banner: str) -> bool:
    txt = path.read_text(encoding="utf-8")
    if MARKER_MD in txt:
        txt = re.sub(
            r"<!-- GEOSTARS_Q0005_FULL_RECORD_HEADER_MD -->.*?\n---\n\n",
            "",
            txt,
            flags=re.DOTALL,
        )
    _safe_write(path, md_banner + txt)
    return True


def main() -> None:
    rec = json.loads(RECORD_PATH.read_text(encoding="utf-8"))
    html_banner = build_html_banner(rec)
    md_banner = build_md_banner(rec)

    html_count = 0
    md_count = 0
    for p in sorted(ROOT.rglob("*.html")):
        if inject_html(p, html_banner):
            html_count += 1
    for p in sorted(ROOT.rglob("*.md")):
        if inject_md(p, md_banner):
            md_count += 1
    print(f"Injected full q0005 record header into {html_count} HTML reports and {md_count} Markdown reports.")


if __name__ == "__main__":
    main()
