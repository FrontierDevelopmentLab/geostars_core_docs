#!/usr/bin/env python3
"""Build top-level q0005/index.html and q0005/summary_report.md linking the benchmark report and all 15 x 4 = 60 validation reports."""
from __future__ import annotations

import html
import json
import subprocess
import sys
from pathlib import Path

REPO_SRC = Path("/usr/local/google/home/raulramos/projects/geostars_separated/src")
if str(REPO_SRC) not in sys.path:
    sys.path.insert(0, str(REPO_SRC))

from geostars_core.reporting import (  # noqa: E402
    HELP_POPOVER_BUNDLE,
    HELP_POPOVER_CSS,
    render_help_link,
    render_md_help_link,
)

ROOT = Path("/usr/local/google/home/raulramos/tmp/q0005")
MODES = ["gee_pipeline", "literature_synthesis", "conceptual_eo", "tool_trace"]
ALL_ARMS = [
    "eve_retrieve",
    "eve_llm_instruct",
    "eve_llm_fallback",
    "eve_llm_jsc_large",
    "eve_rag_instruct",
    "eve_rag_fallback",
    "eve_rag_jsc_large",
    "eve_agentic",
    "eve_gee_codegen_instruct",
    "eve_gee_codegen_rag",
    "eve_gee_codegen_jsc_large",
    "host_llm",
    "geostars_litwebreview",
    "geostars_gee_analysis",
    "host_gee_codegen",
]


def badge_html(status: str) -> str:
    s = (status or "unknown").lower()
    colors = {
        "pass": ("rgba(34,197,94,0.14)", "#22C55E", "rgba(34,197,94,0.34)"),
        "warn": ("rgba(245,158,11,0.14)", "#F59E0B", "rgba(245,158,11,0.34)"),
        "fail": ("rgba(239,68,68,0.14)", "#F87171", "rgba(239,68,68,0.34)"),
        "skip": ("rgba(100,116,139,0.15)", "#94A3B8", "rgba(100,116,139,0.32)"),
    }
    bg, fg, bd = colors.get(s, ("#162033", "#94A3B8", "rgba(148,163,184,0.22)"))
    return (
        f'<span style="display:inline-block;padding:2px 8px;border-radius:999px;'
        f'background:{bg};color:{fg};border:1px solid {bd};font-family:\'JetBrains Mono\',monospace;'
        f'font-size:0.74rem;font-weight:700;text-transform:uppercase;">{html.escape(s)}</span>'
    )


