#!/usr/bin/env python3
"""Runs inside a METplus timing container (baked in at /timing/timer.py).

Runs the use case command in $TIMING_CMD through bash, then prints one line
starting with @@TIMING@@ followed by a JSON record with the wall-clock time,
child CPU time, cgroup memory/swap peaks, per-MET-tool timings recorded by the
/timing/shim wrappers, and a short summary of the METplus log and output.
"""
import json
import os
import resource
import shutil
import subprocess
import sys
import time

TOOL_LOG = os.environ.setdefault('TIMING_TOOL_LOG', '/tmp/met_tool_times.log')


def read(path):
    try:
        with open(path) as handle:
            return handle.read().strip()
    except OSError:
        return None


def kv(text):
    out = {}
    for line in (text or '').splitlines():
        parts = line.split()
        if len(parts) == 2:
            try:
                out[parts[0]] = int(parts[1])
            except ValueError:
                pass
    return out


def output_base(cmd):
    for token in cmd.split():
        if token.startswith('config.OUTPUT_BASE='):
            return token.split('=', 1)[1]
    return None


def summarize_output(base):
    info = {'n_files': 0, 'bytes': 0, 'log_errors': 0, 'log_warnings': 0,
            'error_lines': []}
    if not base or not os.path.isdir(base):
        return info
    for root, _, files in os.walk(base):
        for name in files:
            path = os.path.join(root, name)
            try:
                info['bytes'] += os.path.getsize(path)
                info['n_files'] += 1
            except OSError:
                pass
    log = os.path.join(base, 'logs', 'metplus.log')
    try:
        with open(log, errors='replace') as handle:
            for line in handle:
                if ' ERROR: ' in line:
                    info['log_errors'] += 1
                    if len(info['error_lines']) < 15:
                        info['error_lines'].append(line.strip()[:400])
                elif ' WARNING: ' in line:
                    info['log_warnings'] += 1
    except OSError:
        pass
    return info


def tool_times():
    tools = []
    try:
        with open(TOOL_LOG) as handle:
            for line in handle:
                parts = line.split()
                if len(parts) == 4:
                    name, start, end, rc = parts
                    tools.append([name, round(float(end) - float(start), 3),
                                  int(rc)])
    except OSError:
        pass
    return tools


def main():
    cmd = os.environ['TIMING_CMD']
    python3 = shutil.which('python3')
    start_wall = time.time()
    start = time.monotonic()
    proc = subprocess.run(['bash', '-c', cmd])
    elapsed = time.monotonic() - start
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    record = {
        'rc': proc.returncode,
        'elapsed': round(elapsed, 3),
        'start': start_wall,
        'user': round(usage.ru_utime, 3),
        'sys': round(usage.ru_stime, 3),
        'max_rss_mb': round(usage.ru_maxrss / 1024, 1),
        'cg_mem_peak_mb': None,
        'cg_swap_peak_mb': None,
        'cg_mem_events': kv(read('/sys/fs/cgroup/memory.events')),
        'cg_cpu': kv(read('/sys/fs/cgroup/cpu.stat')),
        'python3': python3,
        'omp_num_threads': os.environ.get('OMP_NUM_THREADS'),
        'tools': tool_times(),
    }
    for key, path in (('cg_mem_peak_mb', '/sys/fs/cgroup/memory.peak'),
                      ('cg_swap_peak_mb', '/sys/fs/cgroup/memory.swap.peak')):
        value = read(path)
        if value and value.isdigit():
            record[key] = round(int(value) / 2**20, 1)
    record.update(summarize_output(output_base(cmd)))
    sys.stdout.flush()
    print('@@TIMING@@ ' + json.dumps(record), flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
