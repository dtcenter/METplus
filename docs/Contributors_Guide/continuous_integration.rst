**********************
Continuous Integration
**********************

METplus utilizes GitHub Actions to run processes automatically when changes
are pushed to GitHub. These tasks include:

* Building documentation to catch warnings/errors
* Checking documentation for broken external links
* Building a Docker image to run tests
* Creating/Updating Docker data volumes with new input data used for tests
* Running unit tests
* Running use cases
* Comparing use case output to truth data
* Creating/Updating Docker data volumes with truth data to use in comparisons
* Reviewing pull requests and responding to requests with Claude Code
* Posting GitHub Discussions to Slack with draft responses from Claude Code

GitHub Actions Workflows
========================

GitHub Actions runs workflows defined by files in the *.github/workflows*
directory of a GitHub repository.
Files with the .yml suffix are parsed and GitHub Actions will
trigger a workflow run if the triggering criteria is met.
Multiple workflows may be triggered by a single event.
All workflow runs can be seen on the Actions tab of the repository.
Each workflow run is identified by the branch for which it was invoked
as well as the corresponding commit message on that branch.
In general, a green check mark indicates that all checks for
that workflow run passed.
A red X indicates that at least one of the jobs failed.

Workflows can run multiple jobs in parallel or serially depending on
dependency rules that can be set.
Each job can run a series of commands or scripts called steps.
Steps can include actions which can be used to perform common tasks.
Many useful actions are provided by GitHub and external collaborators.
Developers can also write their own custom actions to perform complex tasks
to simplify a workflow.

Testing (testing.yml)
---------------------

This workflow performs a variety of tasks to ensure that changes do not break
any existing functionality.
See the :ref:`cg-ci-testing-workflow` for more information.

.. _cg-ci-documentation:

Documentation (documentation.yml)
---------------------------------

METplus documentation is written using Sphinx.
The METplus components utilize ReadTheDocs to build and display documentation.
However, ReadTheDocs will render the documentation when warnings occur.
This GitHub Actions workflow is run to catch/report warnings and errors,
and to check the documentation for broken links
(see :ref:`cg-ci-linkcheck`).

This workflow is triggered by pushes that change files under the
**docs** directory of the METplus repository, by every pull request,
manually with a **workflow_dispatch** event, and nightly on a schedule.
The nightly run uses the **develop** branch only, because GitHub runs
scheduled workflows from the default branch, and it checks the links
without building the documentation.
It builds the documentation by running "make clean html" and
makes the files available to download at the end of the workflow
as a GitHub Actions artifact. This step is no longer mandatory because
ReadTheDocs is configured to automatically generate the documentation for each
branch/tag and publish it `online <https://metplus.readthedocs.io/en/latest/>`_.

The Makefile that runs sphinx-build was modified to write warnings and errors
to a file called warnings.log using the -w argument. This file will be empty
if no errors or warnings have occurred in the building of the documentation.
If it is not empty, the script called by this workflow will exit with a
non-zero value so that the workflow reports a failure.

.. figure:: figure/ci-doc-error.png

A summary of the lines that contain WARNING or ERROR are output in the
GitHub Actions log for easy access.
The warnings.log file is also made available as a GitHub Actions
artifact so it can be downloaded and reviewed. Artifacts can be found
at the bottom of the workflow summary page when the workflow has completed.

.. figure:: figure/ci-doc-artifacts.png

.. _cg-ci-linkcheck:

Checking Documentation Links
^^^^^^^^^^^^^^^^^^^^^^^^^^^^

METplus documentation contains many links to external resources, such as
academic papers, related software packages, and other websites. Over time,
these external links can break as pages are moved or removed. After the
documentation builds without warnings, the Documentation workflow runs
Sphinx's ``linkcheck`` builder to identify broken links in the
documentation.

This step calls a :ref:`cg-ci-custom-actions` action,
`dtcenter/metplus-action-linkcheck <https://github.com/dtcenter/metplus-action-linkcheck>`_,
so that the logic to install documentation dependencies and run the
``linkcheck`` builder does not need to be duplicated across the METplus
component repositories. Each component runs it from its own
Documentation workflow.

Because it is part of the Documentation workflow, the link check runs
whenever the Documentation workflow does, including the nightly run that
keeps the link check history described below up to date.

Links that fail because of a temporary network problem are re-checked
after a delay before they are reported as broken. If broken links are
found, the workflow job fails, as indicated by a red X. The broken links
are listed in the job summary, and the full ``linkcheck`` report is made
available for download as a GitHub Actions artifact.

The action keeps a history of every link it checks on the
**linkcheck-history** branch of the repository. A link that keeps failing
because of a temporary network problem is reported as a warning until it has
been failing for longer than a grace period, 14 days by default, and only then
fails the workflow job. Links that are broken outright, such as those that
return 404, still fail the job at once. The nightly run, pushes, and manual
runs all write the history, while pull requests read it but do not write it.
See the "Link Check History" section of the action's
`README <https://github.com/dtcenter/metplus-action-linkcheck>`_ for details.

Some links may be intentionally excluded from this check. For example, a link
may be valid but block automated/non-browser requests, or may point to a
resource that is only reachable from an internal network. These exclusions
are configured per repository in the ``linkcheck_ignore`` variable in that
repository's **docs/conf.py** file. Ignored links are listed in the job
summary so they can be checked by hand.

.. _cg-ci-sonarqube:

SonarQube (sonarqube.yml)
-------------------------

SonarQube is a static code analysis tool used to enhance software code quality
and security. The METplus team acknowledges the generous funding from the
United States Air Force to support our ongoing use of this important utility.

The **sonarqube.yml** workflow is defined in all of the METplus component
code repositories. This workflow is triggered by a **pull_request** or
**push** to the **develop** or **main_vX.Y** branch and also by manual
**workflow_dispatch** events. However, changes to documentation only or other
specific infrastructure directories do not trigger this workflow.

A **sonar-project.properties** file within each repository defines the
configuration of the SonarQube scans for that code base. The SonarQube
workflows for the Python-based METplus components are all very similar while
the logic for the repositories with compiled code differs.

The SonarQube workflows for the Python-based components (METplus, METplotpy,
METcalcpy, and METdataio) run jobs to:

* Check out the source code
* Set up a Python environment
* Run Pytests and create a test code coverage report
* Configure the SonarQube properties based on the triggering event
* Run a SonarQube scan job provided by SonarSource
* Run a SonarQube quality gate check job provided by SonarSource
 
The quality gate check job pushes the scan results, including code coverage,
to a `SonarQube server <https://dtc-sca.rap.ucar.edu/>`_ hosted by the METplus
team. All members of the DTCenter GitHub organization can access this server
by logging in with their GitHub credentials.

The SonarQube scans for MET and METviewer require that the code be built,
which is done inside a Docker container. However, the results of those
Docker-based scans are also pushed to the same SonarQube server.

The scan results for each repository are stored on the server in a project
whose name matches the code repository name.

The SonarQube server defines a configurable set of **Quality Gate** acceptance
criteria. For each scan, a reference source is defined and changes are tracked
relative to that reference. For example, a new scan of the **develop** branch
is compared to the previous scan of **develop**, while each pull request scan
is compared to the latest scan of the destination branch, typically
**develop**.

SonarQube scans report on the following (listed in approximate order of
concern from a security perspective):

* **Vulnerabilities** for security findings
* **Bugs** for reliability findings
* **Security Hotspots** for security findings to be reviewed
* **Code Smells** for maintainability findings
* Test code **Coverage** percentage (if provided to the scan)
* Code **Duplication** percentage

For each finding, the SonarQube scan categorizes it by type, shows its
location in the code, and provides detailed information about the reason
for the issue, suggestions on how to fix it, and links to additional
information.

SonarQube differentiates between **New Code** and **Overall Code** where the
former shows findings flagged only in new files and lines modified in existing
files and the latter shows all findings. Generally speaking, the configurable
**Quality Gate** settings define acceptance criteria based only on findings
in **New Code**.

The **Quality Gate** check in the SonarQube workflow returns a good status
(green checkmark) if the acceptance criteria is met or bad status (red X) if
not. Ideally, each change to the code base would result in fewer findings,
increased test coverage, and a lower code duplication. Pull requests should
never add new **Vulnerabilities** or **Bugs**, and the submitter should fix
them before their pull request is approved and merged. Introducing new
**Code Smells** is acceptable in certain circumstances. In this case,
developers are strongly encouraged to make additional changes that reduce the 
total number of **Code Smells** in the **Overall Code**. While a pull request
can add new **Code Smells** that are not easily fixed, the overall number
should be reduced.

Developers are encouraged to manually run the SonarQube workflow with the
GitHub **workflow_dispatch** option and check the results to confirm the
quality of their code before submitting a pull request for review. Developers
are encouraged to describe the SonarQube status of their proposed code changes
in the body of each pull request. Reviewers should not approve pull requests
that introduce new **Vulnerabilities** or **Bugs** or increase the number of
**Code Smells** in the **Overall Code**.

.. _cg-ci-update-reference-branch:

Update Reference Branch (update_reference_branch.yml)
-----------------------------------------------------

The METplus use case test truth data includes output from use cases that is
used to compare with new use case test results to flag any differences.
Differences can occur due to changes to the METplus wrappers
source code/configuration files or changes to any of its dependent
METplus components such as MET, METplotpy, METcalcpy, and METdataio.
Differences can also occur when a new use case is added, as the new use case
creates output that does not yet exist in the truth dataset.

Once all differences are confirmed to be expected,
the reference branch, e.g., develop-ref, needs to be updated. This triggers the
:ref:`cg-ci-update-truth-data` workflow, which reruns the use case groups that
had differences, creates Docker images with the new truth data,
and pushes them to DockerHub.
This is done so that future pull requests will
compare their results to the updated truth dataset.

