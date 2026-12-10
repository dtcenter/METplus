#!/usr/bin/env python3
"""Time the METplus use cases in two released METplus Docker images.

Written for dtcenter/METplus#3436.  Uses only the Python standard library
and the docker CLI.  The work directory (--work) defaults to $METPLUS_TIMING_WORK
or ./work.

  prepare  pull the METplus images, the per-category sample data images, and
           the metplus-envs conda images; list each version's use cases with
           that version's own CI helpers; build one run image per
           (version, conda env, setup) combination, mirroring
           .github/actions/run_tests/Dockerfile.run* from that version.
  run      run use cases.  Each task runs the same use case in both versions
           at the same moment (a "pair"), so both sides see the same machine
           load.  Results append to a JSONL file and the command is resumable.
  report   aggregate repeats into medians and paired ratios; write CSV and
           Markdown.

Example (defaults compare 6.2.1 with 13.0.0-rc1):

  ./metplus_timing.py prepare
  ./metplus_timing.py run --repeats 3 --threads 1
  ./metplus_timing.py run --repeats 3 --threads 4 --filter 'GridStat|MODE'
  ./metplus_timing.py report
"""
import argparse
import collections
import concurrent.futures
import hashlib
import json
import os
import random
import re
import statistics
import subprocess
import sys
import threading
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
PLATFORM = 'linux/amd64'
TIMER_MARK = '@@TIMING@@ '
SHIM_DIR = '/timing/shim'

# categories that were renamed between releases, mapped to a common key
CATEGORY_ALIASES = {'land_surface': 'land'}

# use cases that need services this harness does not provide
DEFAULT_EXCLUDE_REQS = ('metviewer',)

print_lock = threading.Lock()


def log(msg):
    with print_lock:
        print(time.strftime('%H:%M:%S'), msg, flush=True)


def sh(cmd, check=True, capture=False, **kw):
    if capture:
        res = subprocess.run(cmd, shell=isinstance(cmd, str), text=True,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             **kw)
    else:
        res = subprocess.run(cmd, shell=isinstance(cmd, str), **kw)
    if check and res.returncode != 0:
        raise RuntimeError(f'command failed ({res.returncode}): {cmd}\n'
                           f'{res.stdout if capture else ""}')
    return res


class Version:
    def __init__(self, tag, work, image=None):
        self.tag = tag                      # e.g. 6.2.1, 13.0.0-rc1, 6.2.1-O2
        self.image = image or f'dtcenter/metplus:{tag}'
        self.data = '.'.join(tag.split('-')[0].split('.')[:2])  # X.Y
        self.work = work

    @property
    def use_case_file(self):
        return os.path.join(self.work, f'use_cases_{self.tag}.json')

    @property
    def images_file(self):
        return os.path.join(self.work, f'run_images_{self.tag}.json')

    def use_cases(self):
        with open(self.use_case_file) as handle:
            return json.load(handle)

    def run_images(self):
        with open(self.images_file) as handle:
            return json.load(handle)

    def data_categories(self):
        url = ('https://hub.docker.com/v2/repositories/dtcenter/metplus-data/'
               f'tags?page_size=100&name={self.data}-')
        with urllib.request.urlopen(url) as resp:
            tags = [r['name'] for r in json.load(resp)['results']]
        return sorted(t.split('-', 1)[1] for t in tags
                      if t.startswith(f'{self.data}-'))

    def data_container(self, category):
        return f'timing-data-{self.data}-{category}'

    def volumes_from(self):
        out = []
        for cat in self.data_categories_cached():
            out += ['--volumes-from', self.data_container(cat)]
        return out

    def data_categories_cached(self):
        path = os.path.join(self.work, f'data_categories_{self.data}.json')
        if not os.path.exists(path):
            with open(path, 'w') as handle:
                json.dump(self.data_categories(), handle)
        with open(path) as handle:
            return json.load(handle)


def use_case_key(uc):
    cat = CATEGORY_ALIASES.get(uc['category'], uc['category'])
    return f"{cat}:{uc['name']}"


def image_key(uc):
    blob = json.dumps([uc['dockerfile'], uc['env_tag'], uc['setup']])
    return hashlib.sha1(blob.encode()).hexdigest()[:8]


