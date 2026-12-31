#!/usr/bin/env python3
"""Compare median 'Use Case Tests' job durations between two sets of
testing.yml runs (TSV files written by gh api; see README)."""
import sys, statistics, datetime as dt, collections
def load(files):
    d = collections.defaultdict(list)
    for f in files:
        for line in open(f):
            name, s, e, c = line.rstrip('\n').split('\t')
            if c != 'success' or not s or not e: continue
            p = lambda x: dt.datetime.fromisoformat(x.replace('Z', '+00:00'))
            d[name].append((p(e) - p(s)).total_seconds() / 60)
    return {k: statistics.median(v) for k, v in d.items()}
a_files, b_files = sys.argv[1].split(','), sys.argv[2].split(',')
a, b = load(a_files), load(b_files)
rows = sorted(((b[k] / a[k], k, a[k], b[k]) for k in set(a) & set(b)), reverse=True)
print(f'{"job":55s} {"base_min":>8s} {"test_min":>8s} {"ratio":>6s}')
for r, k, x, y in rows:
    print(f'{k:55s} {x:8.1f} {y:8.1f} {r:6.2f}')
print('only base:', sorted(set(a) - set(b)))
print('only test:', sorted(set(b) - set(a)))
print('sum common: base %.1f h test %.1f h' % (sum(a[k] for k in set(a)&set(b))/60, sum(b[k] for k in set(a)&set(b))/60))
