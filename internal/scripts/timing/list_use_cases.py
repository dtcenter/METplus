#!/usr/bin/env python3
"""Run inside a dtcenter/metplus image. Prints one JSON record per use case,
built with that version's own CI helpers (.github/jobs) so the commands match
what its GitHub Actions use case tests run."""
import json, os, sys
TOP = '/metplus/METplus'
sys.path.insert(0, os.path.join(TOP, '.github', 'jobs'))
sys.path.insert(0, TOP)
import get_use_case_commands as guc
import setup_and_run_use_cases as sru
from internal.tests.use_cases.metplus_use_case_suite import parse_all_use_cases_file

from metplus.util.string_manip import expand_int_string_to_list

all_cases, _ = parse_all_use_cases_file()

# CI status from use_case_groups.json: 'enabled', 'disabled', or 'ungrouped'
ci_status = {}
with open(os.path.join(TOP, '.github', 'parm', 'use_case_groups.json')) as fh:
    for group in json.load(fh):
        status = 'disabled' if group.get('disabled') else 'enabled'
        for cat in group['category'].replace('&', ',').split(','):
            for idx in expand_int_string_to_list(group['index_list']):
                if ci_status.get((cat, idx)) != 'enabled':
                    ci_status[(cat, idx)] = status
out = []
for category, cases in all_cases.items():
    for case in cases:
        idx = case['index']
        [(setup_env, cmds, reqs)] = guc.main([category], [idx], work_dir=TOP, host_name='docker')
        assert len(cmds) == 1, (category, idx, cmds)
        out.append(dict(category=category, index=idx, name=case['name'],
                        requirements=reqs,
                        ci_status=ci_status.get((category, idx), 'ungrouped'),
                        env_tag=sru._get_metplus_env_tag(reqs),
                        dockerfile=sru._get_dockerfile_name(reqs),
                        setup=setup_env, command=cmds[0]))
json.dump(out, sys.stdout, indent=1)