# --------------------------------------------------------------------------
# prepare
# --------------------------------------------------------------------------
def cmd_prepare(args, versions):
    for ver in versions:
        if not args.skip_pull and ver.image.startswith('dtcenter/'):
            log(f'pull {ver.image}')
            sh(['docker', 'pull', '-q', '--platform', PLATFORM, ver.image])
        list_use_cases(ver)
        prepare_data(ver, args.skip_pull)
        build_run_images(ver, args.skip_pull, args.rebuild)
    log('prepare complete')


def list_use_cases(ver):
    log(f'list use cases for {ver.tag}')
    res = sh(['docker', 'run', '--rm', '--platform', PLATFORM,
              '-e', 'RUNNER_WORKSPACE=/runner/METplus',
              '-v', f'{HERE}:/tools:ro', ver.image,
              'python3', '/tools/list_use_cases.py'],
             capture=True, check=False)
    if res.returncode:
        raise RuntimeError(res.stdout)
    cases = json.loads(res.stdout[res.stdout.index('['):])
    with open(ver.use_case_file, 'w') as handle:
        json.dump(cases, handle, indent=1)
    log(f'  {len(cases)} use cases')


def prepare_data(ver, skip_pull):
    existing = set(sh(['docker', 'ps', '-a', '--format', '{{.Names}}'],
                      capture=True).stdout.split())
    for cat in ver.data_categories_cached():
        image = f'dtcenter/metplus-data:{ver.data}-{cat}'
        name = ver.data_container(cat)
        if name in existing:
            continue
        if not skip_pull:
            log(f'pull {image}')
            sh(['docker', 'pull', '-q', '--platform', PLATFORM, image])
        sh(['docker', 'create', '--platform', PLATFORM, '--name', name, image],
           capture=True)
        log(f'  created data container {name}')


def build_run_images(ver, skip_pull, rebuild):
    images = {}
    cases = ver.use_cases()
    combos = {}
    for uc in cases:
        combos.setdefault(image_key(uc), uc)
    existing = set(sh(['docker', 'images', '--format',
                       '{{.Repository}}:{{.Tag}}'], capture=True).stdout.split())
    for key, uc in sorted(combos.items(), key=lambda kv: kv[1]['env_tag']):
        tag = run_image_tag(ver, uc)
        images[key] = tag
        if tag in existing and not rebuild:
            continue
        log(f'build {tag} ({uc["dockerfile"]})')
        build_dir = os.path.join(ver.work, 'build', f'{ver.tag}-{key}')
        os.makedirs(build_dir, exist_ok=True)
        dockerfile = sh(['docker', 'run', '--rm', '--platform', PLATFORM,
                         ver.image, 'cat',
                         f'/metplus/METplus/.github/actions/run_tests/'
                         f'{uc["dockerfile"]}'], capture=True).stdout
        # CI builds FROM the metplus-dev branch image; use the release image
        dockerfile = dockerfile.replace('dtcenter/metplus-dev:${METPLUS_IMG_TAG}',
                                        ver.image)
        with open(os.path.join(HERE, 'timer.py')) as handle:
            timer = handle.read()
        with open(os.path.join(build_dir, 'timer.py'), 'w') as handle:
            handle.write(timer)
        with open(os.path.join(build_dir, 'setup.sh'), 'w') as handle:
            # verbatim CI setup line: bashrc PATH edits, METplotpy etc.
            handle.write(uc['setup'] + '\n')
        shim = ('#!/bin/bash\n'
                's=$EPOCHREALTIME\n'
                '/usr/local/bin/@TOOL@ "$@"\n'
                'rc=$?\n'
                'echo "@TOOL@ $s $EPOCHREALTIME $rc" >> "${TIMING_TOOL_LOG:-/tmp/met_tool_times.log}"\n'
                'exit $rc\n')
        with open(os.path.join(build_dir, 'shim.template'), 'w') as handle:
            handle.write(shim)
        dockerfile += (
            '\n# --- added by metplus_timing.py ---\n'
            'COPY timer.py /timing/timer.py\n'
            'COPY shim.template /timing/shim.template\n'
            f'RUN mkdir -p {SHIM_DIR} && cd /usr/local/bin && '
            'for f in *; do [ -f "$f" ] && [ -x "$f" ] || continue; '
            f'sed "s|@TOOL@|$f|g" /timing/shim.template > {SHIM_DIR}/$f; '
            f'chmod +x {SHIM_DIR}/$f; done\n'
            'COPY setup.sh /timing/setup.sh\n'
            'RUN bash -l /timing/setup.sh\n')
        with open(os.path.join(build_dir, 'Dockerfile'), 'w') as handle:
            handle.write(dockerfile)
        cmd = ['docker', 'build', '--platform', PLATFORM, '-t', tag,
               '--build-arg', f'METPLUS_ENV_TAG={uc["env_tag"]}',
               '--build-arg', f'METPLUS_IMG_TAG={ver.tag}', build_dir]
        # pull the env image explicitly rather than with 'docker build --pull'
        env_image = f'dtcenter/metplus-envs:{uc["env_tag"]}'
        if not skip_pull or not sh(['docker', 'image', 'inspect', env_image],
                                   capture=True, check=False).returncode == 0:
            sh(['docker', 'pull', '-q', '--platform', PLATFORM, env_image],
               capture=True, check=False)
        # BuildKit, as CI uses; the legacy builder fails on these images
        # with "no match for platform in manifest"
        res = sh(cmd, capture=True, check=False,
                 env=dict(os.environ, DOCKER_BUILDKIT='1'))
        with open(os.path.join(build_dir, 'build.log'), 'w') as handle:
            handle.write(res.stdout)
        if res.returncode:
            log(f'  BUILD FAILED, see {build_dir}/build.log')
            images[key] = None
    with open(ver.images_file, 'w') as handle:
        json.dump(images, handle, indent=1)