def main() -> None:
    rec = json.loads((ROOT / "q0005_record.json").read_text(encoding="utf-8"))
    prompt = (ROOT / "generation_prompt.txt").read_text(encoding="utf-8")
    bsum = json.loads((ROOT / "benchmark/benchmark_summary.json").read_text(encoding="utf-8"))

    # Extract arm scores from benchmark_summary.json
    arm_scores = {}
    for entry in bsum.get("arm_summaries", bsum.get("arms", [])):
        aid = entry.get("arm_id")
        if aid:
            arm_scores[aid] = entry

    # Collect 15 x 4 validation results
    val_matrix: dict[str, dict[str, dict]] = {}
    for arm in ALL_ARMS:
        val_matrix[arm] = {}
        for mode in MODES:
            res_path = ROOT / "validations" / arm / mode / "validation_out/validation_result.json"
            st_path = ROOT / "validations" / arm / mode / "validation_out/validation_state.json"
            data = {}
            if res_path.exists():
                data = json.loads(res_path.read_text(encoding="utf-8"))
            elif st_path.exists():
                data = json.loads(st_path.read_text(encoding="utf-8"))
            steps = data.get("components", data.get("steps", data.get("component_results", {})))
            step_summary = []
            if isinstance(steps, dict):
                for k, v in steps.items():
                    st = v.get("status", "?") if isinstance(v, dict) else str(v)
                    step_summary.append(f"{k}={st}")
            elif isinstance(steps, list):
                for v in steps:
                    if isinstance(v, dict):
                        step_summary.append(f"{v.get('component', v.get('step', '?'))}={v.get('status', '?')}")
            val_matrix[arm][mode] = {
                "overall_status": data.get("overall_status", "unknown"),
                "step_summary": ", ".join(step_summary),
                "report_rel": f"validations/{arm}/{mode}/validation_out/validation_report.html",
                "qreport_rel": f"validations/{arm}/{mode}/validation_out/question_report.html",
                "index_rel": f"validations/{arm}/{mode}/index.html",
                "lit_rel": f"validations/{arm}/{mode}/validation_out/litwebreview_report.md",
            }

    # Sort arms by mean R1-R5 or R1
    def sort_key(aid: str):
        s = arm_scores.get(aid, {})
        rub = s.get("rubric_means", s)
        r1 = rub.get("r1_accuracy", rub.get("R1", 0.0)) or 0.0
        r2 = rub.get("r2_provenance", rub.get("R2", 0.0)) or 0.0
        r3 = rub.get("r3_scientific_validity", rub.get("R3", 0.0)) or 0.0
        r4 = rub.get("r4_trust_calibration", rub.get("R4", 0.0)) or 0.0
        r5 = rub.get("r5_completeness_generalization", rub.get("R5", 0.0)) or 0.0
        return (r1 + r2 + r3 + r4 + r5) / 5.0

    sorted_arms = sorted(ALL_ARMS, key=sort_key, reverse=True)

    # Build HTML rows
    rows_html = []
    md_rows = []
    for rank, arm in enumerate(sorted_arms, 1):
        s = arm_scores.get(arm, {})
        rub = s.get("rubric_means", s)
        r1 = rub.get("r1_accuracy", rub.get("R1", 0.0)) or 0.0
        r2 = rub.get("r2_provenance", rub.get("R2", 0.0)) or 0.0
        r3 = rub.get("r3_scientific_validity", rub.get("R3", 0.0)) or 0.0
        r4 = rub.get("r4_trust_calibration", rub.get("R4", 0.0)) or 0.0
        r5 = rub.get("r5_completeness_generalization", rub.get("R5", 0.0)) or 0.0
        r6 = rub.get("r6_efficiency", rub.get("r6_operational_efficiency", rub.get("R6", 0.0))) or 0.0
        mean_q = (r1 + r2 + r3 + r4 + r5) / 5.0

        mode_cells = []
        md_cells = []
        for mode in MODES:
            cell = val_matrix[arm][mode]
            st_badge = badge_html(cell["overall_status"])
            help_tip = render_help_link(
                f"{arm} under {mode}: overall={cell['overall_status']}. Steps: {cell['step_summary']}",
                title=f"{arm} · {mode}",
            )
            mode_cells.append(
                f'<td>{st_badge}{help_tip}<div style="margin-top:5px;font-size:0.77rem;line-height:1.45;">'
                f'<a href="{cell["report_rel"]}">Validation Report</a> · '
                f'<a href="{cell["qreport_rel"]}">Question Report</a> · '
                f'<a href="{cell["index_rel"]}">Index</a></div></td>'
            )
            md_cells.append(
                f"**{cell['overall_status'].upper()}** ([val]({cell['report_rel']}) / [q]({cell['qreport_rel']}))"
            )

        rows_html.append(
            f"<tr>"
            f"<td><code>#{rank}</code></td>"
            f"<td><strong><code>{html.escape(arm)}</code></strong></td>"
            f"<td><strong>{mean_q:.2f}</strong></td>"
            f"<td>{r1:.1f} / {r2:.1f} / {r3:.1f} / {r4:.1f} / {r5:.1f} / {r6:.2f}</td>"
            + "".join(mode_cells)
            + "</tr>"
        )
        md_rows.append(
            f"| {rank} | `{arm}` | **{mean_q:.2f}** | {r1:.1f} | {r2:.1f} | {r3:.1f} | {r4:.1f} | {r5:.1f} | {r6:.2f} | "
            + " | ".join(md_cells)
            + " |"
        )

    h_prompt = render_help_link("Exact verbatim user prompt that generated this benchmark and 60-report validation suite.", title="Generation Prompt")
    h_bench = render_help_link("Supervised R1-R7 GeoSTARS benchmark scorecard comparing all 15 arms against the ground-truth reference answer.", title="Benchmark Report")
    h_matrix = render_help_link("Complete 15 arms x 4 GeoSTARS validation modes = 60 reference-free validation reports (gee_pipeline, literature_synthesis, conceptual_eo, tool_trace), evaluated with ground_truth=null.", title="15 x 4 Validation Matrix")

    index_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>q0005 Master Portal — 15 Arms Benchmark &amp; 60 GeoSTARS Validation Reports</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=DM+Sans:ital,opsz,wght@0,9..40,400..800;1,9..40,400..600&family=JetBrains+Mono:wght@400;500;600;700&display=swap">