This process involves creating a pull request with "develop" as the source
branch and "develop-ref" as the destination branch.
This is done so that the pull request responsible for the changes in the
truth data can be referenced to easily track where differences occurred.

The **Update Reference Branch** workflow is available to handle this step.

.. note::
   **IMPORTANT: The latest develop branch testing workflow that contains output differences must be completed before running these instructions.**


* Ensure that the develop data directory has been updated to include all of the
  new input data.
  Check with the reviewers of recent pull requests that add a new use case to
  confirm that the steps under :ref:`update-the-develop-data-directory` have
  been completed. If this step has not been completed, then the new use case(s)
  will fail and the new output data will not be added to the truth data set.
* Navigate to https://github.com/dtcenter/METplus/actions/workflows/update_reference_branch.yml
  or from the METplus GitHub page, click on the Actions tab,
  then click on "Update Reference Branch" under menu on the left.
* Click on the "Run workflow" button on the right.
* Click on the Branch pull down and select "develop" unless you are updating
  the truth data for a bugfix on a main_vX.Y branch.
* Enter the pull request numbers that warranted the update.
  Include the '#' symbol before the number to create a link to the PR.
  PRs from a repository other than METplus should include
  the repository name before '#' symbol.
* Enter a brief summary of the changes.
  Developers can navigate to the PRs for more information.
* Leave the box to regenerate truth data for all use case groups unchecked
  unless the truth data for every use case group needs to be recreated,
  e.g., after a change to the Docker image or the testing environment that
  is not reflected in the latest testing workflow run.

.. figure:: figure/update_reference_branch.png

* Click the "Run workflow" button.
* A new workflow run should appear at the top of the list and complete quickly.
* Click on the "Pull Requests" tab.
  A new pull request should have been created with the information that
  was entered. Click on the new pull request.
* Verify that the information in this pull request is correct.
  If the "develop" branch was selected in the "Run workflow" menu,
  then the pull request should show **develop-ref <- develop**.
* Add the appropriate project and milestone values on the right hand side.
* If a GitHub issue exists to track the review of the differences, click on
  the gear icon next to *Development* on the right side menu and add the issue.
* Scroll to the bottom of the pull request and click "Squash and merge."
* Click "Confirm squash and merge." It is not necessary to wait for the
  automation checks to complete for this step.
* Click the button to delete the *update_develop_XXXXXXXX* branch.
* Monitor the `Update Truth Data (automatic) <https://github.com/dtcenter/METplus/actions/workflows/update_truth_data.yml>`_
  workflow run for the develop-ref branch and ensure that
  all of the use cases run successfully and the final job named
  "Create Output Docker Data Volumes" completed successfully.
* If any use cases fail, check that the input data has been updated following
  the instructions under :ref:`update-the-develop-data-directory` and rerun
  all of the jobs of the -ref workflow run.

.. _cg-ci-update-input-test-data:

Update Input Test Data (update_input_data.yml)
----------------------------------------------

New/updated input data for a METplus use case is read from the
DTC web server as described in the :ref:`use_case_input_data` section of the
**Adding Use Cases** chapter of the METplus Contributor's Guide.
This automatically happens as part of the :ref:`cg-ci-testing-workflow` when
a push event occurs on a dtcenter/METplus branch.
This step can be forced by using the **Update Input Test Data** workflow.

This workflow is typically used when a new use case is being provided by
an external contributor and their pull request is coming from a forked
repository.
Only dtcenter/METplus workflows have permission to update the input test data.

To force the ingest of this input data, navigate to
https://github.com/dtcenter/METplus/actions/workflows/update_input_data.yml .
Click on the **Run workflow** pull-down, type the name of the branch that
matches the directory that contains the new data on the DTC web server,
and click the **Run workflow** button.

The value in the branch pull-down under the text that says
**Use workflow from** is ignored if there is a value typed for the branch name.
If the branch name exists in the dtcenter/METplus repository, leave the
branch name text box blank and select the branch name from the pull-down menu.

Verify that the workflow ran successfully and properly obtained the new data
by reviewing the log output from the workflow run.

.. _cg-ci-update-truth-data:

Update Truth Data (automatic) (update_truth_data.yml)
-----------------------------------------------------

This workflow is triggered by pushes to reference branches (e.g., **develop-ref**
or **main_vX.Y-ref**). It locates the most recent testing workflow run from the
corresponding base branch (e.g., **develop** or **main_vX.Y**). For each use case
group in which differences were flagged, rerun those use cases to generate
updated output files, save that output as the new truth dataset, and push
the new truth Docker data volume to DockerHub.
All use case groups are run instead if no completed testing workflow run is
found for the base branch, or if the box to regenerate truth data for all use
case groups was checked when the :ref:`cg-ci-update-reference-branch`
workflow was run.

This workflow cannot be run manually. To update the truth data, use the
:ref:`cg-ci-update-reference-branch` workflow, which records the change in the
truth change log and creates the pull request into the reference branch that
triggers this workflow when it is merged.

.. _cg-ci-create-conda-envs:

Create Conda Environments in Docker (create_conda_envs.yml)
-----------------------------------------------------------

Each use case group runs within a Conda environment. Since dependencies and
use case groups change over time, the environment needs to be created for each
METplus Coordinated vX.Y release. This workflow can be manually triggered to
create these Conda environments and push the resulting images to DockerHub.

See :ref:`cg-ci-add-conda-env` for more information.

.. _cg-ci-release-checksum:

Add Checksum to Release (release-checksum.yml)
----------------------------------------------

Software releases for the METplus components are created on GitHub. By default,
GitHub creates both tar and zip files containing the code for each release.
This workflow is triggered by creation of a software release on GitHub. For both
the newly created tar and zip files, it generates MD5 checksum files, and uploads
them as release assets. The MD5 checksum can be checked by users to validate that
the software release they downloaded matches what was originally created by
GitHub.

.. _cg-ci-release-docker-images:

Create Release Docker Images (release-docker-images.yml)
--------------------------------------------------------

The METplus components build and push Docker images to DockerHub for each release.
However, as time passes, those images can grow stale and vulnerabilities can
accumulate in the packages and libraries they contain. Rebuilding these images
periodically ensures the latest patches are applied. This workflow is automatically
run on a schedule from the default branch of the METplus repositories to recreate
Docker images for the currently supported versions of that component.
By default, the most recent bugfix version of each supported 'vX.Y' release is
rebuilt, but this workflow can also be triggered manually for any 'vX.Y.Z' version.

The METplus image is built on a released MET image, and the METplus analysis
image installs released versions of METdataio, METcalcpy, and METplotpy, so
that the content of each image is determined by released code alone. The X.Y.Z
version of each component is found in the **metplus/component_versions.py**
lookup table on the develop branch. The versions used depend on the METplus
version:

* An official release, e.g. 13.0.0, uses the *dtcenter/met:X.Y-latest* image,
  so a scheduled rebuild picks up any MET bugfix release in that series, and
  the *vX.Y.Z* tag of each analysis component.
* A beta or the first release candidate, e.g. 13.0.0-rc1, uses the release of
  each component with the same suffix, e.g. *dtcenter/met:13.0.0-rc1* and
  *v13.0.0-rc1*. These releases are coordinated across the components.
* A later release candidate, e.g. 13.0.0-rc2, uses the highest release
  candidate of each component, e.g. *dtcenter/met:13.0.0-rc1* and
  *v13.0.0-rc2* of METcalcpy if only METcalcpy has created an rc2. Release
  candidates after rc1 are created only for the components that need one.
  The highest release candidate is found when the image is built, so
  rebuilding an older METplus release candidate after a component has created
  a newer one uses the newer one.

The versions used are printed in the log of the **Build Docker Images** step.
The workflow fails if the MET image is not found on DockerHub, which happens
when the METplus release is published before the MET release image is pushed.
An earlier MET release candidate is not used instead. Run the workflow manually
for that version once the MET image is available.

.. _cg-ci-build-docker-and-trigger-metplus:

Build Docker Image and Trigger METplus Workflow (build_docker_and_trigger_metplus.yml)
--------------------------------------------------------------------------------------

Enhancements to and fixes for the METplus components can impact the functionality of
the use cases housed in the METplus repository. This workflow is defined and run in the
*METplus component repositories* rather than the top-level METplus repository itself.
Any pushes to the code on the **develop** or **main_vX.Y** branches trigger this
workflow to build an updated Docker image, push it to DockerHub, and send a trigger
for the METplus repository to run the testing workflow. This testing workflow run
confirms that all of the METplus use cases still run and produce the expected output
after the change to this component.

.. _cg-ci-claude:

Claude Code (claude.yml and claude-code-review.yml)
---------------------------------------------------

Two workflows run `Claude Code <https://claude.com/claude-code>`_ in the
METplus component repositories. They perform different jobs and are invoked in
different ways.

Claude Code (claude.yml)
^^^^^^^^^^^^^^^^^^^^^^^^

This workflow is an on-demand assistant. It runs only when the trigger phrase
:code:`@claude` appears in an issue, a pull request comment, or a pull request
review, and it then carries out whatever that comment asks. It has no fixed
prompt, so it may be asked to explain a failing job, summarize a change, or
draft a suggestion. It is granted read access to workflow results so that it
can inspect CI output when asked about it.

Claude Code Review (claude-code-review.yml)
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

This workflow is an automated reviewer. It runs a fixed code review prompt
against the changes in a pull request. Its output is a set of review comments
anchored to specific lines of the diff, followed by one top-level comment in
the pull request conversation that summarizes what the review flagged. When
the review finds nothing, that summary comment is the only comment it posts,
so a review that found no issues reads differently from one that never ran.

