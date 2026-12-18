#! /usr/bin/env python3
"""Reset the Existing Builds page on the develop branch for the next release.

Run this on the develop branch after the main_vX.Y branch is created for an
rc1 release, as described in the "Update Version on Develop Branch" step of
the Release Guide. It makes these changes to
docs/Users_Guide/existing_builds.rst:

* Adds "- Coming Soon!" to each dropdown menu label, except DERECHO and
  WCOSS2, and to any label that already has it.
* Removes the date after each "Last Updated:", except for WCOSS2, whether
  the date is inside the italics or after them.
* Replaces component versions with X.Y.Z-beta1 (X.Y.Z under the NCAR/RAL
  Common Installation) and sample data names with METplus-X.Y.
* Sets the WCOSS2 version line to the next release version.

The DERECHO and WCOSS2 sections are not changed, apart from the WCOSS2
version line. Paths, compilers, and module commands other than the component
versions are not changed. The script stops without writing the file if the
page does not have the structure it expects, and it lists any lines that
still contain the old version so they can be checked by hand.

The script always edits the page in the repository that holds it.

Usage:
    reset_existing_builds.py <next version> [--dry-run]

Example:
    reset_existing_builds.py 13.1.0 --dry-run

Exit status:
    0  the page was reset, or needed no changes
    1  some lines still contain the old version; check them by hand
    2  bad argument or missing file
    3  the page no longer has the structure this script expects
"""

import argparse
import os
import re
import sys
from collections import Counter

# existing builds page, relative to the top of the repository
EXISTING_BUILDS_RST = os.path.join('docs', 'Users_Guide',
                                   'existing_builds.rst')

COMING_SOON = '- Coming Soon!'

# exit statuses: 1 for lines that still have an old version (a warning),
# 2 for a bad argument or missing file (as argparse uses), and 3 for a page
# that no longer has the structure this script expects
EXIT_LEFTOVERS = 1
EXIT_USAGE = 2
EXIT_STRUCTURE = 3

# dropdown menus whose labels and dates are not reset
SKIP_LABELS = ('DERECHO', 'WCOSS2')

# dropdown menus that must be on the page
REQUIRED_LABELS = ('NCAR machines', 'NOAA machines', 'Community machines',
                   'DockerHub', 'WCOSS2')

# dropdown menu updated only after official releases, so it gets X.Y.Z
# instead of X.Y.Z-beta1
COMMON_INSTALL_LABEL = 'NCAR/RAL Common Installation'

PLACEHOLDER = 'X.Y.Z'
BETA_PLACEHOLDER = 'X.Y.Z-beta1'

# a component version such as 13.0.0, 13.0.0-rc2, or 13.0.0-beta2
VERSION = r'\d+\.\d+\.\d+(?:-(?:beta|rc)\d+)?'
# a version as a capture group, not followed by more of a version or a name
VERSION_GROUP = r'(' + VERSION + r')(?![\w.-])'

DROPDOWN_RE = re.compile(r'^([ \t]*\.\. dropdown::)(.*)$')
# "Last Updated:" with the date inside the italics (*Last Updated: May 1, 2026*)
# or after them (*Last Updated:* May 1, 2026)
LAST_UPDATED_RE = re.compile(r'\*Last [Uu]pdated:(?:\*[^\n]*|[^*\n]*\*)')

# component names followed by a version, e.g. METplus-13.0.0-rc2
COMPONENT_RE = re.compile(
    r'\b(METplus|METdataio|METcalcpy|METplotpy|METviewer|MET)-'
    + VERSION_GROUP
)
# MET version written as METv13.0.0
MET_V_RE = re.compile(r'\b(MET)v' + VERSION_GROUP)
# module load commands for the components, e.g. module load met/13.0.0-rc2
MODULE_RE = re.compile(
    r'\b(module load (?:metplus|metdataio|metcalcpy|metplotpy|met))/'
    + VERSION_GROUP
)
# DockerHub images, e.g. dtcenter/metplus:13.0.0-rc2
DOCKER_RE = re.compile(
    r'\b(dtcenter/(?:metplus-analysis|metplus|met)):' + VERSION_GROUP
)
# sample data names, e.g. METplus-13.0_sample_data or METplus-13.0 Sample Data
SAMPLE_DATA_RE = re.compile(r'\bMETplus-(\d+\.\d+)(?=_sample_data| Sample Data)')
# WCOSS2 version line
WCOSS2_RE = re.compile(
    r'\bMET v' + VERSION + r' / METplus v' + VERSION +
    r' / METplus Analysis Tools v' + VERSION + r'(?![\w.-])'
)


def main():
    args = parse_args()
    next_version = args.next_version
    if not re.fullmatch(r'\d+\.\d+\.\d+', next_version):
        error(f'Next version must look like 13.1.0, not "{next_version}"')

    path = page_path()
    if not os.path.isfile(path):
        error(f'File not found: {path}')

    with open(path, 'r', encoding='utf-8') as file_handle:
        old_lines = file_handle.readlines()

    new_lines, old_versions = reset_lines(old_lines, next_version)

    if new_lines == old_lines:
        print(f'No changes needed in {path}')
    elif args.dry_run:
        print_changes(path, old_lines, new_lines)
    else:
        with open(path, 'w', encoding='utf-8') as file_handle:
            file_handle.writelines(new_lines)
        print(f'Reset {path} for {next_version}')

    leftovers = find_leftovers(new_lines, old_versions)
    if leftovers:
        sys.stdout.flush()
        print('\nThese lines still contain an old version. Check them by '
              'hand:', file=sys.stderr)
        for line_number, line in leftovers:
            print(f'  {line_number}: {line.rstrip()}', file=sys.stderr)
        sys.exit(EXIT_LEFTOVERS)