<style>

:root {{
  color-scheme: dark;
  --gs-bg: #070B14;
  --gs-footer-bg: #05080F;
  --gs-chrome-bg: rgba(7, 11, 20, 0.86);
  --gs-surface: #101726;
  --gs-surface-elevated: #162033;
  --gs-surface-terminal: #0B1120;
  --gs-light-frame: #F8FAFC;
  --gs-border: rgba(148, 163, 184, 0.16);
  --gs-border-strong: rgba(148, 163, 184, 0.28);
  --gs-row-stripe: rgba(255, 255, 255, 0.015);
  --gs-row-hover: rgba(255, 255, 255, 0.03);
  --gs-text: #F1F5F9;
  --gs-text-muted: #94A3B8;
  --gs-text-dim: #64748B;
  --gs-light-frame-text: #0F172A;
  --gs-accent: #14B8A6;
  --gs-accent-bright: #00C896;
  --gs-accent-soft: rgba(20, 184, 166, 0.14);
  --gs-accent-border: rgba(20, 184, 166, 0.36);
  --gs-accent-2: #38BDF8;
  --gs-accent-2-deep: #0EA5E9;
  --gs-accent-2-soft: rgba(56, 189, 248, 0.14);
  --gs-accent-2-border: rgba(56, 189, 248, 0.36);
  --gs-accent-ink: #070B14;
  --gs-pass: #22C55E;
  --gs-pass-bg: rgba(34, 197, 94, 0.14);
  --gs-pass-border: rgba(34, 197, 94, 0.34);
  --gs-warn: #F59E0B;
  --gs-warn-bg: rgba(245, 158, 11, 0.14);
  --gs-warn-border: rgba(245, 158, 11, 0.34);
  --gs-fail: #EF4444;
  --gs-fail-text: #F87171;
  --gs-fail-bg: rgba(239, 68, 68, 0.14);
  --gs-fail-border: rgba(239, 68, 68, 0.34);
  --gs-skip: #64748B;
  --gs-skip-text: #94A3B8;
  --gs-skip-bg: rgba(100, 116, 139, 0.15);
  --gs-skip-border: rgba(100, 116, 139, 0.32);
  --gs-run: #38BDF8;
  --gs-run-bg: rgba(56, 189, 248, 0.14);
  --gs-run-border: rgba(56, 189, 248, 0.36);
  --gs-radius-xs: 4px;
  --gs-radius-sm: 8px;
  --gs-radius-md: 12px;
  --gs-radius-lg: 16px;
  --gs-shadow-card: 0 10px 30px rgba(0, 0, 0, 0.28);
  --gs-shadow-pop: 0 16px 40px rgba(0, 0, 0, 0.55);
  --gs-font-sans: 'DM Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', system-ui, sans-serif;
  --gs-font-mono: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
}}

