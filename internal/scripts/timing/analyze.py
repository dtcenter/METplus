#!/usr/bin/env python3
"""Aggregate metplus_timing.py results into tables for the report.

Reads the JSONL results written by `metplus_timing.py run` and writes, under
--out (default work/report):

  use_cases.csv   per use case and thread count: medians, spread, paired
                  ratio test/base, per-tool attribution, classification
  tools.csv       per MET tool: summed median time in each version
  overhead.csv    per use case: time outside MET tools (METplus, Python)
  o2.csv          per use case: -O0 vs -O2 for each version (if available)
  omp.csv         per use case: elapsed by OMP_NUM_THREADS (if available)
  summary.json    headline numbers used by the HTML report

Classification (threads=1, paired repeats):
  regressed  median ratio >= 1.10, median delta >= 2 s, every pair > 1.0
  improved   median ratio <= 0.91, median delta <= -2 s, every pair < 1.0
  overhead   |delta| < 2 s (dominated by fixed startup costs)
  similar    otherwise
"""
import argparse
import collections
import csv
import json
import math
import os
import statistics

HERE = os.path.dirname(os.path.abspath(__file__))


def load(paths):
    latest = {}
    for path in paths:
        if not os.path.exists(path):
            continue
        with open(path) as handle:
            for line in handle:
                if line.strip():
                    rec = json.loads(line)
                    latest[(rec['version'], rec['key'], rec['threads'],
                            rec['rep'])] = rec
    return list(latest.values())


def med(values):
    values = [v for v in values if v is not None]
    return statistics.median(values) if values else None


def geomean(values):
    values = [v for v in values if v and v > 0]
    return math.exp(sum(map(math.log, values)) / len(values)) if values else None


def tool_totals(rec):
    tot = collections.Counter()
    cnt = collections.Counter()
    for name, secs, _ in rec.get('tools', []):
        tot[name] += secs
        cnt[name] += 1
    return tot, cnt


def classify(row):
    r, d = row['ratio'], row['delta_s']
    if r is None or d is None:
        return 'incomplete'
    if abs(d) < 2:
        return 'overhead'
    if r >= 1.10 and d >= 2 and row['ratio_min'] > 1.0:
        return 'regressed'
    if r <= 0.91 and d <= -2 and row['ratio_max'] < 1.0:
        return 'improved'
    return 'similar'


