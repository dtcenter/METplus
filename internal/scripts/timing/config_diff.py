#!/usr/bin/env python3
"""For each use case, report whether its
configuration or input data changed between two METplus releases, so a
runtime change can be classified as a software or configuration difference.

  config  non-comment lines changed (git diff between the two tags) in the
          use case .conf files named on its command line, plus everything in
          the companion directory of the same name (ci_overrides.conf,
          Python scripts, ...)
  data    files added, removed, or resized under the use case's input
          directory, comparing the two releases' metplus-data images
          (name and size only; contents are not hashed)

usage: config_diff.py --repo <METplus clone with tags> [--work work] [--base TAG --test TAG]
writes <work>/report/config_diff.csv
"""
import argparse
import csv
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import metplus_timing as mt  # noqa: E402


def git(repo, *args):
    return subprocess.run(['git', '-C', repo, *args], text=True,
                          capture_output=True).stdout


def changed_lines(repo, a, b, paths):
    out = git(repo, 'diff', '--unified=0', a, b, '--', *paths)
    n, files = 0, set()
    current = None
    for line in out.splitlines():
        if line.startswith('+++ ') or line.startswith('--- '):
            if line.startswith('+++ b/'):
                current = line[6:]
            continue
        if line.startswith('diff --git'):
            current = line.split(' b/')[-1]
            continue
        if line[:1] in '+-':
            text = line[1:].strip()
            if not text or text.startswith('#') or text.startswith('//'):
                continue
            n += 1
            files.add(os.path.basename(current or ''))
    return n, sorted(files)


def data_listing(ver, category):
    """name -> size for every file in one category data container."""
    cats = ver.data_categories_cached()
    if category not in cats:
        return None
    root = f'/data/input/METplus_Data'
    cmd = ['docker', 'run', '--rm', '--platform', mt.PLATFORM,
           '--volumes-from', ver.data_container(category), ver.image,
           'bash', '-c', f'cd {root} && find . -type f -printf "%P\\t%s\\n"']
    res = subprocess.run(cmd, text=True, capture_output=True)
    listing = {}
    for line in res.stdout.splitlines():
        name, _, size = line.partition('\t')
        listing[name] = int(size or 0)
    return listing


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--repo', required=True)
    p.add_argument('--work', default=os.environ.get('METPLUS_TIMING_WORK', 'work'))
    p.add_argument('--base', default='6.2.1')
    p.add_argument('--test', default='13.0.0-rc1')
    args = p.parse_args()
    work = os.path.abspath(args.work)
    base, test = mt.Version(args.base, work), mt.Version(args.test, work)
    tag_a, tag_b = f'v{args.base}', f'v{args.test}'
    cases_a = {mt.use_case_key(u): u for u in base.use_cases()}
    cases_b = {mt.use_case_key(u): u for u in test.use_cases()}

    listings = {}
    rows = []
    for key in sorted(set(cases_a) & set(cases_b)):
        paths = set()
        for uc in (cases_a[key], cases_b[key]):
            for tok in uc['command'].split():
                if tok.endswith('.conf') and '/parm/use_cases/' in tok:
                    rel = tok.split('/METplus/', 1)[1]
                    paths.add(rel)
                    companion = rel[:-5]
                    if git(args.repo, 'ls-tree', '-d', tag_b, companion) or \
                            git(args.repo, 'ls-tree', '-d', tag_a, companion):
                        paths.add(companion)
        n_conf, files = changed_lines(args.repo, tag_a, tag_b, sorted(paths))

        # input data: files under a directory named like the use case
        name = key.split(':', 1)[1]
        cat_a, cat_b = cases_a[key]['category'], cases_b[key]['category']
        for ver, cat in ((base, cat_a), (test, cat_b)):
            if (ver.tag, cat) not in listings:
                listings[(ver.tag, cat)] = data_listing(ver, cat)
        la, lb = listings[(base.tag, cat_a)], listings[(test.tag, cat_b)]
        data_note = 'n/a'
        if la is not None and lb is not None:
            sel = lambda lst: {k: v for k, v in lst.items() if f'/{name}/' in f'/{k}'}
            sa, sb = sel(la), sel(lb)
            if sa or sb:
                added = len(set(sb) - set(sa))
                removed = len(set(sa) - set(sb))
                resized = sum(1 for k in set(sa) & set(sb) if sa[k] != sb[k])
                data_note = ('same' if not (added or removed or resized) else
                             f'+{added} -{removed} ~{resized}')
                data_bytes = (sum(sa.values()), sum(sb.values()))
            else:
                # no directory named for the use case: compare the category
                pre = lambda lst: {k: v for k, v in lst.items()
                                   if k.startswith(('model_applications/', 'met_test/'))}
                sa, sb = pre(la), pre(lb)
                added = len(set(sb) - set(sa))
                removed = len(set(sa) - set(sb))
                resized = sum(1 for k in set(sa) & set(sb) if sa[k] != sb[k])
                data_note = ('category same' if not (added or removed or resized)
                             else f'category +{added} -{removed} ~{resized}')
                data_bytes = (None, None)
        else:
            data_bytes = (None, None)
        rows.append({'key': key, 'conf_lines_changed': n_conf,
                     'conf_files_changed': ' '.join(files),
                     'data_change': data_note,
                     'data_bytes_base': data_bytes[0],
                     'data_bytes_test': data_bytes[1]})

    out = os.path.join(work, 'report', 'config_diff.csv')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, 'w', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f'wrote {out}: {sum(1 for r in rows if r["conf_lines_changed"])} '
          f'of {len(rows)} use cases have config changes, '
          f'{sum(1 for r in rows if r["data_change"] not in ("same", "n/a", "category same"))} data changes')


if __name__ == '__main__':
    main()
