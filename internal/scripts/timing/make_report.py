#!/usr/bin/env python3
"""Build the HTML summary page for the METplus use case timing study.

Reads the outputs of analyze.py and config_diff.py under <work>/report and an
optional hand-written findings fragment (<work>/report/findings.html), and
writes <work>/report/index.html: a single self-contained page (inline SVG, no
external scripts) that renders in light and dark themes.

usage: make_report.py [--work work]
"""
import argparse
import csv
import datetime
import html
import json
import math
import os
import platform
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))


def esc(text):
    return html.escape(str(text), quote=True)


def fmt_s(sec):
    if sec is None:
        return '–'
    if sec >= 3600:
        return f'{sec / 3600:.2f} h'
    if sec >= 100:
        return f'{sec / 60:.1f} min'
    return f'{sec:.1f} s'


def fmt_x(ratio):
    return '–' if ratio is None else f'{ratio:.2f}×'


def load_csv(path):
    if not os.path.exists(path):
        return []
    with open(path) as handle:
        return list(csv.DictReader(handle))


def num(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


# --------------------------------------------------------------------------
# charts (inline SVG, colors from CSS custom properties)
# --------------------------------------------------------------------------
def ratio_chart(rows, title_id):
    """Diverging horizontal bars of test/base on a log2 axis."""
    rows = sorted(rows, key=lambda r: -r['ratio'])
    bar_h, gap, label_w, plot_w, pad_r = 16, 6, 330, 420, 70
    top = 28
    height = top + len(rows) * (bar_h + gap) + 24
    lo, hi = -2.0, 3.0                       # log2 range: 0.25x .. 8x
    x = lambda v: label_w + (max(lo, min(hi, v)) - lo) / (hi - lo) * plot_w
    x0 = x(0.0)
    parts = [f'<svg class="chart" viewBox="0 0 {label_w + plot_w + pad_r} {height}" '
             f'role="img" aria-labelledby="{title_id}">']
    for t in (-2, -1, 0, 1, 2, 3):
        xx = x(t)
        cls = 'axis' if t == 0 else 'grid'
        parts.append(f'<line class="{cls}" x1="{xx:.1f}" x2="{xx:.1f}" y1="{top - 8}" '
                     f'y2="{height - 18}"/>')
        parts.append(f'<text class="tick" x="{xx:.1f}" y="{top - 12}" '
                     f'text-anchor="middle">{2 ** t:g}×</text>')
    for i, r in enumerate(rows):
        y = top + i * (bar_h + gap)
        v = math.log2(r['ratio'])
        xa, xb = sorted((x0, x(v)))
        cls = 'bar-up' if v > 0 else 'bar-down'
        tip = (f"{r['key']}: {fmt_s(r['base_s'])} → {fmt_s(r['test_s'])} "
               f"({fmt_x(r['ratio'])}, pairs {fmt_x(r['ratio_min'])}–{fmt_x(r['ratio_max'])})"
               f"; main tool {r['top_tool'] or 'none (Python only)'}")
        name = r['key'].split(':', 1)[1]
        if len(name) > 46:
            name = name[:45] + '…'
        parts.append(f'<g class="hit"><title>{esc(tip)}</title>'
                     f'<rect class="hit-area" x="0" y="{y - gap / 2}" '
                     f'width="{label_w + plot_w + pad_r}" height="{bar_h + gap}"/>'
                     f'<text class="label" x="{label_w - 8}" y="{y + bar_h - 4}" '
                     f'text-anchor="end">{esc(name)}</text>'
                     f'<rect class="{cls}" x="{xa:.1f}" y="{y}" width="{max(xb - xa, 1.5):.1f}" '
                     f'height="{bar_h}" rx="3"/>'
                     f'<text class="value" x="{(xb if v > 0 else xa) + (6 if v > 0 else -6):.1f}" '
                     f'y="{y + bar_h - 4}" text-anchor="{"start" if v > 0 else "end"}">'
                     f'{r["ratio"]:.2f}×</text></g>')
    parts.append('</svg>')
    return '\n'.join(parts)


def paired_bars(items, base, test, title_id, unit='s'):
    """Horizontal paired bars: base and test value per item."""
    bar_h, inner, gap, label_w, plot_w, pad_r = 11, 2, 12, 150, 470, 90
    top = 10
    height = top + len(items) * (2 * bar_h + inner + gap) + 10
    vmax = max(max(i['base'], i['test']) for i in items) or 1
    x = lambda v: label_w + v / vmax * plot_w
    parts = [f'<svg class="chart" viewBox="0 0 {label_w + plot_w + pad_r} {height}" '
             f'role="img" aria-labelledby="{title_id}">']
    parts.append(f'<line class="axis" x1="{label_w}" x2="{label_w}" y1="{top - 4}" y2="{height - 6}"/>')
    for i, it in enumerate(items):
        y = top + i * (2 * bar_h + inner + gap)
        ratio = it['test'] / it['base'] if it['base'] else None
        tip = f"{it['name']}: {base} {fmt_s(it['base'])}, {test} {fmt_s(it['test'])} ({fmt_x(ratio)})"
        parts.append(f'<g class="hit"><title>{esc(tip)}</title>'
                     f'<rect class="hit-area" x="0" y="{y - gap / 2}" width="{label_w + plot_w + pad_r}" '
                     f'height="{2 * bar_h + inner + gap}"/>'
                     f'<text class="label" x="{label_w - 8}" y="{y + bar_h + 4}" text-anchor="end">'
                     f'{esc(it["name"])}</text>'
                     f'<rect class="s1" x="{label_w}" y="{y}" width="{max(x(it["base"]) - label_w, 1):.1f}" '
                     f'height="{bar_h}" rx="3"/>'
                     f'<rect class="s2" x="{label_w}" y="{y + bar_h + inner}" '
                     f'width="{max(x(it["test"]) - label_w, 1):.1f}" height="{bar_h}" rx="3"/>'
                     f'<text class="value" x="{max(x(it["base"]), x(it["test"])) + 6:.1f}" '
                     f'y="{y + bar_h + 4}">{fmt_x(ratio)}</text></g>')
    parts.append('</svg>')
    return '\n'.join(parts)


def omp_chart(series, threads, title_id):
    """Median speedup vs thread count, one line per version, with an ideal line."""
    w, h, l, r, t, b = 520, 300, 48, 120, 16, 36
    tmax = max(threads)
    smax = max(tmax, 1)
    ymax = max(2.0, max((max(v.values()) for v in series.values() if v), default=2.0) * 1.15)
    if len(threads) < 2:
        return '<p class="note">Not enough thread counts to chart.</p>'
    ymax = min(ymax, smax)
    x = lambda th: l + (math.log2(th) / math.log2(tmax)) * (w - l - r)
    y = lambda s: t + (1 - (s - 1) / (ymax - 1)) * (h - t - b)
    parts = [f'<svg class="chart chart-sm" viewBox="0 0 {w} {h}" role="img" aria-labelledby="{title_id}">']
    for s in [1, 1.5, 2, 2.5, 3, 4, 5, 6, 8]:
        if s <= ymax:
            parts.append(f'<line class="grid" x1="{l}" x2="{w - r}" y1="{y(s):.1f}" y2="{y(s):.1f}"/>'
                         f'<text class="tick" x="{l - 6}" y="{y(s) + 4:.1f}" text-anchor="end">{s:g}×</text>')
    for th in threads:
        parts.append(f'<text class="tick" x="{x(th):.1f}" y="{h - b + 18}" text-anchor="middle">{th}</text>')
    parts.append(f'<text class="tick" x="{(l + w - r) / 2:.1f}" y="{h - 4}" text-anchor="middle">OMP_NUM_THREADS</text>')
    ideal = ' '.join(f'{x(th):.1f},{y(min(th, ymax)):.1f}' for th in threads)
    parts.append(f'<polyline class="ideal" points="{ideal}"/>'
                 f'<text class="tick" x="{x(threads[1]) + 4:.1f}" y="{y(min(threads[1], ymax)) - 6:.1f}">ideal</text>')
    for idx, (name, pts) in enumerate(series.items()):
        cls = f's{idx + 1}'
        ths = [th for th in threads if th in pts]
        if not ths:
            continue
        poly = ' '.join(f'{x(th):.1f},{y(pts[th]):.1f}' for th in ths)
        parts.append(f'<polyline class="line {cls}-stroke" points="{poly}"/>')
        for th in ths:
            parts.append(f'<g class="hit"><title>{esc(name)}: median speedup {pts[th]:.2f}× at {th} threads</title>'
                         f'<circle class="dot {cls}" cx="{x(th):.1f}" cy="{y(pts[th]):.1f}" r="5"/></g>')
        last = ths[-1]
        parts.append(f'<text class="value" x="{x(last) + 10:.1f}" y="{y(pts[last]) + 4:.1f}">{esc(name)}</text>')
    parts.append('</svg>')
    return '\n'.join(parts)


# --------------------------------------------------------------------------
# page
# --------------------------------------------------------------------------
CSS = """
:root {
  /* Layout: single reading column, wide figures may scroll inside their own box */
  --bg: #f7f8fa; --surface: #fdfdfc; --fg: #14171c; --fg2: #4d5560; --muted: #7d858f;
  --rule: #dfe2e6; --axis: #b9bec5; --accent: #2a78d6;
  --s1: #2a78d6; --s2: #eb6834; --up: #d03b3b; --down: #2a78d6; --neutral: #f0efec;
  --good: #0f7a2d; --warn: #9a6200; --crit: #b42828; --chip: #eef1f5;
  --font-body: "Inter", system-ui, -apple-system, "Segoe UI", sans-serif;
  --font-head: "Space Grotesk", "Inter", system-ui, sans-serif;
  --font-mono: "JetBrains Mono", ui-monospace, "SF Mono", Menlo, monospace;
}
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) {
  --bg: #111316; --surface: #1a1c1f; --fg: #eceef1; --fg2: #b9bfc7; --muted: #8a919a;
  --rule: #2b2f34; --axis: #3d4248; --accent: #3987e5;
  --s1: #3987e5; --s2: #d95926; --up: #e66767; --down: #3987e5; --neutral: #383835;
  --good: #3fbf62; --warn: #e0a43a; --crit: #ef7070; --chip: #23272c; color-scheme: dark; } }
:root[data-theme="dark"] {
  --bg: #111316; --surface: #1a1c1f; --fg: #eceef1; --fg2: #b9bfc7; --muted: #8a919a;
  --rule: #2b2f34; --axis: #3d4248; --accent: #3987e5;
  --s1: #3987e5; --s2: #d95926; --up: #e66767; --down: #3987e5; --neutral: #383835;
  --good: #3fbf62; --warn: #e0a43a; --crit: #ef7070; --chip: #23272c; color-scheme: dark; }
body { background: var(--bg); color: var(--fg); font: 15px/1.55 var(--font-body); }
.wrap { max-width: 980px; margin: 0 auto; padding-block: 32px 64px;
  padding-left: max(16px, env(safe-area-inset-left, 0px));
  padding-right: max(16px, env(safe-area-inset-right, 0px)); display: grid; gap: 40px; }
header { display: grid; gap: 10px; }
.eyebrow { font: 600 12px/1 var(--font-mono); letter-spacing: .08em; text-transform: uppercase; color: var(--muted); }
h1 { font: 600 34px/1.15 var(--font-head); margin: 0; text-wrap: balance; }
h2 { font: 600 22px/1.25 var(--font-head); margin: 0; text-wrap: balance; }
h3 { font: 600 16px/1.3 var(--font-head); margin: 0; }
p { margin: 0; max-width: 68ch; color: var(--fg2); }
p strong, li strong { color: var(--fg); }
section { display: grid; gap: 14px; min-width: 0; }
.lede { font-size: 17px; color: var(--fg2); }
.stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 12px; }
.stat { background: var(--surface); border: 1px solid var(--rule); border-radius: 10px; padding: 14px 16px; display: grid; gap: 4px; }
.stat .v { font: 600 26px/1.1 var(--font-head); }
.stat .k { font-size: 13px; color: var(--muted); }
.figure { background: var(--surface); border: 1px solid var(--rule); border-radius: 10px; padding: 16px; overflow-x: auto; min-width: 0; }
.legend { display: flex; flex-wrap: wrap; gap: 16px; font-size: 13px; color: var(--fg2); margin-bottom: 8px; }
.legend span::before { content: ""; display: inline-block; width: 12px; height: 12px; border-radius: 3px; margin-right: 6px; vertical-align: -1px; background: var(--c); }
.chart { width: 100%; min-width: 640px; height: auto; display: block; }
.chart-sm { min-width: 360px; max-width: 560px; }
.chart text { font: 12px var(--font-body); }
.chart .label { fill: var(--fg2); }
.chart .tick { fill: var(--muted); font-variant-numeric: tabular-nums; }
.chart .value { fill: var(--fg); font-variant-numeric: tabular-nums; }
.chart .grid { stroke: var(--rule); stroke-width: 1; }
.chart .axis { stroke: var(--axis); stroke-width: 1.5; }
.chart .bar-up { fill: var(--up); }
.chart .bar-down { fill: var(--down); }
.chart .s1 { fill: var(--s1); } .chart .s2 { fill: var(--s2); }
.chart .s1-stroke { stroke: var(--s1); } .chart .s2-stroke { stroke: var(--s2); }
.chart .line { fill: none; stroke-width: 2; }
.chart .dot { stroke: var(--surface); stroke-width: 2; }
.chart .ideal { fill: none; stroke: var(--axis); stroke-dasharray: 4 4; stroke-width: 1.5; }
.chart .hit-area { fill: transparent; }
.chart .hit:hover .hit-area { fill: var(--chip); }
.tablewrap { overflow-x: auto; border: 1px solid var(--rule); border-radius: 10px; background: var(--surface); min-width: 0; }
table { border-collapse: collapse; width: 100%; font-size: 13px; }
th, td { padding: 7px 10px; text-align: left; border-bottom: 1px solid var(--rule); vertical-align: top; }
th { font-weight: 600; color: var(--fg2); background: var(--chip); position: sticky; top: 0; }
td.n, th.n { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
tr:last-child td { border-bottom: 0; }
code, .mono { font: 12.5px var(--font-mono); }
.uc { font: 12.5px var(--font-mono); word-break: break-word; }
.pill { display: inline-block; padding: 1px 8px; border-radius: 999px; font-size: 12px; font-weight: 600; white-space: nowrap; background: var(--chip); }
.pill.sw { color: var(--crit); } .pill.cfg { color: var(--warn); } .pill.py { color: var(--accent); }
.pill.gone { color: var(--good); } .pill.fast { color: var(--good); }
ul { margin: 0; padding-left: 20px; color: var(--fg2); display: grid; gap: 6px; max-width: 72ch; }
details { background: var(--surface); border: 1px solid var(--rule); border-radius: 10px; padding: 12px 16px; }
details summary { cursor: pointer; font-weight: 600; }
details[open] summary { margin-bottom: 10px; }
.note { font-size: 13px; color: var(--muted); }
a { color: var(--accent); }
:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
@media (max-width: 560px) { h1 { font-size: 27px; } .stat .v { font-size: 22px; } }
"""


def describe_machine():
    """Host CPU and the Docker VM's CPU and memory limits, for the method section."""
    host = f'{platform.system()} {platform.machine()}, {os.cpu_count()} cores'
    try:
        out = subprocess.run(['docker', 'info', '--format', '{{.NCPU}} {{.MemTotal}}'],
                             capture_output=True, text=True, timeout=30).stdout.split()
        return f'{host}; Docker with {out[0]} CPUs and {int(out[1]) / 2**30:.1f} GB of memory'
    except Exception:
        return host


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--work', default=os.environ.get('METPLUS_TIMING_WORK', 'work'))
    args = p.parse_args()
    rep = os.path.join(os.path.abspath(args.work), 'report')
    summary = json.load(open(os.path.join(rep, 'summary.json')))
    rows = json.load(open(os.path.join(rep, 'use_cases.json')))
    rows_o2 = {}
    if os.path.exists(os.path.join(rep, 'use_cases_O2.json')):
        rows_o2 = {r['key']: r for r in json.load(open(os.path.join(rep, 'use_cases_O2.json')))}
    cfg = {r['key']: r for r in load_csv(os.path.join(rep, 'config_diff.csv'))}
    base, test = summary['base'], summary['test']
    machine = describe_machine()
    findings = ''
    fpath = os.path.join(rep, 'findings.html')
    if os.path.exists(fpath):
        findings = open(fpath).read()

    paired = [r for r in rows if r['n_pairs'] > 0 and r['ratio']]
    flagged = [r for r in paired if r['class'] in ('regressed', 'improved') or
               rows_o2.get(r['key'], {}).get('class') in ('regressed', 'improved')]

    def classify_cause(r):
        key = r['key']
        o2 = rows_o2.get(key)
        conf = int(cfg.get(key, {}).get('conf_lines_changed') or 0)
        if not r['top_tool']:
            return 'py', 'Python only'
        o2_ratio = o2.get('ratio') if o2 else None
        if (o2_ratio or r['ratio']) < 0.95:
            return 'fast', 'faster'
        if r['ratio'] >= 1.10 and o2_ratio and o2_ratio < 1.10:
            return 'gone', '-O0 only'
        if r['ratio'] < 1.10 and not (o2_ratio and o2_ratio >= 1.10):
            return 'gone', 'small'
        if conf:
            return 'cfg', 'config changed'
        return 'sw', 'MET software'

    # ---- regressions table
    reg_rows = []
    for r in sorted(flagged, key=lambda r: -r['ratio']):
        o2 = rows_o2.get(r['key'], {})
        cls, label = classify_cause(r)
        c = cfg.get(r['key'], {})
        reg_rows.append(
            f'<tr><td class="uc">{esc(r["key"])}</td>'
            f'<td><span class="pill {cls}">{esc(label)}</span></td>'
            f'<td class="n">{fmt_s(r["base_s"])}</td><td class="n">{fmt_s(r["test_s"])}</td>'
            f'<td class="n">{fmt_x(r["ratio"])}</td>'
            f'<td class="n">{fmt_x(r["ratio_min"])}–{fmt_x(r["ratio_max"])}</td>'
            f'<td class="n">{r["n_pairs"]}</td>'
            f'<td class="mono">{esc(r["top_tool"] or "–")} {fmt_x(r["top_tool_ratio"]) if r["top_tool_ratio"] else ""}</td>'
            f'<td class="n">{fmt_x(o2.get("ratio"))}</td>'
            f'<td class="n">{esc(c.get("conf_lines_changed", "–"))}</td></tr>')

    # ---- tools chart (top 14 by time)
    tools = [t for t in summary['tools'] if t['tool'] not in ('ioda2nc',)][:14]
    tool_items = [{'name': t['tool'], 'base': t['base_s'], 'test': t['test_s']} for t in tools]
    tool_rows = ''.join(
        f'<tr><td class="mono">{esc(t["tool"])}</td><td class="n">{t["use_cases"]}</td>'
        f'<td class="n">{t["calls_base"]}</td><td class="n">{fmt_s(t["base_s"])}</td>'
        f'<td class="n">{fmt_s(t["test_s"])}</td><td class="n">{fmt_x(t["ratio"])}</td></tr>'
        for t in summary['tools'])
    tools_o2 = {t['tool']: t for t in summary.get('tools_o2', [])}

    # ---- O2
    o2 = summary.get('o2')
    o2_html = ''
    if o2:
        cmp_ = o2.get('compare', {})
        o2_tools = ''.join(
            f'<tr><td class="mono">{esc(t["tool"])}</td><td class="n">{t["use_cases"]}</td>'
            f'<td class="n">{fmt_s(t["base_s"])}</td><td class="n">{fmt_s(t["test_s"])}</td>'
            f'<td class="n">{fmt_x(t["ratio"])}</td></tr>'
            for t in summary.get('tools_o2', [])[:16])
        o2_html = f"""
<section id="o2">
  <h2>Optimized builds (-O2)</h2>
  <p>Both released images compile MET without any optimization flag. Rebuilding the same MET tags with <code>-O2</code> inside the same images (same libraries, compiler, and configure options) changes absolute runtimes far more than the version change does.</p>
  <div class="stats">
    <div class="stat"><span class="v">{o2[base]['geomean_speedup']:.2f}×</span><span class="k">{esc(base)}: geometric-mean speedup from -O2 ({o2[base]['n']} use cases)</span></div>
    <div class="stat"><span class="v">{o2[test]['geomean_speedup']:.2f}×</span><span class="k">{esc(test)}: geometric-mean speedup from -O2 ({o2[test]['n']} use cases)</span></div>
    <div class="stat"><span class="v">{fmt_s(o2[base]['sum_o0_s'])} → {fmt_s(o2[base]['sum_o2_s'])}</span><span class="k">{esc(base)} summed runtime, -O0 → -O2</span></div>
    <div class="stat"><span class="v">{fmt_x(cmp_.get('geomean_ratio'))}</span><span class="k">{esc(test)} / {esc(base)} at -O2, geometric mean ({cmp_.get('n', 0)} use cases)</span></div>
  </div>
  <h3>Per MET tool at -O2</h3>
  <div class="tablewrap"><table><thead><tr><th>Tool</th><th class="n">Use cases</th><th class="n">{esc(base)}</th><th class="n">{esc(test)}</th><th class="n">Ratio</th></tr></thead><tbody>{o2_tools}</tbody></table></div>
</section>"""

    # ---- OMP
    omp = summary.get('omp')
    omp_html = ''
    if omp:
        threads = omp['threads']
        series = {}
        table = []
        for ver in (base, test):
            pts = {}
            for th in threads:
                vals = [r.get(f'speedup_t{th}') for r in omp['rows']
                        if r['version'] == ver and r.get(f'speedup_t{th}')
                        and r.get('baseline') == 'isolated']
                if vals:
                    vals.sort()
                    pts[th] = vals[len(vals) // 2]
            series[ver] = pts
        by_key = {}
        for r in omp['rows']:
            by_key.setdefault(r['key'], {})[r['version']] = r
        n_iso = len({r['key'] for r in omp['rows'] if r.get('baseline') == 'isolated'})
        for key in sorted(by_key, key=lambda k: -(by_key[k].get(base, {}).get('t1_s') or 0)):
            b = by_key[key].get(base, {})
            t = by_key[key].get(test, {})
            cells = ''.join(f'<td class="n">{fmt_x(b.get(f"speedup_t{th}"))}</td>' for th in threads[1:])
            cells += ''.join(f'<td class="n">{fmt_x(t.get(f"speedup_t{th}"))}</td>' for th in threads[1:])
            table.append(f'<tr><td class="uc">{esc(key)}</td><td>{esc(b.get("baseline", ""))}</td>'
                         f'<td class="n">{fmt_s(b.get("t1_s"))}</td>{cells}</tr>')
        heads = ''.join(f'<th class="n">{esc(base)} t{th}</th>' for th in threads[1:]) + \
                ''.join(f'<th class="n">{esc(test)} t{th}</th>' for th in threads[1:])
        tl = [t for t in omp.get('tools', []) if t['version'] == test]
        tl.sort(key=lambda t: -t['t1_s'])
        omp_tool_html = ''
        if tl:
            th_heads = ''.join(f'<th class="n">{th} thr</th>' for th in threads[1:])
            trs = ''.join(
                f'<tr><td class="mono">{esc(t["tool"])}</td><td class="n">{fmt_s(t["t1_s"])}</td>'
                + ''.join(f'<td class="n">{fmt_x(t.get(f"speedup_t{th}"))}</td>' for th in threads[1:])
                + '</tr>' for t in tl)
            omp_tool_html = (f'<h3>Speedup by MET tool ({esc(test)}, {omp.get("n_full", 0)} use cases run at every thread count)</h3>'
                             f'<div class="tablewrap"><table><thead><tr><th>Tool</th><th class="n">Serial time</th>{th_heads}</tr></thead>'
                             f'<tbody>{trs}</tbody></table></div>')
        omp_html = f"""
<section id="openmp">
  <h2>Serial vs OpenMP</h2>
  <p>Use cases dominated by MET tools that contain OpenMP regions were rerun in the released images with <code>OMP_NUM_THREADS</code> set above 1. MET runs single-threaded when the variable is unset, and the METplus use case tests do not set it. Speedup is the serial elapsed time divided by the threaded elapsed time for the whole use case. Runs at 4 and 8 threads had the machine nearly to themselves, so their serial baseline was rerun one pair at a time for the {n_iso} longest cases (<em>isolated</em>); the 2-thread runs and the remaining baselines shared the machine with other runs (<em>suite</em>), which understates their speedup.</p>
  <div class="figure"><div class="legend"><span style="--c: var(--s1)">{esc(base)}</span><span style="--c: var(--s2)">{esc(test)}</span></div>
  <h3 id="omp-title" class="note">Median whole-use-case speedup, {n_iso} use cases with an isolated serial baseline</h3>
  {omp_chart(series, threads, 'omp-title')}</div>
  {omp_tool_html}
  <details><summary>Speedup by use case</summary><div class="tablewrap"><table><thead><tr><th>Use case</th><th>Serial baseline</th><th class="n">{esc(base)} serial</th>{heads}</tr></thead><tbody>{''.join(table)}</tbody></table></div></details>
</section>"""

    # ---- failures / exclusions
    fails = summary.get('failed', [])
    fail_rows = ''.join(f'<tr><td class="uc">{esc(f["key"])}</td><td>{esc(f["base_status"] or "not run")}</td><td>{esc(f["test_status"] or "not run")}</td></tr>' for f in fails)

    s = summary
    classes = s['classes']
    generated = datetime.datetime.now().strftime('%Y-%m-%d %H:%M')
    page = f"""<title>METplus Runtime Study</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600&family=JetBrains+Mono:wght@400;600&family=Space+Grotesk:wght@600&display=swap">
<style>{CSS}</style>
<div class="wrap">
<header>
  <span class="eyebrow">METplus use case timing</span>
  <h1>METplus {esc(test)} vs {esc(base)} runtime</h1>
  <p class="lede">Every CI-enabled METplus use case was run in the released <code>dtcenter/metplus:{esc(base)}</code> and <code>dtcenter/metplus:{esc(test)}</code> images, both versions side by side at the same moment, repeated to get a median. Each MET tool call was timed separately, so a slowdown can be pinned to a tool, to METplus/Python, or to a configuration change.</p>
</header>

<section id="summary">
  <div class="stats">
    <div class="stat"><span class="v">{fmt_x(s['geomean_ratio'])}</span><span class="k">geometric-mean ratio {esc(test)} / {esc(base)}, {s['n_use_cases_paired']} use cases</span></div>
    <div class="stat"><span class="v">{fmt_s(s['sum_base_s'])} → {fmt_s(s['sum_test_s'])}</span><span class="k">summed serial runtime of those use cases</span></div>
    <div class="stat"><span class="v">{classes.get('regressed', 0)} / {classes.get('improved', 0)}</span><span class="k">use cases consistently slower / faster (≥10% and ≥2 s in every pair)</span></div>
    <div class="stat"><span class="v">+{s['nontool_delta_median_s']:.2f} s</span><span class="k">median extra time outside MET tools per use case (METplus and Python startup)</span></div>
  </div>
  {findings}
</section>

<section id="ratios">
  <h2>Use cases that changed</h2>
  <p>Bars show the median of the paired ratios on a log scale; red is slower in {esc(test)}, blue is faster. The {classes.get('overhead', 0)} use cases whose runtime moved by less than 2 s and the {classes.get('similar', 0)} with smaller or inconsistent changes are left out. Hover a bar for times and the tool that accounts for most of the change.</p>
  <div class="figure"><div class="legend"><span style="--c: var(--up)">slower in {esc(test)}</span><span style="--c: var(--down)">faster in {esc(test)}</span></div>
  <h3 id="ratio-title" class="note">{esc(test)} elapsed / {esc(base)} elapsed, median of paired runs</h3>
  {ratio_chart(flagged, 'ratio-title')}</div>
  <details open><summary>Table: changed use cases with attribution</summary>
  <p class="note">Cause: <strong>MET software</strong> = slower at -O2 too with no use case config change; <strong>config changed</strong> = the use case .conf or its scripts changed between the tags, so the work differs; <strong>-O0 only</strong> = the difference disappears when MET is built with -O2; <strong>Python only</strong> = no MET tool time involved (UserScript / conda environment).</p>
  <div class="tablewrap"><table><thead><tr><th>Use case</th><th>Cause</th><th class="n">{esc(base)}</th><th class="n">{esc(test)}</th><th class="n">Ratio</th><th class="n">Pair range</th><th class="n">Pairs</th><th>Main tool (ratio)</th><th class="n">Ratio at -O2</th><th class="n">Conf lines changed</th></tr></thead>
  <tbody>{''.join(reg_rows)}</tbody></table></div></details>
</section>

<section id="tools">
  <h2>Time by MET tool</h2>
  <p>Each MET executable was wrapped so every call was timed. Totals sum the per-use-case medians over the {s['n_use_cases_paired']} use cases that ran in both versions.</p>
  <div class="figure"><div class="legend"><span style="--c: var(--s1)">{esc(base)}</span><span style="--c: var(--s2)">{esc(test)}</span></div>
  <h3 id="tools-title" class="note">Summed median time per MET tool (top 14), released -O0 images</h3>
  {paired_bars(tool_items, base, test, 'tools-title')}</div>
  <details><summary>All tools</summary><div class="tablewrap"><table><thead><tr><th>Tool</th><th class="n">Use cases</th><th class="n">Calls</th><th class="n">{esc(base)}</th><th class="n">{esc(test)}</th><th class="n">Ratio</th></tr></thead><tbody>{tool_rows}</tbody></table></div></details>
</section>
{o2_html}
{omp_html}
<section id="excluded">
  <h2>Not compared</h2>
  <p>These use cases failed in at least one run or could not be paired. Out-of-memory (oom) failures mean the Docker memory limit was too small. Use cases disabled in CI or needing a database are skipped by default and do not appear here.</p>
  <div class="tablewrap"><table><thead><tr><th>Use case</th><th>{esc(base)}</th><th>{esc(test)}</th></tr></thead><tbody>{fail_rows}</tbody></table></div>
</section>

<section id="method">
  <h2>Method</h2>
  <ul>
    <li><strong>Images.</strong> <code>dtcenter/metplus:{esc(base)}</code> and <code>dtcenter/metplus:{esc(test)}</code>, with each release's own sample data images and conda environment images, assembled the way that release's CI does it (<code>.github/actions/run_tests/Dockerfile.run*</code>).</li>
    <li><strong>Commands.</strong> Each version's own <code>.github/jobs/get_use_case_commands.py</code> produced its use case commands, including <code>test_settings.conf</code> and <code>ci_overrides.conf</code>. Use cases were matched by category and name (land_surface = land).</li>
    <li><strong>Pairing.</strong> Each use case ran in both versions at the same moment in fresh containers, so both sides saw the same machine load; several pairs ran at once under a core and memory budget. Pairs too large for memory ran one version after the other. The reported ratio is the median over pairs.</li>
    <li><strong>Timing.</strong> Wall-clock time of <code>run_metplus.py</code> inside the container (startup excluded), child CPU time, cgroup memory and swap peaks, and the duration of every MET tool call through a wrapper placed via <code>MET_BIN_DIR</code>.</li>
    <li><strong>Machine.</strong> {esc(machine)}. The images are amd64 only; on other architectures they run under emulation, which inflates absolute times roughly 2× equally for both versions.</li>
    <li><strong>-O2.</strong> MET was rebuilt in each image with MET's own <code>build_met_docker.sh</code>, changing only <code>CFLAGS</code> in <code>development.docker</code> to add <code>-O2</code>.</li>
    <li><strong>Config diff.</strong> Non-comment lines changed between the <code>v{esc(base)}</code> and <code>v{esc(test)}</code> tags in each use case's .conf files and companion directory; input data compared by file name and size.</li>
  </ul>
  <p class="note">Generated {esc(generated)} by <code>make_report.py</code> from <code>results.jsonl</code> ({s['n_pairs_total']} paired runs). Median run-to-run variation of a single use case's absolute time was {100 * (s.get('median_cv') or 0):.0f}%; the paired ratios vary far less.</p>
</section>
</div>
"""
    out = os.path.join(rep, 'index.html')
    with open(out, 'w') as handle:
        handle.write(page)
    print(f'wrote {out}')


if __name__ == '__main__':
    main()