The review itself, meaning the prompt, the effort level, and the tools Claude
may use, is defined in the shared
`metplus-action-claude-code-review <https://github.com/dtcenter/metplus-action-claude-code-review>`_
action, so every repository gets the same review and a change to it is made
once. The **claude-code-review.yml** workflow in each repository only decides
when a review runs and grants the permissions it needs.

The summary judges the pull request against the conventions recorded in the
**AGENTS.md** file at the top level of the repository, so repository-specific
conventions belong in that file rather than in the action. Keep it up to date
when those conventions change.

A review is performed:

- Automatically, once per pull request, when the pull request is opened or
  marked ready for review. It does not run again when more commits are pushed,
  so an iterative review cycle produces one review rather than one review per
  push.
- On demand, when the **claude-review** label is applied to a pull request.
  Remove and re-apply the label to request another review. This label is one
  of the common labels defined in *.github/labels/common_labels.txt*.
- On demand, from the **Run workflow** menu on the **Actions** tab, which takes
  the pull request number as an input. GitHub only offers this menu to users
  with write access to the repository.

A review is **not** performed:

- For pull requests whose base branch name ends in :code:`-ref`, such as those
  created by the :ref:`cg-ci-update-reference-branch` workflow, which merge
  accumulated history rather than code written for review.
- For draft pull requests, until they are marked ready for review.
- For pull requests opened from a fork. GitHub withholds secrets
  from such runs on public repositories, so the workflow cannot authenticate.

Authentication and Resource Use
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Both workflows authenticate using the :code:`CLAUDE_CODE_OAUTH_TOKEN`
secret, which is defined once for the dtcenter organization. An organization
administrator selects which repositories may use it, so a new repository that
adds these workflows must also be granted access to it. This token is tied to the Claude subscription of the person who
generated it, and usage from both workflows counts against that person's
account rather than being billed to an organization. Anyone changing how often
these workflows run should be aware of whose account is paying for them.

The assistant workflow requests read-only repository scopes. The review
workflow additionally requests :code:`pull-requests: write`, which is what
allows it to post its inline comments and its summary comment. Neither
workflow writes to the contents of the repository.

The review action also names the tools Claude is allowed to use, which are
the ones the code review needs: the inline comment tool, the read-only
:code:`gh` and :code:`git` commands that read the pull request and the history
of the files it changes, tools to read the checked-out source, and
:code:`gh pr comment` for the summary. Note that the action runs in its auto
permission mode, in which that list is an allow rule rather than a hard
restriction. A tool call the list does not cover is decided by the action's own
safety review rather than refused outright, so the list should be read as what
the review is expected to need rather than as a boundary it cannot cross.

The review workflow passes the token to the review action as an input. The
action runs in the workflow's own job, so it can reach nothing the job could
not reach already. Anyone who can push to the action repository can change the
code that receives the token, so write access to it is limited to the
maintainers of the METplus component repositories.

Each workflow sets a job timeout. The review workflow additionally cancels any
superseded run for the same pull request, and the review action limits the
number of turns Claude may take.

.. _cg-ci-discussion-slack:

Discussion Slack (discussion_slack.yml)
---------------------------------------