# --------------------------------------------------------------------------
# run
# --------------------------------------------------------------------------
def load_results(paths):
    """Read one JSONL results file, or several separated by commas (for
    reports that compare runs stored in different files)."""
    out = []
    for path in paths.split(','):
        if os.path.exists(path):
            with open(path) as handle:
                for line in handle:
                    line = line.strip()
                    if line:
                        out.append(json.loads(line))
    return out


def run_one(ver, uc, image, threads, rep, args, tag):
    safe = re.sub(r'[^A-Za-z0-9_.-]', '_', use_case_key(uc))
    name = f'tm-{ver.tag}-{safe}-t{threads}-r{rep}-{tag}'[:120]
    log_dir = os.path.join(args.work, 'logs', 'runs', ver.tag)
    os.makedirs(log_dir, exist_ok=True)
    log_path = os.path.join(log_dir, f'{safe}__t{threads}__r{rep}.log')
    command = uc['command']
    if threads != 1:
        # METplus also has an OMP_NUM_THREADS config variable (default 1); it
        # warns when the environment disagrees, and EXIT_IF_WARN in the test
        # settings turns that warning into a failure in 13.0, so set both
        command += f' config.OMP_NUM_THREADS={threads}'
    if not args.no_shim:
        command += f' config.MET_BIN_DIR={SHIM_DIR}'
    cmd = (['docker', 'run', '--name', name, '--platform', PLATFORM,
            '-e', f'OMP_NUM_THREADS={threads}', '-e', f'TIMING_CMD={command}']
           + ver.volumes_from() +
           ['-v', f'{os.path.join(HERE, "timer.py")}:/timing/timer.py:ro'] +
           [image, 'bash', '-lc', '/usr/local/bin/python3 /timing/timer.py'])
    subprocess.run(['docker', 'rm', '-f', name], capture_output=True)
    rec = {'version': ver.tag, 'key': use_case_key(uc),
           'category': uc['category'], 'name': uc['name'],
           'index': uc['index'], 'env_tag': uc['env_tag'], 'image': image,
           'threads': threads, 'rep': rep, 'command': command,
           'log': os.path.relpath(log_path, args.work)}
    start = time.time()
    status = 'ok'
    with open(log_path, 'w') as handle:
        handle.write(' '.join(cmd[:-1]) + ' ...\n')
        handle.flush()
        try:
            proc = subprocess.run(cmd, stdout=handle, stderr=subprocess.STDOUT,
                                  timeout=args.timeout)
            exit_code = proc.returncode
        except subprocess.TimeoutExpired:
            subprocess.run(['docker', 'kill', name], capture_output=True)
            status, exit_code = 'timeout', None
    host_elapsed = time.time() - start
    insp = subprocess.run(['docker', 'inspect', name, '--format',
                           '{{.State.OOMKilled}} {{.State.ExitCode}}'],
                          capture_output=True, text=True).stdout.split()
    subprocess.run(['docker', 'rm', '-f', name], capture_output=True)
    timing = None
    with open(log_path, errors='replace') as handle:
        for line in handle:
            if line.startswith(TIMER_MARK):
                timing = json.loads(line[len(TIMER_MARK):])
    if insp and insp[0] == 'true':
        status = 'oom'
    elif status == 'ok' and (timing is None or timing['rc'] != 0):
        status = 'failed'
    rec.update({'status': status, 'exit_code': exit_code,
                'host_start': start, 'host_elapsed': round(host_elapsed, 3)})
    if timing:
        rec.update(timing)
    return rec