def compare(recs, base, test, threads=1):
    """Per use case comparison of two versions at one thread count."""
    by = collections.defaultdict(lambda: collections.defaultdict(dict))
    status = collections.defaultdict(lambda: collections.defaultdict(list))
    for rec in recs:
        if rec['threads'] != threads or rec['version'] not in (base, test):
            continue
        status[rec['key']][rec['version']].append(rec['status'])
        if rec['status'] == 'ok':
            by[rec['key']][rec['version']][rec['rep']] = rec
    rows = []
    for key in sorted(set(by) | set(status)):
        b, t = by[key].get(base, {}), by[key].get(test, {})
        bt = [r['elapsed'] for r in b.values()]
        tt = [r['elapsed'] for r in t.values()]
        ratios = [t[k]['elapsed'] / b[k]['elapsed'] for k in set(b) & set(t)
                  if b[k]['elapsed'] > 0]
        row = {
            'key': key, 'category': key.split(':')[0], 'name': key.split(':')[1],
            'n_base': len(bt), 'n_test': len(tt), 'n_pairs': len(ratios),
            'base_s': med(bt), 'test_s': med(tt),
            'base_cv': statistics.pstdev(bt) / statistics.mean(bt) if len(bt) > 1 else None,
            'test_cv': statistics.pstdev(tt) / statistics.mean(tt) if len(tt) > 1 else None,
            'ratio': med(ratios),
            'ratio_min': min(ratios) if ratios else None,
            'ratio_max': max(ratios) if ratios else None,
            'base_status': ','.join(sorted(set(status[key].get(base, [])))),
            'test_status': ','.join(sorted(set(status[key].get(test, [])))),
            'base_rss_mb': max((r.get('max_rss_mb') or 0 for r in b.values()), default=None),
            'test_rss_mb': max((r.get('max_rss_mb') or 0 for r in t.values()), default=None),
            'swap_mb': max([r.get('cg_swap_peak_mb') or 0 for r in list(b.values()) + list(t.values())] or [0]),
            'sequential': any(r.get('sequential') or r.get('exclusive')
                              for r in list(b.values()) + list(t.values())),
        }
        row['delta_s'] = (row['test_s'] - row['base_s']
                          if row['base_s'] is not None and row['test_s'] is not None else None)
        # attribution: per tool median total time in each version
        tools = collections.defaultdict(lambda: {'base': [], 'test': [],
                                                 'n_base': 0, 'n_test': 0})
        nontool = {'base': [], 'test': []}
        for side, runs in (('base', b), ('test', t)):
            for r in runs.values():
                tot, cnt = tool_totals(r)
                for name in tot:
                    tools[name][side].append(tot[name])
                    tools[name]['n_' + side] = cnt[name]
                nontool[side].append(r['elapsed'] - sum(tot.values()))
        attrib = []
        for name, v in tools.items():
            mb, mt = med(v['base']) or 0.0, med(v['test']) or 0.0
            attrib.append((mt - mb, name, mb, mt, v['n_base'], v['n_test']))
        attrib.sort(key=lambda a: -abs(a[0]))
        row['tools'] = [{'tool': a[1], 'base_s': round(a[2], 2),
                         'test_s': round(a[3], 2), 'delta_s': round(a[0], 2),
                         'calls_base': a[4], 'calls_test': a[5]} for a in attrib]
        row['nontool_base_s'] = med(nontool['base'])
        row['nontool_test_s'] = med(nontool['test'])
        top = attrib[0] if attrib else None
        row['top_tool'] = top[1] if top else ''
        row['top_tool_delta_s'] = round(top[0], 2) if top else None
        row['top_tool_ratio'] = (round(top[3] / top[2], 2)
                                 if top and top[2] > 0 else None)
        row['class'] = classify(row)
        rows.append(row)
    return rows


def tool_table(rows):
    agg = collections.defaultdict(lambda: {'base': 0.0, 'test': 0.0,
                                           'calls_base': 0, 'calls_test': 0,
                                           'use_cases': 0})
    for row in rows:
        if row['n_pairs'] == 0:
            continue
        for t in row['tools']:
            a = agg[t['tool']]
            a['base'] += t['base_s']
            a['test'] += t['test_s']
            a['calls_base'] += t['calls_base']
            a['calls_test'] += t['calls_test']
            a['use_cases'] += 1
    out = []
    for name, a in agg.items():
        out.append({'tool': name, 'use_cases': a['use_cases'],
                    'calls_base': a['calls_base'], 'calls_test': a['calls_test'],
                    'base_s': round(a['base'], 1), 'test_s': round(a['test'], 1),
                    'ratio': round(a['test'] / a['base'], 3) if a['base'] else None})
    out.sort(key=lambda r: -max(r['base_s'], r['test_s']))
    return out