def parse_args():
    parser = argparse.ArgumentParser(
        description=('Reset the Existing Builds page on the develop branch '
                     'for the next release after main_vX.Y is created.')
    )
    parser.add_argument(
        'next_version',
        help=('version that the develop branch is working toward, used for '
              'WCOSS2, e.g. 13.1.0')
    )
    parser.add_argument(
        '--dry-run', action='store_true',
        help='print the changes instead of writing the file'
    )
    return parser.parse_args()


def page_path():
    """Return the path to the page in the repository that holds this script."""
    repo_dir = os.path.abspath(os.path.join(os.path.dirname(__file__),
                                            os.pardir, os.pardir, os.pardir))
    return os.path.join(repo_dir, EXISTING_BUILDS_RST)


def print_changes(path, old_lines, new_lines):
    """Print each changed line with its line number, old text, and new text.

    The reset changes lines in place and never adds or removes one, so the
    lines can be compared one to one.
    """
    print(f'Changes to {path}:')
    for line_number, (old, new) in enumerate(zip(old_lines, new_lines),
                                             start=1):
        if old != new:
            print(f'\n{line_number}:\n  - {old.rstrip()}\n  + {new.rstrip()}')


def error(message, status=EXIT_USAGE):
    print(f'ERROR: {message}', file=sys.stderr)
    sys.exit(status)


def reset_lines(lines, next_version):
    """Return the reset lines and a Counter of the X.Y versions replaced.

    Exits without returning if a required dropdown menu or the WCOSS2 version
    line is not found.
    """
    found_labels = set()
    found_wcoss2_line = False
    old_versions = Counter()
    current_label = ''
    new_lines = []

    for line in lines:
        match = DROPDOWN_RE.match(line)
        if match:
            current_label = remove_coming_soon(match.group(2))
            found_labels.add(current_label)
            new_lines.append(reset_label(match, current_label, line))
            continue

        skip_section = current_label.startswith(SKIP_LABELS)
        if current_label == 'WCOSS2':
            new_line, count = WCOSS2_RE.subn(
                f'MET v{next_version} / METplus v{next_version} / '
                f'METplus Analysis Tools v{next_version}', line
            )
            if count:
                found_wcoss2_line = True
                new_lines.append(new_line)
                continue

        # leave the DERECHO and WCOSS2 sections as they are, apart from the
        # WCOSS2 version line above
        if skip_section:
            new_lines.append(line)
            continue

        line = LAST_UPDATED_RE.sub('*Last Updated:*', line)

        if current_label == COMMON_INSTALL_LABEL:
            placeholder = PLACEHOLDER
        else:
            placeholder = BETA_PLACEHOLDER
        line = replace_versions(line, placeholder, old_versions)
        new_lines.append(line)

    missing = [label for label in REQUIRED_LABELS if label not in found_labels]
    if missing:
        error('Dropdown menus not found: ' + ', '.join(missing) +
              '. The page may have changed; update this script.',
              EXIT_STRUCTURE)
    if not found_wcoss2_line:
        error('WCOSS2 version line not found ("MET vX.Y.Z / METplus vX.Y.Z / '
              'METplus Analysis Tools vX.Y.Z"). The page may have changed; '
              'update this script.', EXIT_STRUCTURE)

    return new_lines, old_versions


def remove_coming_soon(label):
    if label.endswith(COMING_SOON):
        label = label[:-len(COMING_SOON)]
    return label.strip()


def reset_label(match, label, line):
    """Add "- Coming Soon!" to a dropdown menu label unless it is skipped."""
    if label.startswith(SKIP_LABELS):
        return line
    return f'{match.group(1)} {label} {COMING_SOON}\n'


def replace_versions(line, placeholder, old_versions):
    """Replace component and sample data versions with placeholders."""
    def replace(match):
        old_versions[major_minor(match.group(2))] += 1
        return match.group(0).replace(match.group(2), placeholder)

    def replace_sample_data(match):
        old_versions[match.group(1)] += 1
        return 'METplus-X.Y'

    for regex in (COMPONENT_RE, MET_V_RE, MODULE_RE, DOCKER_RE):
        line = regex.sub(replace, line)
    return SAMPLE_DATA_RE.sub(replace_sample_data, line)


def major_minor(version):
    return '.'.join(version.split('.')[:2])


def find_leftovers(lines, old_versions):
    """Return (line number, line) for lines that still have an old version.

    Only the X.Y versions replaced in this run are searched for, except on the
    WCOSS2 version line, which is set to the next version on purpose.
    """
    if not old_versions:
        return []
    patterns = [re.compile(r'(?<![\d.])' + re.escape(version) + r'(?![\d])')
                for version in old_versions]
    leftovers = []
    for line_number, line in enumerate(lines, start=1):
        if any(pattern.search(line) for pattern in patterns):
            leftovers.append((line_number, line))
    return leftovers


if __name__ == '__main__':
    main()