* {{ box-sizing: border-box; }}
body {{
  margin: 0;
  font-family: var(--gs-font-sans);
  background-color: var(--gs-bg);
  background-image:
    radial-gradient(circle at 88% 4%, rgba(56, 189, 248, 0.08), transparent 40%),
    radial-gradient(circle at 12% 28%, rgba(20, 184, 166, 0.06), transparent 36%),
    linear-gradient(to right, rgba(148, 163, 184, 0.04) 1px, transparent 1px),
    linear-gradient(to bottom, rgba(148, 163, 184, 0.04) 1px, transparent 1px);
  background-size: 100% 100%, 100% 100%, 36px 36px, 36px 36px;
  color: var(--gs-text);
  line-height: 1.6;
}}
.gs-patch {{ flex-shrink: 0; display: inline-block; vertical-align: middle; margin-right: 10px; }}
main {{ max-width: 1520px; margin: 0 auto; padding: 28px 24px 60px; }}
.hero {{
  background:
    radial-gradient(circle at 92% 0%, rgba(56, 189, 248, 0.14), rgba(20, 184, 166, 0.08) 38%, transparent 70%),
    var(--gs-surface);
  border: 1px solid var(--gs-border);
  border-top: 3px solid var(--gs-accent);
  border-radius: var(--gs-radius-lg);
  padding: 26px 30px;
  margin-bottom: 22px;
  box-shadow: var(--gs-shadow-card);
}}
.kicker {{
  font-family: var(--gs-font-mono);
  font-size: 0.73rem;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--gs-accent);
  font-weight: 600;
  display: flex;
  align-items: center;
  flex-wrap: wrap;
}}
h1 {{
  font-family: var(--gs-font-sans);
  font-size: clamp(1.8rem, 3vw, 2.35rem);
  font-weight: 800;
  letter-spacing: -0.025em;
  line-height: 1.16;
  margin: 10px 0 10px;
  color: var(--gs-text);
}}
h2 {{
  font-family: var(--gs-font-sans);
  font-size: clamp(1.3rem, 2vw, 1.6rem);
  font-weight: 700;
  letter-spacing: -0.02em;
  margin: 0 0 12px;
  border-bottom: 1px solid var(--gs-border);
  padding-bottom: 10px;
  color: var(--gs-text);
}}
.card {{
  background: var(--gs-surface);
  border: 1px solid var(--gs-border);
  border-radius: var(--gs-radius-lg);
  padding: 22px 24px;
  margin-bottom: 22px;
  overflow-x: auto;
  box-shadow: var(--gs-shadow-card);
}}
.cta-row {{ display: flex; flex-wrap: wrap; gap: 10px; margin-top: 16px; }}
.cta {{
  display: inline-block;
  padding: 9px 16px;
  border-radius: 999px;
  background: var(--gs-accent);
  color: var(--gs-accent-ink) !important;
  border: 1px solid var(--gs-accent);
  font-weight: 700;
  text-decoration: none;
  font-size: 0.86rem;
  transition: background 0.15s ease, border-color 0.15s ease, box-shadow 0.15s ease;
}}
.cta:hover {{ background: var(--gs-accent-bright); border-color: var(--gs-accent-bright); }}
.cta.secondary {{
  background: var(--gs-surface-elevated);
  color: var(--gs-accent) !important;
  border: 1px solid var(--gs-accent-border);
}}
.cta.secondary:hover {{
  border-color: var(--gs-accent);
  box-shadow: 0 0 18px rgba(20, 184, 166, 0.18);
}}
.cta.outline {{
  background: var(--gs-surface-elevated);
  color: var(--gs-text) !important;
  border: 1px solid var(--gs-border-strong);
}}
.cta.outline:hover {{
  border-color: var(--gs-accent-2);
  color: var(--gs-accent-2) !important;
  box-shadow: 0 0 18px rgba(56, 189, 248, 0.16);
}}
table {{ width: 100%; border-collapse: collapse; font-size: 0.85rem; }}
th, td {{
  padding: 10px 11px;
  border-bottom: 1px solid var(--gs-border);
  text-align: left;
  vertical-align: top;
  color: var(--gs-text);
}}
th {{
  background: var(--gs-surface-elevated);
  border-bottom: 1px solid var(--gs-border-strong);
  font-weight: 600;
  font-size: 0.72rem;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--gs-text-muted);
  white-space: nowrap;
}}
tbody tr:nth-child(even) {{ background: var(--gs-row-stripe); }}
tbody tr:hover {{ background: var(--gs-row-hover); }}
a:not(.gs-help):not(.cta) {{ color: var(--gs-accent-2); text-decoration: none; font-weight: 500; }}
a:not(.gs-help):not(.cta):hover {{ color: var(--gs-accent-bright); text-decoration: underline; }}
code {{
  font-family: var(--gs-font-mono);
  font-size: 0.8rem;
  background: var(--gs-surface-elevated);
  color: var(--gs-accent-2);
  border: 1px solid rgba(56, 189, 248, 0.18);
  padding: 2px 6px;
  border-radius: var(--gs-radius-xs);
}}
pre.prompt {{
  margin: 0;
  padding: 14px 16px;
  background: var(--gs-surface-terminal);
  border: 1px solid var(--gs-border);
  border-left: 3px solid var(--gs-accent);
  border-radius: var(--gs-radius-md);
  white-space: pre-wrap;
  font-family: var(--gs-font-sans);
  font-size: 0.91rem;
  line-height: 1.55;
  color: var(--gs-text);
}}
.portal-footer {{
  margin-top: 24px;
  padding: 16px 20px;
  background: var(--gs-footer-bg);
  border: 1px solid var(--gs-border);
  border-radius: var(--gs-radius-md);
  text-align: center;
  font-size: 0.8rem;
  color: var(--gs-text-muted);
}}
@media (max-width: 640px) {{
  main {{ padding: 14px 12px 40px; }}
  .hero, .card {{ padding: 16px; }}
}}

