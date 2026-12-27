import json
import os
import re
import subprocess
import shlex
import time

# Utilities used by various CI jobs. Functionality includes:
#  - Check if Docker data volumes need to be updated.
#  - Get appropriate branch name to use to obtain/create Docker
#    images. This is needed for pull request runs.

# repository used for storing input data for releases
DOCKERHUB_METPLUS_DATA = 'dtcenter/metplus-data'

# repository used for storing input data for development branches
DOCKERHUB_METPLUS_DATA_DEV = 'dtcenter/metplus-data-dev'

# extension to add to conda environments
VERSION_EXT = '.v13.0'


def get_data_repo(branch_name):
    """! Branch names that start with main_v or contain only
       digits and dots with out without a prefix 'v' will return
       the Docker repository for release data. All others will return
       the Docker repository for development test data.
    """
    if (branch_name.startswith('main_v') or
            re.match(r'^v?[0-9.]+$', branch_name)):
        return DOCKERHUB_METPLUS_DATA
    return DOCKERHUB_METPLUS_DATA_DEV


def get_dockerhub_url(branch_name):
    data_repo = get_data_repo(branch_name)
    return f'https://hub.docker.com/v2/repositories/{data_repo}/tags?page_size=100'


def _get_dockerhub_page(url, timeout):
    """! Request one page of tags from the DockerHub API.

    @param url URL of the page to request
    @param timeout number of seconds to wait for a response
    @returns dictionary parsed from the response or None if the request
     failed or the response was not a page of results
    """
    import requests
    try:
        response = requests.get(url, timeout=timeout)
    except requests.exceptions.RequestException as err:
        print(f"DockerHub request failed: {err}")
        return None

    if response.status_code != 200:
        print(f"DockerHub request returned status {response.status_code}")
        return None

    try:
        page = response.json()
    except ValueError as err:
        print(f"Could not parse DockerHub response: {err}")
        return None

    if not isinstance(page, dict) or 'results' not in page:
        print("DockerHub response did not contain results")
        return None

    return page


def _get_dockerhub_page_with_retry(url):
    """! Request one page of tags from the DockerHub API, retrying once
     if the first request fails.

    @param url URL of the page to request
    @returns dictionary parsed from the response or None if both
     requests failed
    """
    page = _get_dockerhub_page(url, timeout=90)
    if page is None:
        print(f"Retrying DockerHub request in 10 seconds: {url}")
        time.sleep(10)
        page = _get_dockerhub_page(url, timeout=60)
        if page is None:
            print(f"Could not query DockerHub URL: {url}")
    return page


def docker_get_volumes_last_updated(current_branch):
    dockerhub_url = get_dockerhub_url(current_branch)

    # get version number to search for if main_vX.Y branch
    if current_branch.startswith('main_v'):
        current_repo = current_branch[6:]
    else:
        current_repo = current_branch

    volumes_last_updated = {}
    attempts = 0
    page = _get_dockerhub_page_with_retry(dockerhub_url)
    while attempts < 20:
        if page is None:
            return None
        for repo in page['results']:
            repo_name = repo['name']
            if current_repo in repo_name:
                volumes_last_updated[repo_name] = repo['last_updated']
        if not page.get('next'):
            break
        page = _get_dockerhub_page_with_retry(page['next'])
        attempts += 1

    return volumes_last_updated


def get_branch_name():
    # get branch name from env var BRANCH_NAME
    branch_name = os.environ.get('BRANCH_NAME')
    if branch_name:
        return branch_name.replace('/', '_')

    # if BRANCH_NAME not set, use GITHUB env vars
    github_event_name = os.environ.get('GITHUB_EVENT_NAME')
    if not github_event_name:
        return None

    if github_event_name == 'pull_request':
        branch_name = os.environ.get('GITHUB_HEAD_REF')
        if branch_name:
            branch_name = branch_name.replace('/', '_')
        return branch_name

    github_ref = os.environ.get('GITHUB_REF')
    if github_ref is None:
        return None

    # a release event sets GITHUB_REF to the tag, e.g. refs/tags/v6.2.1
    return (github_ref.replace('refs/heads/', '').replace('refs/tags/', '')
            .replace('/', '_'))