def run_image_tag(ver, uc):
    return f"metplus-timing:{ver.tag}-{uc['env_tag']}-{image_key(uc)}"


def available_run_images(ver):
    """Map image key to tag for run images that exist now, so runs can start
    while other images are still building."""
    have = set(sh(['docker', 'images', '--format', '{{.Repository}}:{{.Tag}}'],
                  capture=True).stdout.split())
    out = {}
    for uc in ver.use_cases():
        tag = run_image_tag(ver, uc)
        out[image_key(uc)] = tag if tag in have else None
    return out


def mem_estimate(rec):
    # cgroup memory.peak includes reclaimable page cache, so admit on the
    # largest child's resident set instead, with headroom
    return rec['max_rss_mb'] * 1.25 + 200


def cmd_run(args, versions):
    results_path = args.results
    done = {}
    for rec in load_results(results_path):
        done[(rec['version'], rec['key'], rec['threads'], rec['rep'])] = rec

    # estimates from earlier runs for memory admission and longest-first order
    # (--seed-results adds another file's runs, matched by use case only, as
    # a fallback for versions that have not run yet, e.g. a rebuilt image)
    def memory_estimates(records, by):
        """Largest measured footprint among successful runs; the whole
        budget only for use cases that were OOM-killed and never succeeded
        (an OOM under contention says little once a clean run exists)."""
        ok, oom = {}, set()
        for rec in records:
            k = by(rec)
            if rec['status'] == 'ok' and rec.get('max_rss_mb'):
                ok[k] = max(ok.get(k, 0), mem_estimate(rec))
            elif rec['status'] == 'oom':
                oom.add(k)
        out = dict(ok)
        for k in oom - set(ok):
            out[k] = args.mem_gb * 1024
        return out

    seed_mem = {}
    seed_time = collections.defaultdict(float)
    if args.seed_results:
        seed_recs = load_results(args.seed_results)
        seed_mem = memory_estimates(seed_recs, lambda r: r['key'])
        for rec in seed_recs:
            if rec.get('elapsed'):
                seed_time[rec['key']] = max(seed_time[rec['key']], rec['elapsed'])

    class Estimates(dict):
        def __missing__(self, vk):
            return seed_mem.get(vk[1], args.default_mem)

    est_mem = Estimates()
    est_time = collections.defaultdict(lambda: 60.0)
    est_time.update(seed_time)
    est_mem.update(memory_estimates(load_results(results_path),
                                    lambda r: (r['version'], r['key'])))
    for rec in done.values():
        if rec.get('elapsed'):
            est_time[rec['key']] = max(est_time[rec['key']], rec['elapsed'])

    by_ver = {}
    images = {}
    for ver in versions:
        cases = {use_case_key(uc): uc for uc in ver.use_cases()}
        by_ver[ver.tag] = cases
        images[ver.tag] = available_run_images(ver)
    keys = set.union(*(set(c) for c in by_ver.values()))
    matched = set.intersection(*(set(c) for c in by_ver.values()))
    if not args.include_unmatched:
        keys = matched
    if args.filter:
        rx = re.compile(args.filter)
        keys = {k for k in keys if rx.search(k)}
    if args.exclude:
        rx = re.compile(args.exclude)
        keys = {k for k in keys if not rx.search(k)}
    excluded = set()
    for k in keys:
        for ver in versions:
            uc = by_ver[ver.tag].get(k)
            if uc and any(r in uc['requirements'] for r in args.exclude_reqs):
                excluded.add(k)
    ci_skipped = set()
    if not args.include_ci_disabled:
        for k in keys:
            for ver in versions:
                uc = by_ver[ver.tag].get(k)
                if uc and uc.get('ci_status', 'enabled') != 'enabled':
                    ci_skipped.add(k)
    keys -= excluded | ci_skipped
    if args.keys_file:
        with open(args.keys_file) as handle:
            wanted = {line.strip() for line in handle if line.strip()}
        keys &= wanted

    tasks = []
    missing = set()
    for rep in range(1, args.repeats + 1):
        for threads in args.threads:
            wave = []
            for k in keys:
                members = []
                # rerun the whole pair if any side is missing (or failed and
                # --retry-failed), so both sides always share the same load
                need = False
                for ver in versions:
                    prev = done.get((ver.tag, k, threads, rep))
                    if k in by_ver[ver.tag] and (prev is None or (
                            args.retry_failed and prev['status'] != 'ok')):
                        need = True
                if not need:
                    continue
                for ver in versions:
                    uc = by_ver[ver.tag].get(k)
                    if uc is None:
                        continue
                    image = images[ver.tag].get(image_key(uc))
                    if image is None:
                        missing.add((ver.tag, k))
                        continue
                    members.append((ver, uc, image))
                if len(members) < len(versions) and not args.include_unmatched:
                    continue
                if members:
                    wave.append((k, threads, rep, members))
            random.Random(f'{args.seed}-{rep}-{threads}').shuffle(wave)
            wave.sort(key=lambda t: -est_time[t[0]])
            tasks.extend(wave)
    log_skip = f'{len(ci_skipped)} disabled or ungrouped in CI'
    log(f'{len(keys)} use cases selected ({len(excluded)} excluded by '
        f'requirement, {log_skip}), {len(tasks)} tasks to run, '
        f'{len(missing)} (version, use case) skipped for missing run image')
    if args.dry_run:
        for t in tasks:
            print(t[2], t[1], t[0], [m[0].tag for m in t[3]])
        return

    out_lock = threading.Lock()
    counter = {'n': 0}

    def need(task):
        """(cores, memory MB, sequential) a task reserves while it runs."""
        k, threads, rep, members = task
        mem = sum(est_mem[(m[0].tag, k)] for m in members)
        cores = threads * len(members)
        if mem > args.mem_gb * 1024 or cores > args.cores:
            # the pair does not fit together: run the versions one after
            # the other, reserving one side's cores and memory
            return threads, max(est_mem[(m[0].tag, k)] for m in members), True
        return cores, mem, False

    def do_task(task, sequential, release_side):
        k, threads, rep, members = task
        tag = '%06x' % random.randrange(16**6)
        if sequential:
            recs = [run_one(ver, uc, image, threads, rep, args, tag)
                    for ver, uc, image in members]
            for rec in recs:
                rec['sequential'] = True
        else:
            def side(ver, uc, image):
                try:
                    return run_one(ver, uc, image, threads, rep, args, tag)
                finally:
                    # hand this side's cores and memory back as soon as it
                    # ends, rather than when its slower partner does
                    release_side(threads, est_mem[(ver.tag, k)])
            with concurrent.futures.ThreadPoolExecutor(len(members)) as pool:
                futs = [pool.submit(side, ver, uc, image)
                        for ver, uc, image in members]
                recs = [f.result() for f in futs]
        with out_lock:
            with open(results_path, 'a') as handle:
                for rec in recs:
                    handle.write(json.dumps(rec) + '\n')
            counter['n'] += 1
            for rec in recs:
                if rec['status'] == 'oom':
                    # killed for memory: run it alone next time
                    est_mem[(rec['version'], k)] = args.mem_gb * 1024
                elif rec.get('max_rss_mb'):
                    est_mem[(rec['version'], k)] = mem_estimate(rec)
            desc = '  '.join(f"{r['version']}={r.get('elapsed', float('nan')):.1f}s"
                             f"/{r['status']}" for r in recs)
            log(f'[{counter["n"]}/{len(tasks)}] r{rep} t{threads} {k}: {desc}')

    # Dispatcher: start the first pending task (longest first) whose cores
    # and memory fit in what is free; a task bigger than the whole budget
    # starts only when nothing else is running. Unlike a fixed worker pool,
    # a big task waiting for memory does not stop smaller ones from starting.
    cond = threading.Condition()
    state = {'cores': 0, 'mem': 0.0, 'running': 0}
    pending = list(tasks)

    def runner(task, cores, mem, sequential):
        held = {'cores': cores, 'mem': mem}

        def release_side(c, m):
            with cond:
                c, m = min(c, held['cores']), min(m, held['mem'])
                held['cores'] -= c
                held['mem'] -= m
                state['cores'] -= c
                state['mem'] -= m
                cond.notify_all()
        try:
            do_task(task, sequential, release_side)
        except Exception as exc:  # keep the dispatcher alive
            log(f'ERROR running {task[0]}: {exc!r}')
        finally:
            with cond:
                state['cores'] -= held['cores']
                state['mem'] -= held['mem']
                state['running'] -= 1
                cond.notify_all()

    threads_started = []
    with cond:
        while pending or state['running']:
            chosen = None
            if state['running'] < args.max_pairs:
                for i, task in enumerate(pending):
                    cores, mem, seq = need(task)
                    fits = (state['cores'] + cores <= args.cores and
                            state['mem'] + mem <= args.mem_gb * 1024)
                    if fits or state['running'] == 0:
                        chosen = (i, cores, mem, seq)
                        break
            if chosen is None:
                cond.wait()
                continue
            i, cores, mem, seq = chosen
            task = pending.pop(i)
            state['cores'] += cores
            state['mem'] += mem
            state['running'] += 1
            th = threading.Thread(target=runner, args=(task, cores, mem, seq),
                                  daemon=True)
            th.start()
            threads_started.append(th)
    log('run complete')