{HELP_POPOVER_CSS}
</style>
</head>
<body>
<main>
  <header class="hero">
    <div class="kicker">GeoSTARS EOQA Complete Evaluation · q0005 · Hrvatska Kostajnica Landslide (March 2018)</div>
    <h1>15-Arm Benchmark Scorecard &amp; 60 Multi-Mode Validation Reports (15 &times; 4)</h1>
    <p style="margin:0;color:#94A3B8;">Supervised ground-truth <code>R1</code>&ndash;<code>R7</code> benchmark evaluation across all 15 built-in GeoSTARS/EVE arms paired with 60 reference-free GeoSTARS validation audits across all 4 validation modes (<code>gee_pipeline</code>, <code>literature_synthesis</code>, <code>conceptual_eo</code>, <code>tool_trace</code>).</p>
    <div class="cta-row">
      <a class="cta" href="benchmark/benchmark_report.html">Open R1&ndash;R7 Benchmark Report &rarr;</a>
      <a class="cta secondary" href="summary_report.md">Open Markdown Summary Dossier</a>
      <a class="cta outline" href="benchmark/summary_tables.md">Benchmark Tables (MD/LaTeX)</a>
      <a class="cta outline" href="benchmark/summary_scores.csv">Scores CSV</a>
      <a class="cta outline" href="benchmark/benchmark_report_trace.json">Benchmark Trace JSON</a>
      <a class="cta outline" href="q0005_record.json">Verbatim q0005 Record JSON</a>
    </div>
  </header>

  <section class="card">
    <h2>Verbatim User Generation Prompt {h_prompt}</h2>
    <pre class="prompt">{html.escape(prompt)}</pre>
  </section>

  <section class="card">
    <h2>Unified 15 Arms &times; 4 Validation Modes Matrix (60 Validation Reports + R1&ndash;R6 Scores) {h_matrix}</h2>
    <p style="margin:0 0 12px;font-size:0.87rem;color:#94A3B8;">
      <strong>Supervised Benchmark Rubrics (<code>R1</code>&ndash;<code>R7</code>)</strong> grade candidate answers against the ground-truth <code>answer</code> in <code>data/eoqa_benchmark.json</code>
      (<a href="benchmark/benchmark_report.html">full R1&ndash;R7 report</a> {h_bench}).
      <strong>Reference-Free Validations</strong> audit each arm's output with <code>ground_truth = null</code> across every GeoSTARS validation profile.
    </p>
    <table>
      <thead>
        <tr>
          <th>Rank</th>
          <th>Arm ID</th>
          <th>Mean R1&ndash;R5</th>
          <th>R1 / R2 / R3 / R4 / R5 / R6</th>
          <th>Mode 1: <code>gee_pipeline</code></th>
          <th>Mode 2: <code>literature_synthesis</code></th>
          <th>Mode 3: <code>conceptual_eo</code></th>
          <th>Mode 4: <code>tool_trace</code></th>
        </tr>
      </thead>
      <tbody>
        {"".join(rows_html)}
      </tbody>
    </table>
  </section>