def get_trigger_repository():
    """Get the repository that triggered a workflow_dispatch run, e.g.
    dtcenter/MET, from the repository input in the event payload.

    @returns repository name or None if not a workflow_dispatch run or the
     input was not set
    """
    if os.environ.get('GITHUB_EVENT_NAME') != 'workflow_dispatch':
        return None

    event_path = os.environ.get('GITHUB_EVENT_PATH')
    if not event_path or not os.path.exists(event_path):
        return None

    with open(event_path, 'r') as file_handle:
        event = json.load(file_handle)
    return (event.get('inputs') or {}).get('repository') or None


def get_metplus_image_tag():
    """Get the tag of the dtcenter/metplus-dev Docker image for this run.
    The tag is the branch name, with -pull_request added for a pull request
    and the repository that triggered the run added for a run triggered by
    another repository, e.g. develop-dtcenter_MET. Runs for the same branch
    that were triggered by different repositories can run at the same time,
    so each must use its own image.

    @returns image tag or None if the branch name could not be determined
    """
    branch_name = get_branch_name()
    if branch_name is None:
        return None

    if os.environ.get('GITHUB_EVENT_NAME') == 'pull_request':
        return f'{branch_name}-pull_request'

    repository = get_trigger_repository()
    if repository and repository != os.environ.get('GITHUB_REPOSITORY'):
        # Docker tags may only contain letters, digits, _, ., and -
        return f"{branch_name}-{re.sub(r'[^A-Za-z0-9_.-]', '_', repository)}"

    return branch_name


def run_commands(commands):
    """!Run a list of commands via subprocess. Print the command and the length
    of time it took to run. Includes ::group:: and ::endgroup:: syntax which
    creates log groups in GitHub Actions log output.

    @param commands list of commands to run or a single command string
    @returns True if all commands ran successfully, False if any commands fail
    """
    # handle a single command string or list of command strings
    command_list = commands
    if isinstance(commands, str):
        command_list = [commands]

    is_ok = True
    for command in command_list:
        if not run_command(command, include_github_groups=True, include_timing=True):
            is_ok = False

    return is_ok


def run_command(command, include_github_groups=True, include_timing=True):
    """!Run a single command via subprocess. Print the command and optionally
    the length of time it took to run. Optionally includes ::group:: and
    ::endgroup:: syntax which creates log groups in GitHub Actions log output.

    @param command command string to run
    @param include_github_groups if True, wrap output in GitHub Actions groups
    @param include_timing if True, print timing information
    @returns True if command ran successfully, False if command failed
    """
    error_message = None

    if include_github_groups:
        print(f"::group::RUNNING {command}")
    else:
        print(f'RUNNING: {command}')

    start_time = time.time() if include_timing else None

    try:
        process = subprocess.Popen(shlex.split(command),
                                   shell=False,
                                   encoding='utf-8',
                                   stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT)
        # Poll process.stdout to show stdout live
        while True:
            output = process.stdout.readline()
            if process.poll() is not None:
                break
            if output:
                print(output.strip())
        rc = process.poll()
        if rc:
            raise subprocess.CalledProcessError(rc, command)

    except subprocess.CalledProcessError as err:
        error_message = f"ERROR: Command failed -- {err}"

    if include_github_groups:
        print("::endgroup::")

    if include_timing and start_time is not None:
        end_time = time.time()
        print("TIMING: Command took "
              f"{time.strftime('%H:%M:%S', time.gmtime(end_time - start_time))}"
              f" (HH:MM:SS): '{command}'")

    if error_message:
        print(error_message)
        return False

    return True