# --------------------------------------------------------------------------
# report
# --------------------------------------------------------------------------
def median(values):
    return statistics.median(values) if values else None


def latest_results(path):
    """Keep the last record for each (version, use case, threads, repeat);
    a retried pair replaces both of its earlier records."""
    latest = {}
    for rec in load_results(path):
        latest[(rec['version'], rec['key'], rec['threads'], rec['rep'])] = rec
    return list(latest.values())


def cmd_report(args, versions):
    recs = latest_results(args.results)
    base, test = versions[0].tag, versions[1].tag
    groups = collections.defaultdict(list)
    for rec in recs:
        groups[(rec['key'], rec['threads'], rec['version'])].append(rec)

    rows = []
    keys = sorted({(r['key'], r['threads']) for r in recs})
    for key, threads in keys:
        row = {'key': key, 'threads': threads}
        pair_ratios = []
        per = {}
        for ver in (base, test):
            runs = groups.get((key, threads, ver), [])
            ok = [r for r in runs if r['status'] == 'ok']
            per[ver] = {r['rep']: r for r in ok}
            times = [r['elapsed'] for r in ok]
            row[f'{ver}_n'] = len(ok)
            row[f'{ver}_fail'] = len(runs) - len(ok)
            row[f'{ver}_status'] = ','.join(sorted({r['status'] for r in runs}))
            row[f'{ver}_median_s'] = median(times)
            row[f'{ver}_min_s'] = min(times) if times else None
            row[f'{ver}_cv'] = (statistics.stdev(times) / statistics.mean(times)
                                if len(times) > 1 else None)
            row[f'{ver}_mem_mb'] = max((r.get('cg_mem_peak_mb') or 0
                                        for r in ok), default=None)
            row[f'{ver}_swap_mb'] = max((r.get('cg_swap_peak_mb') or 0
                                         for r in ok), default=None)
            row[f'{ver}_cpu_s'] = median([r['user'] + r['sys'] for r in ok])
        for rep in set(per[base]) & set(per[test]):
            pair_ratios.append(per[test][rep]['elapsed'] /
                               max(per[base][rep]['elapsed'], 1e-6))
        row['n_pairs'] = len(pair_ratios)
        row['ratio_median'] = median(pair_ratios)
        row['ratio_min'] = min(pair_ratios) if pair_ratios else None
        row['ratio_max'] = max(pair_ratios) if pair_ratios else None
        b, t = row[f'{base}_median_s'], row[f'{test}_median_s']
        row['delta_s'] = (t - b) if b is not None and t is not None else None
        rows.append(row)

    out_csv = os.path.join(args.work, 'summary.csv')
    cols = list(rows[0].keys()) if rows else []
    with open(out_csv, 'w') as handle:
        handle.write(','.join(cols) + '\n')
        for row in rows:
            handle.write(','.join('' if row[c] is None else
                                  (f'{row[c]:.4g}' if isinstance(row[c], float)
                                   else str(row[c])) for c in cols) + '\n')

    # per-tool totals: sum of tool time per run, median over repeats
    tool_rows = collections.defaultdict(lambda: collections.defaultdict(list))
    for (key, threads, ver), runs in groups.items():
        for r in runs:
            if r['status'] != 'ok':
                continue
            tot = collections.Counter()
            for name, secs, _ in r.get('tools', []):
                tot[name] += secs
            for name, secs in tot.items():
                tool_rows[(name, threads)][(ver, key)].append(secs)
    tool_csv = os.path.join(args.work, 'tool_summary.csv')
    with open(tool_csv, 'w') as handle:
        handle.write(f'tool,threads,n_use_cases,{base}_s,{test}_s,ratio\n')
        for (name, threads), per in sorted(tool_rows.items()):
            common = {k for v, k in per if v == base} & \
                     {k for v, k in per if v == test}
            bsum = sum(median(per[(base, k)]) for k in common)
            tsum = sum(median(per[(test, k)]) for k in common)
            ratio = tsum / bsum if bsum else float('nan')
            handle.write(f'{name},{threads},{len(common)},{bsum:.2f},'
                         f'{tsum:.2f},{ratio:.3f}\n')
    log(f'wrote {out_csv} and {tool_csv}')


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--base', default='6.2.1')
    parser.add_argument('--test', default='13.0.0-rc1')
    parser.add_argument('--base-image', help='image for --base; default '
                        'dtcenter/metplus:<base>. Use with a label such as '
                        '--base 6.2.1-O2 --base-image metplus-o2:6.2.1')
    parser.add_argument('--test-image', help='image for --test')
    parser.add_argument('--work', default=os.environ.get('METPLUS_TIMING_WORK', 'work'))
    sub = parser.add_subparsers(dest='cmd', required=True)
    prep = sub.add_parser('prepare')
    prep.add_argument('--skip-pull', action='store_true')
    prep.add_argument('--rebuild', action='store_true')
    run = sub.add_parser('run')
    run.add_argument('--repeats', type=int, default=3)
    run.add_argument('--threads', default='1',
                     type=lambda s: [int(x) for x in s.split(',')])
    run.add_argument('--max-pairs', type=int, default=3)
    run.add_argument('--cores', type=int, default=os.cpu_count())
    run.add_argument('--mem-gb', type=float, default=6.5)
    run.add_argument('--default-mem', type=float, default=600,
                     help='MB assumed per container before it has been measured')
    run.add_argument('--timeout', type=int, default=4 * 3600)
    run.add_argument('--filter')
    run.add_argument('--exclude')
    run.add_argument('--keys-file')
    run.add_argument('--exclude-reqs', default=','.join(DEFAULT_EXCLUDE_REQS),
                     type=lambda s: [x for x in s.split(',') if x])
    run.add_argument('--include-unmatched', action='store_true')
    run.add_argument('--retry-failed', action='store_true')
    run.add_argument('--include-ci-disabled', action='store_true',
                     help='also run use cases disabled or ungrouped in CI')
    run.add_argument('--no-shim', action='store_true')
    run.add_argument('--seed', default='3436')
    run.add_argument('--dry-run', action='store_true')
    run.add_argument('--results')
    run.add_argument('--seed-results',
                     help='results file(s) whose memory and time per use '
                          'case seed the scheduler for versions not run yet')
    rep = sub.add_parser('report')
    rep.add_argument('--results')
    args = parser.parse_args()
    args.work = os.path.abspath(args.work)
    os.makedirs(args.work, exist_ok=True)
    if getattr(args, 'results', None) is None and args.cmd != 'prepare':
        args.results = os.path.join(args.work, 'results.jsonl')
    versions = [Version(args.base, args.work, args.base_image),
                Version(args.test, args.work, args.test_image)]
    {'prepare': cmd_prepare, 'run': cmd_run, 'report': cmd_report}[args.cmd](
        args, versions)


if __name__ == '__main__':
    main()