</main>
{HELP_POPOVER_BUNDLE}
</body>
</html>
"""
    (ROOT / "index.html").write_text(index_html, encoding="utf-8")

    # Build Markdown summary report
    mh_prompt = render_md_help_link("Exact verbatim user prompt that generated this benchmark and 60-report validation run.", title="Generation Prompt")
    mh_mat = render_md_help_link("Unified table of supervised R1-R6 benchmark scores and all 15 x 4 = 60 reference-free GeoSTARS validation reports.", title="15x4 Matrix")
    md_lines = [
        f"# `q0005` — 15-Arm GeoSTARS Benchmark & 60-Report (15 × 4) Validation Summary {mh_mat}",
        "",
        f"## Verbatim Generation Prompt {mh_prompt}",
        "",
        "```text",
        prompt,
        "```",
        "",
        "## Primary Benchmark Report (`geostars-benchmark`)",
        "",
        "- **Interactive Editorial Benchmark Report (`R1`–`R7`):** [`benchmark/benchmark_report.html`](benchmark/benchmark_report.html)",
        "- **Adjacent Benchmark Execution Trace:** [`benchmark/benchmark_report_trace.json`](benchmark/benchmark_report_trace.json)",
        "- **Markdown & LaTeX Tables:** [`benchmark/summary_tables.md`](benchmark/summary_tables.md)",
        "- **Scores CSV:** [`benchmark/summary_scores.csv`](benchmark/summary_scores.csv)",
        "",
        f"## 15 Arms × 4 Validation Modes Matrix (`60` Validation Reports) {mh_mat}",
        "",
        "| Rank | Arm ID | Mean R1–R5 | R1 | R2 | R3 | R4 | R5 | R6 | `gee_pipeline` | `literature_synthesis` | `conceptual_eo` | `tool_trace` |",
        "| :-: | :--- | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :--- | :--- | :--- | :--- |",
        *md_rows,
        "",
    ]
    (ROOT / "summary_report.md").write_text("\n".join(md_lines), encoding="utf-8")

    # Generate adjacent trace JSON files for index.html and summary_report.md via eobench export-trace
    eobench = "/usr/local/google/home/raulramos/.gemini/config/skills/geostars-benchmark/scripts/eobench"
    runs_arg = ",".join(f"./benchmark/runs/{a}" for a in ALL_ARMS)
    for rep in ["./index.html", "./summary_report.md"]:
        subprocess.run(
            [
                eobench,
                "export-trace",
                "--for-report",
                rep,
                "--summary",
                "./benchmark/benchmark_summary.json",
                "--split",
                "./benchmark/split_manifest.json",
                "--runs",
                runs_arg,
                "--traces",
                "./benchmark/traces.jsonl",
            ],
            cwd=ROOT,
            check=True,
        )
    print("Built q0005/index.html, q0005/summary_report.md, and adjacent *_trace.json files.")


if __name__ == "__main__":
    main()