def write_csv(path, rows, cols):
    with open(path, 'w', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=cols, extrasaction='ignore')
        writer.writeheader()
        for row in rows:
            writer.writerow({c: (round(row[c], 4) if isinstance(row.get(c), float)
                                 else row.get(c)) for c in cols})


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--work', default=os.environ.get('METPLUS_TIMING_WORK', 'work'))
    p.add_argument('--base', default='6.2.1')
    p.add_argument('--test', default='13.0.0-rc1')
    p.add_argument('--out')
    args = p.parse_args()
    work = os.path.abspath(args.work)
    out = args.out or os.path.join(work, 'report')
    os.makedirs(out, exist_ok=True)
    base, test = args.base, args.test
    base_o2, test_o2 = f'{base}-O2', f'{test}-O2'

    recs = load([os.path.join(work, 'results.jsonl')])
    recs_o2 = load([os.path.join(work, 'results_O2.jsonl')])
    summary = {'base': base, 'test': test}

    rows = compare(recs, base, test, threads=1)
    cols = ['key', 'category', 'name', 'class', 'n_pairs', 'base_s', 'test_s',
            'delta_s', 'ratio', 'ratio_min', 'ratio_max', 'base_cv', 'test_cv',
            'top_tool', 'top_tool_delta_s', 'top_tool_ratio', 'nontool_base_s',
            'nontool_test_s', 'base_rss_mb', 'test_rss_mb', 'swap_mb',
            'sequential', 'base_status', 'test_status']
    write_csv(os.path.join(out, 'use_cases.csv'), rows, cols)
    with open(os.path.join(out, 'use_cases.json'), 'w') as handle:
        json.dump(rows, handle, indent=1)

    paired = [r for r in rows if r['n_pairs'] > 0]
    summary['n_use_cases_paired'] = len(paired)
    summary['n_pairs_total'] = sum(r['n_pairs'] for r in paired)
    summary['sum_base_s'] = sum(r['base_s'] for r in paired)
    summary['sum_test_s'] = sum(r['test_s'] for r in paired)
    summary['geomean_ratio'] = geomean([r['ratio'] for r in paired])
    summary['median_cv'] = med([r['base_cv'] for r in paired if r['base_cv'] is not None] +
                               [r['test_cv'] for r in paired if r['test_cv'] is not None])
    summary['classes'] = collections.Counter(r['class'] for r in rows)
    summary['nontool_delta_median_s'] = med(
        [r['nontool_test_s'] - r['nontool_base_s'] for r in paired
         if r['nontool_base_s'] is not None and r['nontool_test_s'] is not None])
    summary['failed'] = [
        {'key': r['key'], 'base_status': r['base_status'],
         'test_status': r['test_status']}
        for r in rows if r['n_pairs'] == 0 or 'oom' in r['base_status'] + r['test_status']
        or 'failed' in r['base_status'] + r['test_status']]

    tools = tool_table(rows)
    write_csv(os.path.join(out, 'tools.csv'), tools,
              ['tool', 'use_cases', 'calls_base', 'calls_test', 'base_s',
               'test_s', 'ratio'])
    summary['tools'] = tools

    # -O0 (released images) vs -O2 rebuilds of the same MET tags
    if recs_o2:
        both = recs + recs_o2
        o2rows = []
        for ver, ver_o2 in ((base, base_o2), (test, test_o2)):
            for r in compare(both, ver, ver_o2, threads=1):
                if r['n_pairs'] == 0:
                    continue
                o2rows.append({'version': ver, 'key': r['key'],
                               'o0_s': r['base_s'], 'o2_s': r['test_s'],
                               'speedup': (r['base_s'] / r['test_s']
                                           if r['test_s'] else None)})
        write_csv(os.path.join(out, 'o2.csv'), o2rows,
                  ['version', 'key', 'o0_s', 'o2_s', 'speedup'])
        rows_o2 = compare(recs_o2, base_o2, test_o2, threads=1)
        write_csv(os.path.join(out, 'use_cases_O2.csv'), rows_o2, cols)
        with open(os.path.join(out, 'use_cases_O2.json'), 'w') as handle:
            json.dump(rows_o2, handle, indent=1)
        summary['o2'] = {}
        for ver in (base, test):
            sel = [r for r in o2rows if r['version'] == ver]
            summary['o2'][ver] = {
                'n': len(sel), 'sum_o0_s': sum(r['o0_s'] for r in sel),
                'sum_o2_s': sum(r['o2_s'] for r in sel),
                'geomean_speedup': geomean([r['speedup'] for r in sel])}
        p2 = [r for r in rows_o2 if r['n_pairs'] > 0]
        summary['o2']['compare'] = {
            'n': len(p2), 'sum_base_s': sum(r['base_s'] for r in p2),
            'sum_test_s': sum(r['test_s'] for r in p2),
            'geomean_ratio': geomean([r['ratio'] for r in p2]),
            'classes': collections.Counter(r['class'] for r in rows_o2)}
        summary['tools_o2'] = tool_table(rows_o2)

    # OpenMP: elapsed by thread count for each version. Threaded runs used
    # most of the machine, so the serial baseline comes from runs made one
    # pair at a time (results_omp_t1.jsonl) where available; the serial runs
    # of the main suite shared the machine with up to four other pairs.
    threads = sorted({r['threads'] for r in recs})
    iso = load([os.path.join(work, 'results_omp_t1.jsonl')])
    iso_keys = {r['key'] for r in iso if r['status'] == 'ok'}
    if len(threads) > 1:
        omp = collections.defaultdict(dict)
        for ver in (base, test):
            for th in threads:
                vals = collections.defaultdict(list)
                source = recs
                for r in source:
                    if r['version'] == ver and r['threads'] == th and r['status'] == 'ok':
                        if th == 1 and r['key'] in iso_keys:
                            continue
                        vals[r['key']].append(r['elapsed'])
                if th == 1:
                    for r in iso:
                        if r['version'] == ver and r['status'] == 'ok':
                            vals[r['key']].append(r['elapsed'])
                for key, v in vals.items():
                    omp[(ver, key)][th] = med(v)
        keys_multi = {k for (v, k), d in omp.items() if len(d) > 1}
        omp_rows = []
        for (ver, key), d in sorted(omp.items()):
            if key not in keys_multi or 1 not in d:
                continue
            row = {'version': ver, 'key': key,
                   'baseline': 'isolated' if key in iso_keys else 'suite'}
            for th in threads:
                row[f't{th}_s'] = d.get(th)
                row[f'speedup_t{th}'] = (d[1] / d[th]) if d.get(th) else None
            omp_rows.append(row)
        cols_omp = ['version', 'key', 'baseline'] + [f't{t}_s' for t in threads] + \
                   [f'speedup_t{t}' for t in threads]
        write_csv(os.path.join(out, 'omp.csv'), omp_rows, cols_omp)
        summary['omp'] = {'threads': threads, 'rows': omp_rows}

        # per MET tool: summed median tool time at each thread count over
        # the use cases run at every thread count (isolated baseline for t1)
        full = {k for (v, k), d in omp.items() if all(th in d for th in threads)}
        tool_t = collections.defaultdict(lambda: collections.defaultdict(float))
        for ver in (base, test):
            for th in threads:
                source = iso if th == 1 else recs
                per = collections.defaultdict(lambda: collections.defaultdict(list))
                for r in source:
                    if (r['version'] == ver and r['threads'] == th and r['status'] == 'ok'
                            and r['key'] in full):
                        tot, _ = tool_totals(r)
                        for name, secs in tot.items():
                            per[name][r['key']].append(secs)
                for name, by_key in per.items():
                    tool_t[(ver, name)][th] = sum(med(v) for v in by_key.values())
        tool_rows = []
        for (ver, name), d in sorted(tool_t.items()):
            if d.get(1, 0) < 5:
                continue
            row = {'version': ver, 'tool': name}
            for th in threads:
                row[f't{th}_s'] = round(d.get(th, 0), 1)
                row[f'speedup_t{th}'] = round(d[1] / d[th], 2) if d.get(th) else None
            tool_rows.append(row)
        summary['omp']['tools'] = tool_rows
        summary['omp']['n_full'] = len(full)

    with open(os.path.join(out, 'summary.json'), 'w') as handle:
        json.dump(summary, handle, indent=1, default=str)
    print(json.dumps({k: v for k, v in summary.items()
                      if k not in ('tools', 'tools_o2', 'omp', 'failed')},
                     indent=1, default=str))


if __name__ == '__main__':
    main()