This workflow posts each new
`METplus GitHub Discussion <https://github.com/dtcenter/METplus/discussions>`_
to the **#metplus-user-support** channel of the DTCenter Slack workspace
(dtcenter-projects.slack.com), keeping all of the Slack messages about a
discussion in a single thread. It also has
Claude draft a response for the support team to review, and it tags the team
member assigned to provide the initial response. Its logic is in
*.github/jobs/discussion_slack/*. It was added in
`dtcenter/METplus#3445 <https://github.com/dtcenter/METplus/issues/3445>`_,
which records the design decisions.

Claude's drafts are posted **only to Slack**, never to the discussion. A team
member reviews the draft, corrects it as needed, and posts the actual reply
on GitHub. :ref:`user_support_slack` describes how the support team uses the
Slack threads.

Discussions in the **Announcements**, **Release Acceptance Testing**, and
**Polls** categories are skipped, since they are not support requests.

What it posts
^^^^^^^^^^^^^

- **New discussion:** a message with the title, category, author, and link,
  which tags the support assignee and gives the date the initial response is
  due. Claude's draft of the initial response follows in its thread.
- **New comment from a user outside the team:** the comment, followed by
  Claude's draft of a response, in the discussion's thread. Comments from the
  METplus team are not posted, since the team already receives GitHub
  notifications for them. A team member is an author whose GitHub
  association with the repository is **OWNER**, **MEMBER**, or
  **COLLABORATOR**, or whose login is in the
  **METPLUS_SUPPORT_TEAM_LOGINS** variable described below.
- **Discussion marked or unmarked as answered:** a note in the thread, and
  the opening message is marked as answered (or unmarked) so the status is
  visible from the channel.
- **Reminders:** see :ref:`cg-ci-discussion-slack-reminders`.

The thread for a discussion is found again by searching the channel near the
time the discussion was created for the opening message, which carries the
discussion number in its Slack message metadata. Nothing is stored between
runs. For a discussion created before this workflow was in use, the first
event posts a new opening message with the same metadata, and later events
find it by also searching the last 90 days of the channel.

Support assignee
^^^^^^^^^^^^^^^^

The support assignments are read on every run from the shared METplus team
Google Calendar, where each workday has one all-day event titled
**METplus Support: <Name>**. Recurring events are expanded and changes to
single occurrences, such as those made for travel, are applied.

When someone covers another person's day, the title can say so, as in
**METplus Support: <Name1> for <Name2>** or
**METplus Support: <Name1> (covering for <Name2>)**, where <Name1> is the
person covering. The text from an opening parenthesis or the word *for*,
*sub*, *covering*, or *swap* onward is ignored. A shortened name is expanded
when it matches exactly one full name used in another **METplus Support:**
event, by first name and then by the start or the initials of the rest of
the name: *First* or *First L.* gives *First Last*, and *First MO* gives
*First Middle Other*. A name that matches more than one person, such as a
first name shared by two people, is left as written and is not tagged in
Slack.

The ten UCAR holidays have no assignment, even when the calendar has a
support event on that day: New Year's Day, Martin Luther King Day,
Presidents' Day, Memorial Day, Juneteenth, July 4th, Labor Day, Thanksgiving
Day, the Friday after Thanksgiving, and Christmas Day. A holiday that falls on
a Saturday is taken as observed on the Friday before, and one on a Sunday on
the Monday after. The dates are computed in the script, so a change to the
list of UCAR holidays needs a change to the *ucar_holidays* function.

A discussion should receive an initial response on the following workday,
with 5pm Mountain Time as the cutoff between days, so each workday's assignee
owns the discussions posted in the window ending at 5pm the previous day:

.. list-table::
   :header-rows: 1

   * - Assignee
     - Owns discussions posted (Mountain Time)
   * - Monday
     - Thursday 5pm to Sunday 5pm
   * - Tuesday
     - Sunday 5pm to Monday 5pm
   * - Wednesday
     - Monday 5pm to Tuesday 5pm
   * - Thursday
     - Tuesday 5pm to Wednesday 5pm
   * - Friday
     - Wednesday 5pm to Thursday 5pm

The due date is the first day with a **METplus Support:** event after the
day the discussion was posted, so weekends and UCAR holidays, which have no
assignment, are skipped. The assignee's name is matched to a Slack member by
their Slack full name or display name, unless it is listed in the
**METPLUS_SUPPORT_SLACK_MEMBER_IDS** variable described below.

.. _cg-ci-discussion-slack-reminders:

Reminders
^^^^^^^^^

A discussion is waiting on the team when it is open, not answered, and its
most recent post is from a user outside the team. Each workday at 5pm
Mountain Time, the workflow posts a reminder in the thread of each discussion
that has reached its due date and is still waiting on the team, tagging the
assignee for that due date. The due date is computed from the most recent post, so a follow-up
question from the user starts a new due date. Reminders stop when a team
member posts, or the discussion is answered or closed. Only discussions
created in the last 90 days are considered.

GitHub schedules workflows in UTC, so the workflow is scheduled at both 23:00
and 00:00 UTC and sends reminders only from 5pm Mountain Time onward, which
covers both MST and MDT. A discussion receives at most one reminder per day.

Claude's drafts
^^^^^^^^^^^^^^^

Claude Code runs in restricted mode with only the read-only Read, Grep, and
Glob tools, confined to a directory holding:

- The documentation of every METplus component, from sparse checkouts of the
  **develop** branch (**main** for METexpress), and the METplus use case
  configuration files.
- Past discussions whose accepted answer was written by the team, fetched
  with the GitHub GraphQL API and cached for a day.
- The discussion being answered.
- The discussion categories and the blue component labels, with their
  descriptions, and the discussion's current category and labels.

Discussion text is written by anyone on GitHub, so it is treated as untrusted
data. The step that runs Claude receives only the Claude credential, not the
GitHub or Slack tokens, and none of the checkouts keep their Git credentials.
Claude's output is only ever posted to Slack. The prompt asks Claude to put
the reply between *<reply>* and *</reply>* lines and any notes for the
reviewer, such as claims to double check, between *<notes>* and *</notes>*
lines. Only the text inside the tags is posted, so remarks Claude makes about
its own progress are left out. The draft is posted as one message, with the
reply beside an orange bar, as plain text ready to paste into the discussion,
and the notes beside a gray bar below it. The notes always begin with two
lines: whether to keep the discussion's category or move it to another, and
which blue component labels to add.

The prompt is in *.github/jobs/discussion_slack/prompt.md*. The version of
Claude Code is pinned in the workflow file, so updating it is a reviewed
change.

Configuration
^^^^^^^^^^^^^

The workflow uses these repository settings:

- **SLACK_BOT_TOKEN** (secret): the bot token (starting with *xoxb-*) of the
  **METplus Discussions** Slack app, described below.
- **METPLUS_SUPPORT_CALENDAR_ICS_URL** (secret): the secret address in iCal
  format of the shared METplus team calendar.
- **CLAUDE_CODE_OAUTH_TOKEN** (secret): the same organization secret used by
  the :ref:`cg-ci-claude` workflows, with the same billing considerations.
- **METPLUS_SUPPORT_SLACK_CHANNEL_ID** (variable): the ID of the
  **#metplus-user-support** channel.
- **METPLUS_SUPPORT_SLACK_MEMBER_IDS** (variable, optional): a JSON object
  mapping a calendar name to a Slack member ID, for names that do not match
  a Slack profile, e.g. :code:`{"Jane Doe": "U01234567"}`.
- **METPLUS_SUPPORT_TEAM_LOGINS** (variable): a JSON list of the GitHub
  logins of the members of the dtcenter organization, e.g.
  :code:`["login1", "login2"]`. Memberships in dtcenter are private, and the
  workflow's token cannot see private memberships, so GitHub reports most
  team members as **CONTRIBUTOR** or **NONE** rather than **MEMBER**.
  Without this list, their comments would be posted with a draft reply,
  their replies would not stop reminders, and their answers would be left
  out of the past discussions Claude reads. An organization member can
  print the current list with
  :code:`gh api orgs/dtcenter/members --paginate --jq '[.[].login]'`;
  update the variable when people join or leave the organization.
- **METPLUS_SUPPORT_CLAUDE_MODEL** (variable, optional): the Claude model to
  use, if not the Claude Code default.

The **METplus Discussions** Slack app is installed in the DTCenter workspace
and invited to the **#metplus-user-support** channel, which it must be a
member of to read the channel's history. Its bot token is on the app's
**OAuth & Permissions** page at https://api.slack.com/apps. To recreate the
app, choose **Create New App**, then **From a manifest**, and use:

.. code-block:: yaml

   display_information:
     name: METplus Discussions
     description: Posts METplus GitHub Discussions to #metplus-user-support with draft responses for the support team.
     background_color: "#000000"
   features:
     bot_user:
       display_name: METplus Discussions
       always_online: false
   oauth_config:
     scopes:
       bot:
         - chat:write
         - channels:history
         - users:read
   settings:
     org_deploy_enabled: false
     socket_mode_enabled: false
     token_rotation_enabled: false

The **chat:write** scope posts and edits messages, **channels:history**
(**groups:history** for a private channel) finds a discussion's thread, and
**users:read** matches assignees to Slack members. Token rotation must stay
off, since a rotating token expires after 12 hours and the workflow cannot
refresh it. After installing the app, invite it to the channel with
:code:`/invite @METplus Discussions`.

This workflow replaces the discussion notifications of the GitHub app for
Slack. Once it is in use, turn those off by running this in the
**#metplus-user-support** channel, which leaves any other subscribed features
in place:

.. code-block:: none

   /github unsubscribe dtcenter/METplus discussions

To turn them back on, run :code:`/github subscribe dtcenter/METplus discussions`.

Testing
^^^^^^^

The unit tests in *.github/jobs/discussion_slack/* run when a pull request
changes the workflow or its script. To run them locally::

    pip install -r .github/jobs/discussion_slack/requirements.txt pytest
    python -m pytest .github/jobs/discussion_slack

Discussion and schedule events always run the copy of the workflow on the
default branch, so a change cannot be exercised by those events from a
feature branch. Instead, use **Run workflow** on the **Actions** tab, which
can run **created** or **comment** for an existing discussion number, or
**remind**. With **dry_run** checked, which is the default, the Slack
messages, including Claude's draft, are printed in the log instead of being
posted, and a dry run of **remind** ignores the 5pm and workday checks.
Note that the log of a public repository can be read by anyone.

The script can also be run locally with :code:`--dry-run`, with
:code:`GITHUB_TOKEN` set and the calendar read from a local file named by
:code:`METPLUS_SUPPORT_CALENDAR_ICS_FILE`. See the script's
:code:`--help` for its subcommands.

To see the messages in Slack itself, run the script locally without
:code:`--dry-run`, with :code:`SLACK_BOT_TOKEN` and :code:`SLACK_CHANNEL_ID`
also set. Post to the real channel with care, since the whole team sees it:

- Use an old discussion that is already answered, so the test thread is not
  mistaken for one that needs a response.
- Set :code:`SLACK_MEMBER_IDS` to map every assignee name to your own Slack
  member ID, so that you are the only person tagged.
- Run **prepare created**, then **draft** and **post-draft**, for the
  discussion. The **answered** and **comment** actions then find the test
  thread, since the last 90 days of the channel are searched.
- Delete the test thread afterwards. The app can delete its own messages
  with :code:`chat.delete`.

Release Published (release_published.yml) - DEPRECATED
------------------------------------------------------

**This workflow is no longer required, as Slack now has GitHub integration
to automatically create posts on certain events.** The workflow YAML file
is still found in the repository for reference, but the workflow has been
disabled via the Actions tab of the METplus GitHub webpage.

This workflow is triggered when a release is published on GitHub.
It uses cURL to trigger a Slack message on the DTC-METplus announcements
channel that lists information about the release. A Slack bot was created
through the Slack API and the webhook that was generated for the Slack channel
was saved as a GitHub Secret.

.. _cg-ci-testing-workflow:

Testing Workflow
================

The testing workflow file is found in **.github/workflows/testing.yml**.

Name
----

The name of a workflow can be specified to describe an overview of what is run.
The following line in the **testing.yml** file::

    name: Testing

defines the workflow identifier that can be seen from the Actions tab on the
METplus GitHub page.

.. figure:: figure/gha-workflow-name.png

Event Control
-------------

The **on** keyword defines which events trigger the workflow
to run. There are currently 4 types of events that trigger this workflow:
**push**, **pull_request**, **workflow_dispatch**, and **release**.
The jobs that are run in this workflow depend on which event has triggered it.
Many jobs are common to multiple events.
To avoid creating multiple workflow .yml files that contain redundant jobs,
an additional layer of control is added within this workflow.
See :ref:`cg-ci-job-control` for more information.

Push
^^^^

::

    on:

      push:
        branches:
          - develop
          - develop-ref
          - 'feature_*'
          - 'main_*'
          - 'bugfix_*'
        paths-ignore:
          - 'docs/**'

      pull_request:
        types: [opened, synchronize, reopened]
        branches:
          - develop
          - 'main_*'
        paths-ignore:
          - 'docs/**'

      workflow_dispatch:
        inputs:
          repository:
            description: 'Repository that triggered workflow'
            required: true
          sha:
            description: 'Commit hash that triggered the event'
            required: true
          ref:
            description: 'Branch that triggered event'
            required: true
          actor:
            description: 'User that triggered the event'
          pusher_email:
            description: 'Email address of user who triggered push event'


This configuration tells GitHub Actions to trigger the workflow when changes
are pushed to the repository and the following criteria are met:

* The branch is named **develop** or **develop-ref**.
* The branch starts with **feature\_**, **main\_**, or **bugfix\_**.
* Changes were made to at least one file that is not in the *docs* directory.

Pull Request
^^^^^^^^^^^^

::

      pull_request:
        types: [opened, reopened, synchronize]
        paths-ignore:
          - 'docs/**'

This configuration tells GitHub Actions to trigger the workflow for
pull requests in the repository and the following criteria are met:

* The pull request was opened, reopened, or synchronized.
* Changes were made to at least one file that is not in the *docs* directory.

The **synchronize** type triggers a workflow for every push to a branch
that is included in an open pull request.
If changes were requested in the pull request review,
a new workflow will be triggered for each push.
To prevent many workflows from being triggered,
developers are encouraged to limit the number of pushes for open pull requests.
Note that pull requests can be closed until the necessary changes are
completed, or :ref:`cg-ci-commit-message-keywords` can be used
to suppress the testing workflow.


Workflow Dispatch
^^^^^^^^^^^^^^^^^

::

      workflow_dispatch:
        inputs:
          repository:
            description: 'Repository that triggered workflow'
            required: true
          sha:
            description: 'Commit hash that triggered the event'
            required: true
          ref:
            description: 'Branch that triggered event'
            required: true
          actor:
            description: 'User that triggered the event'


This configuration enables manual triggering of this workflow.
It allows other GitHub repositories such as MET, METplotpy, and METcalcpy
to trigger this workflow.
It lists the input values that are passed from the external repository.
The inputs include:

* The repository that triggered the workflow, such as *dtcenter/MET*
* The commit hash in the external repository that triggered the event
* The reference (or branch) that triggered the event, such as
  *refs/heads/develop*
* The GitHub username that triggered the event in the external repository
  (optional)

The MET, METcalcpy, METplotpy, and METdataio repositories are configured to
trigger this workflow since they are used in 1 or more METplus use cases.
Each of them triggers the workflow when changes are pushed to its *develop*
branch or to one of its *main_vX.Y* branches. The 'ref' input is used to
determine which METplus branch to run, e.g. changes pushed to *dtcenter/MET*
main_v13.0 trigger a testing workflow that runs on the METplus main_v13.0
branch. Before the 13.0 coordinated release, the component version numbers
differed, so changes pushed to *dtcenter/MET* main_v12.2 ran on the METplus
main_v6.2 branch.

A new testing workflow run cancels an in-progress run for the same branch or
pull request only if both were triggered by the same repository. A run
triggered by a change to MET does not cancel a run for a change pushed to
METplus on the same branch, or a run triggered by METplotpy, but it does
cancel an earlier run triggered by MET. A manual run with no repository
input is treated as triggered by METplus.

In all of these cases the run tests the branch that triggered it. The MET
Docker image is read from the *dtcenter/met-dev* DockerHub repository, which
holds an image for each MET branch, rather than from the *dtcenter/met*
repository, which holds the official releases.

.. _cg-ci-event-release:

Release
^^^^^^^

::

      release:
        types:
          - released

This configuration triggers the workflow when an official METplus release is
published. Pre-releases, such as a release candidate, do not trigger the
workflow because the official releases of the other METplus components do not
exist until the coordinated release is created.

A METplus release is always created after every other METplus component has
been released, so this is the only event that can test the full set of
released components together. Unlike the other events, which test the branch
that triggered the run, a release run obtains the official release of each
component: the *dtcenter/met:X.Y-latest* Docker image and the *vX.Y.Z* tag of
METcalcpy, METplotpy, and METdataio. The *X.Y-latest* MET image is the same
image that is used to build the published METplus release image, and it always
refers to the most recent MET release in that series. The tags of the analysis
components are read from the **metplus/component_versions.py** lookup table,
so that table must be up to date on the branch the release is created from.

Jobs
----

The **jobs** keyword is used to define the jobs that are run in the workflow.
Each item under **jobs** is a string that defines the ID of the job.
This value can be referenced within the workflow as needed.
Each job in the testing workflow is described in its own section.

* :ref:`cg-ci-event-info`
* :ref:`cg-ci-job-control`
* :ref:`cg-ci-get-image`
* :ref:`cg-ci-update-data-volumes`
* :ref:`cg-ci-use-case-tests`
* :ref:`cg-ci-create-output-data-volumes`

.. _cg-ci-event-info:

Event Info
----------

::

    event_info:
      name: "Trigger: ${{ github.event_name != 'workflow_dispatch' && github.event_name || github.event.inputs.repository }} ${{ github.event_name != 'workflow_dispatch' && 'local' || github.event.inputs.actor }} ${{ github.event_name != 'workflow_dispatch' && 'event' || github.event.inputs.sha }}"
      runs-on: ubuntu-latest
      steps:
        - name: Print GitHub values for reference
          env:
            GITHUB_CONTEXT: ${{ toJson(github) }}
          run: echo "$GITHUB_CONTEXT"


This job contains information on what triggered the workflow.
The name of the job contains complex logic to cleanly display information
about an event triggered by an external repository when that occurs.
Otherwise, it simply lists the type of local event (push or pull_request)
that triggered the workflow.

Workflow Triggered by Another Repository:
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

.. figure:: figure/ci-workflow-trigger-external.png

Workflow Triggered by a Push to the METplus Repository:
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

.. figure:: figure/ci-workflow-trigger-local.png

It also logs all of the information contained in the 'github' object that
includes all of the available information from the event that triggered
the workflow. This is useful to see what information is available to use
in the workflow based on the event.

.. figure:: figure/ci-github-context.png

For a **workflow_dispatch** event, this job also writes a summary to the
workflow run's summary page using **.github/jobs/write_trigger_summary.sh**.
For a run triggered by another repository, it lists the pull request that the
commit was merged from (or notes that the commit was pushed directly), the
commit and its author, the branch, and the user who pushed it. For a run
started by hand, it lists who started it and on which branch. In both cases
it also lists any inputs that override the default MET Docker image or
METplotpy, METcalcpy, or METdataio branch.

.. _cg-ci-job-control:

Job Control
-----------

::

    job_control:
      name: Determine which jobs to run
      runs-on: ubuntu-latest

      steps:
        - uses: actions/checkout@v2
        - name: Set job controls
          id: job_status
          run: .github/jobs/set_job_controls.sh
          env:
            commit_msg: ${{ github.event.head_commit.message }}

      outputs:
        matrix: ${{ steps.job_status.outputs.matrix }}
        run_some_tests: ${{ steps.job_status.outputs.run_some_tests }}
        run_get_image: ${{ steps.job_status.outputs.run_get_image }}
        run_get_input_data: ${{ steps.job_status.outputs.run_get_input_data }}
        run_diff: ${{ steps.job_status.outputs.run_diff }}
        run_save_truth_data: ${{ steps.job_status.outputs.run_save_truth_data }}
        external_trigger: ${{ steps.job_status.outputs.external_trigger }}
        branch_name: ${{ steps.job_status.outputs.branch_name }}

This job runs a script called **set_job_controls.sh**
that parses environment variables set by GitHub Actions to determine which
jobs to run. There is :ref:`cg-ci-default-behavior` based on the event that
triggered the workflow and the branch name.
The last commit message before a push event is also parsed to look for
:ref:`cg-ci-commit-message-keywords` that can override the default behavior.

The script also calls another script called **get_use_cases_to_run.sh** that
reads a JSON file that contains the use case test groups.
The job control settings determine which of the use case groups to run.
See :ref:`cg-ci-use-case-groups` for more information.

Output Variables
^^^^^^^^^^^^^^^^

The step that calls the job control script is given an identifier using the
**id** keyword::

        id: job_status
        run: .github/jobs/set_job_controls.sh

Values from the script are set as output variables using the following syntax::

    echo ::set-output name=run_get_image::$run_get_image

In this example, an output variable named *run_get_image*
(set with **name=run_get_image**) is created with the value of a
variable from the script with the same name (set after the :: characters).
The variable can be referenced elsewhere within the job using the following
syntax::

    ${{ steps.job_status.outputs.run_get_image }}

The ID of the step is needed to reference the outputs for that step.

.. note::
   This notation should be referenced directly in the workflow YAML
   file and not inside a script that is called by the workflow.

To make the variable available to other jobs in the workflow, it will need
to be set in the **outputs** section of the job::

        outputs:
          run_get_image: ${{ steps.job_status.outputs.run_get_image }}

The variable **run_get_image** can be referenced by other jobs that include
**job_status** as a job that must complete before starting using the **needs**
keyword::

      get_image:
        name: Docker Setup - Get METplus Image
        runs-on: ubuntu-latest
        needs: job_control
        if: ${{ needs.job_control.outputs.run_get_image == 'true' }}

Setting **needs: job_control** tells the **get_image** job to wait until the
**job_control** job has completed before running. Since this is the case, this
job can reference output from that job in the **if** value to determine if the
job should be run or not.

.. _cg-ci-default-behavior:

Default Behavior
^^^^^^^^^^^^^^^^

On Push
"""""""

When a push event occurs the default behavior is to run the following:

* Create/Update the METplus Docker image.
* Look for new input data.
* Run unit tests.
* Run any use cases marked to run (see :ref:`cg-ci-use-case-tests`).

If the push is on the *develop* or a *main_vX.Y* branch, then all
of the use cases are run.

Default behavior for push events can be overridden using
:ref:`cg-ci-commit-message-keywords`.

On Pull Request
"""""""""""""""

When a pull request is created into the *develop* branch or
a *main_vX.Y* branch, additional jobs are run in automation.
In addition to the jobs run for a push, the scripts will:

* Run all use cases
* Compare use case output to truth data

.. _cg-ci-push-reference-branch:

On Push to Reference Branch
"""""""""""""""""""""""""""

Branches with a name that ends with *-ref* contain the state of the
repository that will generate output that is considered "truth" data.
In addition to the jobs run for a push, the scripts will:

* Run all use cases.
* Create/Update Docker data volumes that store truth data with the use case
  output.

See :ref:`cg-ci-create-output-data-volumes` for more information.

.. _cg-ci-release-behavior:

On Release
""""""""""

When an official METplus release is published, all of the use cases are run
and their output is compared to the truth data for the corresponding
*main_vX.Y* branch. The official release of each METplus component is used
instead of the branch, so this run reports whether the released set of
components works together. See :ref:`cg-ci-event-release` for more
information.

.. _cg-ci-commit-message-keywords:

Commit Message Keywords
^^^^^^^^^^^^^^^^^^^^^^^

The automation logic reads the commit message for the last commit before a
push. Keywords in the commit message can override the default behavior.
Here is a list of the currently supported keywords and what they control:

* **ci-skip-all**: Don't run anything - skip all automation jobs.
* **ci-skip-use-cases**: Don't run any use cases.
* **ci-skip-unit-tests**: Don't run the Pytest unit tests.
* **ci-run-all-cases**: Run all use cases.
* **ci-run-diff**: Obtain truth data and run diffing logic for
  use cases that are marked to run.
* **ci-run-all-diff**: Obtain truth data and run diffing logic for
  all use cases.

.. _cg-ci-get-image:

Create/Update METplus Docker Image
----------------------------------

::

    get_image:
      name: Docker Setup - Get METplus Image
      runs-on: ubuntu-latest
      needs: job_control
      if: ${{ needs.job_control.outputs.run_get_image == 'true' }}
      steps:
        - uses: actions/checkout@v2
        - uses: actions/setup-python@v2
          with:
            python-version: '3.6'
        - name: Get METplus Image
          run: .github/jobs/docker_setup.sh
          env:
            DOCKER_USERNAME: 'dtcenter'
            DOCKER_PASSWORD: ${{ secrets.DOCKER_TOKEN }}
            #SET_MET_IMAGE: met:10.0.0

This job calls the **docker_setup.sh** script.
This script builds a METplus Docker image and pushes it to DockerHub.
The image is pulled instead of built in each test job to save execution time.
The script attempts to pull the appropriate Docker image from DockerHub
(*dtcenter/metplus-dev:BRANCH_NAME*) if it already exists so that unchanged
components of the Docker image do not need to be rebuilt.
This reduces the time it takes to rebuild the image for a given branch on
a subsequent workflow run.

DockerHub Credentials
^^^^^^^^^^^^^^^^^^^^^

The credentials needed to push images to DockerHub are stored in Secret
Environment Variables for the repository. These variables are passed
into the script that needs them using the **env** keyword.

Force MET Version Used for Tests
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

The tests use the MET Docker image that matches the branch being tested: the
*develop* tag for a development version and the *main_vX.Y* tag for a release
branch, both from the dtcenter/met-dev DockerHub repository. When an official
METplus release is published, the *dtcenter/met:X.Y-latest* release image is
used instead. However, there may be an
instance where a change in MET breaks something in another METplus component,
i.e., METplotpy or METviewer, until a corresponding change is made to that
component. If this occurs then some of the METplus use cases may break.

Another situation that may require a different MET Docker image is if there
are changes in a MET feature or bugfix branch that are needed to test changes
in METplus.

To allow the tests to run successfully in these cases, an option was added to
force a specific MET Docker image to be used to build the METplus Docker image
that is used for testing.

In the **testing.yml** workflow file, there is a commented variable called
SET_MET_IMAGE that can be uncommented and set the MET Docker image to use.
This variable is found in the **get_image** job under the **env** section
for the step named "Get METplus Image."

The format of the value is <REPO>:<TAG>
where the DockerHub repo used is dtcenter/<REPO> and the tag used is <TAG>.

Stable releases of MET are found in the
`dtcenter/met DockerHub repo <https://hub.docker.com/r/dtcenter/met>`_
and are named using the X.Y.Z version of the release,
so setting **SET_MET_IMAGE=met:11.1.0** will use dtcenter/met:11.1.0.

Development versions of MET are found in the
`dtcenter/met-dev DockerHub repo <https://hub.docker.com/r/dtcenter/met-dev>`_
and are named using the branch name,
so setting **SET_MET_IMAGE=met-dev:feature_XYZ_info** will use
dtcenter/met-dev:feature_XYZ_info.


.. _cg-ci-update-data-volumes:

Create/Update Docker Data Volumes
---------------------------------

::

    update_data_volumes:
      name: Docker Setup - Update Data Volumes
      runs-on: ubuntu-latest
      needs: job_control
      if: ${{ needs.job_control.outputs.run_get_input_data == 'true' }}
      steps:
        - uses: dtcenter/metplus-action-data-update@v1
          with:
            docker_name: 'dtcenter'
            docker_pass: ${{ secrets.DOCKER_TOKEN }}
            repo_name: ${{ github.repository }}
            data_prefix: sample_data
            branch_name: ${{ needs.job_control.outputs.branch_name }}
            docker_data_dir: /data/input/METplus_Data
            data_repo_dev: metplus-data-dev
            data_repo_stable: metplus-data
            use_feature_data: true

The METplus use case tests obtain input data from Docker data volumes.
Each use case category that corresponds to a directory in
*parm/use_cases/model_applications* has its own data volume that contains
all of the data needed to run those use cases. The MET Tool Wrapper use cases
found under *parm/use_cases/met_tool_wrapper* also have a data volume.
These data are made available on the DTC web server.

This job utilizes the
`dtcenter/metplus-action-data-update <https://github.com/dtcenter/metplus-action-data-update>`_
Github Action.
The logic in this action checks if the tar file on the DTC web server
that contains the data for a use case category has
changed since the corresponding Docker data volume has been last updated.
If it has, then the Docker data volume is regenerated with the new data.
This action is also used by the MET repository.

When new data is needed for a new METplus use case, a directory that is named
after a feature branch is populated with the existing data for the use case
category and the new data is added there. This data is used for testing the
new use case in the automated tests. When the pull request for the new use
case is approved, the new data is moved into the version of the
data that corresponds to the upcoming release (i.e., v4.1)
so that it will be available for future tests. More details on this
process can be found in the :ref:`use_case_input_data` section of the
Add Use Cases chapter of the Contributor's Guide.


.. _cg-ci-unit-tests:

Unit Tests
----------

Unit tests are run via pytest.
Groups of pytests are run in the 'pytests' job.
The list of groups that will be run in the automated tests is found in
.github/parm/pytest_groups.txt.
See :ref:`cg-unit-tests` for more information on pytest groups.

Items in pytest_groups.txt can include::

    * A single group marker name, i.e. wrapper_a
    * Multiple group marker names separated by _or_, i.e. plotting_or_long
    * A group marker name to exclude starting with not_, i.e. not_wrapper

All pytest groups are currently run in a single GitHub Actions job.
This was done because the existing automation logic builds a Docker
environment to run the tests and each testing environment takes a few minutes
to create (future improvements may speed up execution time by running the
pytests directly in the GitHub Actions environment instead of Docker).
Running the pytests in smaller groups serially takes substantially less time
than calling all of the existing pytests in a single call to pytest,
so dividing tests into groups is recommended to improve performance.
Searching for the string "deselected in" in the pytests job log can be used
to see how long each group took to run.

Future enhancements could be made to save and parse this information for each
run to output a summary at the end of the log file to more easily see which
groups could be broken up to improve performance.

.. _cg-ci-use-case-tests:

Use Case Tests
--------------

.. _cg-ci-all-use-cases:

All Use Cases
^^^^^^^^^^^^^

All of the existing use cases are listed in **all_use_cases.txt**,
found in *internal/tests/use_cases*.

The file is organized by use case category. Each category starts with
a line that follows the format::

  Category: <category>

where *<category>* is the name of the use case category.
See :ref:`use_case_categories` for more information. If a use case
being added will go into a new category, 
a new category definition line will have to be added
to this file and the new use case added under it. Each use case
in that category will be found on its own line after this line.
The use cases can be defined using the following formats::

    <index>::<name>::<config_args>
    <index>::<name>::<config_args>::<dependencies>

index
"""""

The index is the number associated with the use case so it can be referenced
easily. The first index number in a new category should be 0.
Each use case added should have an index that is one greater than the previous.
If it has been determined that a use case cannot run in the automated tests,
then the index number should be replaced with "#X" so that it is included
in the list for reference but not run by the tests.

name
""""

This is the string identifier of the use case. The name typically matches
the use case configuration filename without the **.conf** extension.

Example::

    PointStat_fcstGFS_obsGDAS_UpperAir_MultiField_PrepBufr


config_args
"""""""""""

This is the path of the config file used for the use case relative to
*parm/use_cases*.

Example::

    model_applications/medium_range/PointStat_fcstGFS_obsGDAS_UpperAir_MultiField_PrepBufr.conf

If the use case contains multiple configuration files,
they can be listed separated by commas.

Example::

    met_tool_wrapper/GridStat/GridStat.conf,met_tool_wrapper/GridStat/GridStat_forecast.conf,met_tool_wrapper/GridStat/GridStat_observation.conf


.. _cg-ci-dependencies:

dependencies
""""""""""""

If there are additional dependencies required to run the use case,
such as a different Python environment, a list of keywords separated by commas
can be provided.
The :ref:`cg-ci-use-case-dependencies` section contains information
on the keywords that can be used.

Example::

    cycloneplotter_env


.. _cg-ci-use-case-dependencies:

Use Case Dependencies
^^^^^^^^^^^^^^^^^^^^^

.. _cg-ci-conda-environments:

Conda Environments
""""""""""""""""""

The keywords that end with **_env** are Python environments created in Docker
images using Conda that can be used to run use cases. These images are stored
on DockerHub in *dtcenter/metplus-envs* and are named with a tag that
corresponds to the keyword without the **_env** suffix.
The environments were created using Docker commands via scripts that are found
in *internal/scripts/docker_env*.
Existing keywords that set up Conda environments used for use cases,
with the versions of Python packages they contain are:

**py_embed_base_env**

* Python 3.12.0
* xarray 2025.1.2
* netcdf4 1.7.2
* pyyaml 6.0.2

Note: Adding the py_embed_base_env keyword is not necessary if the *py_embed*
keyword is used (see Other Keywords). A Python Embedding use case that only
requires the minimum packages needed to run Python Embedding can use the
version of Python that MET was installed with.
The list of packages is only included here for reference, as other
environments use this environment as a base.

**cfgrib_env**

* Python 3.12.0
* metpy 1.6.3
* netcdf4 1.7.2
* cfgrib 0.9.15
* pygrib 2.1.6

**cycloneplotter_env**

* Python 3.12.0
* cartopy 0.24.0
* matplotlib 3.10.0
* pandas 2.2.3

**geovista_env**

* Python 3.12.0
* geovista 0.5.3
* xarray 2025.1.2
* iris 3.11.1

**h5py_env**

* All packages in py_embed_base_env
* h5py 3.12.1

**icecover_env**

* All packages in py_embed_base_env
* xarray 2025.1.2
* pyresample 1.32.0
* scikit-learn 1.6.1
* pyproj 3.7.0

**metdataio_env**

* Python 3.12.0
* pymysql 1.1.1
* pyyaml 6.0.2
* xarray 2025.1.2
* lxml 5.3.0
* netcdf4 1.7.2

**metplotpy_env**

* Python 3.12.0
* matplotlib 3.10.0
* scipy 1.15.1
* plotly 6.1.1
* xarray 2025.1.2
* netcdf4 1.7.2
* pyyaml 6.0.2
* python-kaleido 1.0.0 
* imageio 2.37.0
* imutils 0.5.4
* scikit-image 0.25.1
* pint 0.24.4
* metpy 1.6.3
* cartopy 0.24.0

**mp_analysis_env**

* All packages in metplotpy_env
* lxml 5.3.0
* pymysql 1.1.1

**netcdf4_env**

* Python 3.12.0
* netcdf4 1.7.2

**pandac_env**

* All packages in metplotpy_env
* pygrib 2.1.6

**pygrib_env**

* All packages in py_embed_base_env
* pygrib 2.1.6
* metpy 1.6.3

**spacetime_env**

**NOTE: This env is not used because pyngl is not supported in Python 3.12.**

* Python 3.10.4
* netCDF4 1.5.8
* xarray 2022.3.0
* scipy 1.8.1
* matplotlib 3.5.2
* pyngl 1.6.1
* pyyaml 6.0

**swpc_metpy_env**

* Python 3.12.0
* xarray 2025.1.2
* netcdf4 1.7.2
* pyyaml 6.0.2
* scipy 1.15.1
* metpy 1.6.3

**weatherregime_env**

* All packages in metplotpy_env
* scikit-learn 1.6.1
* eofs 2.0.0
* cmocean 4.0.3

**xesmf_env**

* Python 3.12.0
* netcdf4 1.7.2
* xarray 2025.1.2
* xesmf 0.8.8
* esmf 8.7.0

**zarr_env**

* All packages in py_embed_base_env
* zarr 3.2.1

Example::

    mp_analysis_env

The above example uses the Conda environment
in *dtcenter/metplus-envs*:**mp_analysis**.vX.Y to run a user script
where X.Y is the version of METplus when the environment was last updated,
e.g., 5.1.
Note that only one dependency that contains the **_env** suffix can be supplied
to a given use case.

If a new use case requires packages that are not included in these environments,
see :ref:`cg-ci-add-conda-env`.

Other Environments
""""""""""""""""""

A few of the environments do not contain Conda environments and
are handled a little differently.

* **gempak_env** - Used if **GempakToCF.jar** is needed for a use
  case to convert
  GEMPAK data to NetCDF format so it can be read by the MET tools.
  Instead of creating a Python environment to use for the use case,
  this Docker image installs Java and obtains the **GempakToCF.jar** file.
  When creating the Docker container to run the use cases,
  the necessary Java files are copied over into the container
  that runs the use cases so that the JAR file can be run by METplus wrappers.
* **gfdl-tracker_env** - Contains the GFDL Tracker application that is used by
  the GFDLTracker wrapper use cases.


Other Keywords
""""""""""""""

Besides specifying Python environments,
there are additional keywords that can be used to set up the environment
to run a use case:

* **py_embed** - Used if a different Python environment is required to
  run a Python Embedding script. If this keyword is included with a Python
  environment, then the MET_PYTHON_EXE environment variable will be set to
  specify the version of Python3 that is included in that environment.

Example::

    pygrib_env,py_embed

In this example, the *dtcenter/metplus-envs*:**pygrib** environment is used to
run the use case. Since **py_embed** is also included, then the following will
be added to the call to run_metplus.py so that the Python embedding script
will use the **pygrib** environment to run::

    user_env_vars.MET_PYTHON_EXE=/usr/local/envs/pygrib/bin/python3

Please see the
`MET User's Guide <https://metplus.readthedocs.io/projects/met/en/latest/Users_Guide/appendixF.html>`_
for more information on how to use Python Embedding.

* **metviewer** - Used if METviewer should be made available to the use case.
  This is typically added for a METdbLoad use case that needs to populate a
  database with MET output.

* **metplus** - Used if a user script needs to call utility functions from the
  metplus Python package. This keyword simply adds the METplus source code
  directory to the PYTHONPATH so that the metplus.util functions can be
  imported. Note that this keyword is not needed unless a different Python
  environment is specified with a "_env" keyword. The version of Python that
  is used to run typical use cases has already installed the METplus Python
  package in its environment, so the package can be imported easily.

* **metdatadb** - Used if the METdataio repository is needed to run. Note that
  this is only needed if using a Conda environment other than metdatadb_env.
  The repository Python code will be installed in the Python environment.

* **cartopy** - Used if cartopy 0.18.0 is needed in the Conda environment.
  Cartopy uses shapefiles that are downloaded as needed. The URL that is used
  to download the files has changed since cartopy 0.18.0 and there have been
  issues where the files cannot be obtained.
  To remedy this issue, the METplus Docker images, which contain the
  Conda environments, including Cartopy, have been modified to download
  the necessary shape files so that they will always be available. These
  files need to be copied from the Docker
  environment image into the testing image. When this keyword is found in the
  dependency list, a different Dockerfile (**Dockerfile.run_cartopy** found in
  *.github/actions/run_tests*) is used to create the testing environment and
  copy the required shapefiles into place.

.. _cg-ci-add-conda-env:

Adding a New Conda Environment
""""""""""""""""""""""""""""""

In METplus v4.0.0 and earlier, a list of Python packages were added to use
cases that required additional packages. These packages were either installed
with pip3 or using a script. This approach was very time consuming as some
packages take a very long time to install in Docker. The new approach involves
creating Docker images that use Conda to create a Python environment that can
run the use case. To see what is available in each of the existing Python
environments, refer to the comments in the scripts found in
*internal/scripts/docker_env/scripts*.

If none of these environments contain the package requirements
needed to run a new use case, a new environment must be added by a METplus developer.
See the instructions below or create a new discussion on the
`METplus GitHub Discussions <https://github.com/login?return_to=https%3A%2F%2Fgithub.com%2Fdtcenter%2FMETplus%2Fdiscussions%2Fnew%2Fchoose>`_
forum.

A **README.md** file can be found in *internal/scripts/docker_env* that
provides commands that can be run to recreate a Docker image if the
conda environment needs to be updated. Please note that Docker must
be installed on the workstation used to create new Docker images and
a DockerHub account with access to the dtcenter repositories must
be used to push Docker images to DockerHub.

The **README.md** file also contains commands to create a conda environment
that is used for the tests locally. Any base conda environments,
such as metplus_base and py_embed_base, must be created locally first
before creating an environment that builds upon these environments.
Please note that some commands in the scripts are specific to
the Docker environment and may need to be rerun to successfully
build the environment locally.

If a new use case requires a Python package that is not available in any of the
existing Conda environments, a new environment should be created.
The following steps should be taken to add a new environment:

1. Create a new script in :code:`internal/scripts/docker_env/scripts/{ENV_NAME}_env.sh`
   that either creates a new conda environment or clones an existing one to
   add new packages. Typically environments are based on :code:`py_embed_base`
   if they will be used for MET Python Embedding or based on :code:`metplotpy` or
   :code:`mp_analysis` if they use METplus Analysis functionality.
   Currently, most other environments are based on :code:`metplus_base` because
   at a minimum they need :code:`python-dateutil`.
   Unless a specific version is required, it is recommended to use the version
   that Conda installs by default.
   If the version number is not known, do not specify a version initially, then
   add it to the script later. See the step about creating environments in
   GitHub Actions for more information.

2. Add a section to the :code:`README.md` file in :code:`internal/scripts/docker_env`
   to include instructions on how to create the environment in Docker and
   locally.

3. Create a new job in :code:`.github/workflows/create_conda_envs.yml` so that
   the environment can be created in GitHub Actions. The job should be
   formatted so the job name matches the environment name and is checked in the
   :code:`if` condition. The dependency (:code:`needs`) should also include
   the base environment and the Dockerfile should be chosen based on the
   environment criteria (e.g., :code:`metplus_base`, :code:`py_embed_base`, or
   :code:`Dockerfile.cartopy` if it contains cartopy).

4. After these files are added, run the **Create Conda Envs** GHA workflow
   from the branch where the files were added via :code:`workflow_dispatch`,
   providing the name of the new environment to create. This workflow
   should run without errors. If the version number was not specified for any
   of the packages, review the log output to determine which version was used.
   Update the script to specify this version to ensure reproducibility.
   For example, if the log output includes something like this::

      #9 61.62   + zarr                     3.2.1  pyhc364b38_0     conda-forge      368kB

   then update the script to specify :code:`zarr==3.2.1`.

5. Add information about the new environment, including all version numbers,
   to the :ref:`cg-ci-conda-environments` section.


**Installing METplus Components**

The scripts used to create the Python environment Docker images
do not install any METplus components,
such as METplotpy, METcalcpy, METdataio, and METplus,
in the Python environment that may be needed for a use case.
This is done because the automated tests
will install and use the latest version (develop) of the packages to
ensure that any changes to those components do not break any existing
use cases. These packages will need to be installed by the user
and need to be updated manually. To install these packages,
activate the Conda environment, obtain the source code from GitHub,
and run "pip3 install ." in the top level directory of the repository.

Example::

    conda activate weatherregime
    git clone git@github.com:dtcenter/METplotpy
    cd METplotpy
    git checkout develop
    git pull
    pip3 install .

**Cartopy Shapefiles**

The cartopy python package automatically attempts to download
shapefiles as needed.
The URL that is used in cartopy version 0.18.0 and earlier no longer
exists, so use cases that need these files will fail if they are
not found locally. If a conda environment uses cartopy, these
shapefiles may need to be downloaded by the user running the use case
even if the conda environment was created by another user.
Cartopy provides a script that can be used to obtain these shapefiles
from the updated URL::

    wget https://raw.githubusercontent.com/SciTools/cartopy/master/tools/cartopy_feature_download.py
    python3 cartopy_feature_download.py cultural physical cultural-extra


.. _cg-ci-use-case-groups:

Use Case Groups
^^^^^^^^^^^^^^^

The use cases that are run in the automated test suite are divided into
groups that can be run concurrently.

The **use_case_groups.json** file (found in *.github/parm*)
contains a list of the use case groups to run together.
In METplus version 4.0.0 and earlier, this list was
found in the *.github/workflows/testing.yml* file.

Each use case group is defined with the following format::

      {
        "category": "<CATEGORY>",
        "index_list": "<INDEX_LIST>",
        "run": <RUN_STATUS>
      }

* **<CATEGORY>** is the category group that the use case is found under in the
  **all_use_cases.txt** file (see :ref:`cg-ci-all-use-cases`).
* **<INDEX_LIST>** is a list of indices of the use cases from
  **all_use_cases.txt** to run in the group.
  This can be a single integer, a comma-separated list of
  integers, and a range of values with a dash, i.e., 0-3.
* **<RUN_STATUS>** is a boolean (true/false) value that determines if the use
  case group should be run. If the workflow job controls are not set to run
  all of the use cases, then only use case groups that are set to true are
  run.

Example::

      {
        "category": "climate",
        "index_list": "2",
        "run": true
      }

This example defines a use case group that contains the climate use case
with index 2 and is marked to run for every push.


.. _cg-ci-subset_category:

Subset Category into Multiple Tests
"""""""""""""""""""""""""""""""""""

Use cases can be separated into multiple test jobs.
In the *index_list* value, define the cases to run for the job.
Use cases are numbered starting with 0 and correspond to the number set in
the **all_use_cases.txt** file.

The argument supports a comma-separated list of numbers. Example::

      {
        "category": "data_assimilation",
        "index_list": "0,2,4",
        "run": false
      },
      {
        "category": "data_assimilation",
        "index_list": "1,3",
        "run": false
      },

The above example will run a job with data_assimilation use cases 0, 2, and
4, then another job with data_assimilation use cases 1 and 3.

It also supports a range of numbers separated with a dash. Example::

      {
        "category": "data_assimilation",
        "index_list": "0-3",
        "run": false
      },
      {
        "category": "data_assimilation",
        "index_list": "4-5",
        "run": false
      },

The above example will run a job with data_assimilation 0, 1, 2, and 3, then
another job with data_assimilation 4 and 5.

Use a combination of commas and dashes to define the list of cases
to run. Example::

      {
        "category": "data_assimilation",
        "index_list": "0-2,4",
        "run": false
      },
      {
        "category": "data_assimilation",
        "index_list": "3",
        "run": false
      },

The above example will run data_assimilation 0, 1, 2, and 4 in one
job, then data_assimilation 3 in another job.

.. _cg-ci-disable_use_case:

Disabling Use Cases
"""""""""""""""""""

Sometimes use cases should not run in the automated test suite.
For example, changes to another repository may break a use case and prevent it
from running successfully until a fix can be applied.
In the meantime, to prevent the use case(s) from failing in the automated tests,
a use case group can be disabled by adding *"disabled": true* in
**use_case_groups.json**::

      {
        "category": "short_range",
        "index_list": "14",
        "disabled": true,
        "run": true
      },

It is recommended to add this key/value pair before the *run* key/value to avoid
having to add a comma to the end of the *run* value.

If the *disabled* value is set to *true*, then the use case group will not run
even if the *run* attribute is set to *true*.

Run Use Cases
^^^^^^^^^^^^^

The **use_case_tests** job is duplicated for each use case group using the
strategy -> matrix syntax::

    strategy:
        fail-fast: false
        matrix: ${{fromJson(needs.job_control.outputs.matrix)}}

**fail-fast** is set to false so that the rest of the use case test jobs will
run even when one of them fails. The **matrix** value is a list of use
case categories and indices that is created in the :ref:`cg-ci-job-control`
job. Each value in the list is referenced in the job steps with
**${{ matrix.categories }}**::

    - name: Run Use Cases
      uses: ./.github/actions/run_tests
      id: run_tests
      with:
        categories: ${{ matrix.categories }}

The logic that runs the use cases is contained in a custom GitHub Action
that is found in the METplus repository.

Obtaining Input Data
""""""""""""""""""""

Each use case category has a corresponding Docker data volume that contains
the input data needed to run all of the use cases. The data volume is obtained
from DockerHub and mounted into the container that will run the use cases
using the **\-\-volumes-from** argument to the **docker run** command.

Build Docker Test Environment
"""""""""""""""""""""""""""""

A `Docker multi-stage build <https://docs.docker.com/build/building/multi-stage/>`_
is used to create the Docker environment to run the use cases.
The Docker images that contain the :ref:`cg-ci-use-case-dependencies` are
built and the relevant files (such as the Conda environment files) are
copied into the METplus image so that they will be available when running
the use cases.

Setup Use Case Commands
"""""""""""""""""""""""

Before **run_metplus.py** is called to run the use case,
some other commands are run in the Docker container.
For example, if another METplus Python component such as
METcalcpy, METplotpy, or METdataio are required for the use case,
the **develop** branch of those repositories is obtained and the Python code
is installed in the Python (Conda) environment that will be used to
run the use case.

Run the Use Cases
"""""""""""""""""

The **run_metplus.py** script is called to run each use case.
The **OUTPUT_BASE** METplus configuration variable is overridden to
include the use case name identifier defined in
the :ref:`cg-ci-all-use-cases` file to isolate all of the output for each
use case. If any of the use cases contain an error, then the job for the
use case group will fail and display a red X next to the job on the
GitHub Actions webpage.

Difference Tests
^^^^^^^^^^^^^^^^

After all of the use cases in a group have finished running, the output
that was generated is compared to the truth data to determine if any of
the output was changed. The truth data for each use case group is stored
in a Docker data volume on DockerHub. The **diff_util.py** script
(found in *metplus/util*) is run to compare all of the output files in
different ways depending on the file type.

The logic in this script could be improved to provide more robust testing.
For example, the logic to compare images has been disabled because the
existing logic was reporting false differences.

If any differences were found, then the files that contained the differences
are copied into a directory so they can be made available in an artifact.
The files are renamed to include an identifier just before the extension
so that it is easy to tell which file came from the truth data and which came
from the new output.

.. _cg-ci-create-output-data-volumes:

Create/Update Output Data Volumes
---------------------------------

::

    create_output_data_volumes:
      name: Create Output Docker Data Volumes
      runs-on: ubuntu-latest
      needs: [use_case_tests]
      if: ${{ needs.job_control.outputs.run_save_truth_data == 'true' }}
      steps:
        - uses: actions/checkout@v2
        - uses: actions/download-artifact@v2
        - run: .github/jobs/create_output_data_volumes.sh
          env:
            DOCKER_USERNAME: 'dtcenter'
            DOCKER_PASSWORD: ${{ secrets.DOCKER_TOKEN }}

Differences in the use case output may be expected.
The most common difference is new data from a newly added use case that is
not found in the truth data. If all of the differences are determined to be
expected, then the truth data must be updated so that the changes are included
in future difference tests.
All of the artifacts with a name that starts with **use_cases_** are downloaded
in this job. Data from each group is copied into a Docker image and pushed
up to DockerHub, replacing the images that were used for the difference tests.
See :ref:`cg-ci-push-reference-branch` for information on which events
trigger this job.

Output (Artifacts)
------------------

Error Logs
^^^^^^^^^^

If there are errors in any of the use cases, then the log file from the run
is copied into a directory that will be made available at the end of the
workflow run as a downloadable artifact. This makes it easier to review all
of the log files that contain errors.

Output Data
^^^^^^^^^^^

All of the output data that is generated by the use case groups are saved as
downloadable artifacts. Each output artifact name starts with **use_cases_**
and contains the use case category and indices. This makes it easy to obtain
the output from a given use case to review.

Diff Data
^^^^^^^^^

When differences are found when comparing the new output from a use case to
the truth data, an artifact is created for the use case group. It contains
files that differ so that the user can download and examine them. Files that
are only found in one or the other are also included.

.. _cg-ci-custom-actions:

Custom GitHub Actions
=====================

Custom actions are designed to handle common functionality that is needed by
multiple GitHub Actions workflows across multiple METplus GitHub repositories.
Each custom action is stored in its own GitHub repository.
Navigate to the GitHub repository for a custom action to learn more about
using it.

Custom actions in METplus may be implemented as Docker container actions,
JavaScript actions, or composite actions. Composite actions are the
preferred approach for new development going forward, since they avoid
Docker image build/pull overhead and are not restricted to Linux runners.

Free Disk Space
---------------

Removes files that are not used by METplus workflows from the
GitHub Actions runner environment to free up disk space.

`dtcenter/metplus-action-free-disk-space <https://github.com/dtcenter/metplus-action-free-disk-space>`_

.. warning:: **DO NOT USE THIS ACTION WITH SELF-HOSTED RUNNERS!**

Scan Docker Images
------------------

Scans Docker images for Common Vulnerabilities and Exposures (CVEs).

`dtcenter/metplus-action-scan-docker-images <https://github.com/dtcenter/metplus-action-scan-docker-images>`_

Data Update
-----------

Query web server and update data volumes used for testing.

`dtcenter/metplus-action-data-update <https://github.com/dtcenter/metplus-action-data-update>`_

Trigger METplus Use Cases
-------------------------

Trigger a METplus testing workflow to ensure that changes to other METplus component repositories do not
break METplus use case functionality.

`dtcenter/metplus-action-trigger-use-cases <https://github.com/dtcenter/metplus-action-trigger-use-cases>`_

Create Checksum for Release
---------------------------

Add a checksum to a release

`dtcenter/metplus-action-release-checksum <https://github.com/dtcenter/metplus-action-release-checksum>`_

Check Documentation Links
-------------------------

Runs Sphinx's ``linkcheck`` builder against a METplus component's
documentation to identify broken external links.

`dtcenter/metplus-action-linkcheck <https://github.com/dtcenter/metplus-action-linkcheck>`_
