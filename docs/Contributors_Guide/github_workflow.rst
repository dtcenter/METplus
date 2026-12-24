.. _github-workflow:

***************
GitHub Workflow
***************

How METplus Releases are Created
================================

The branching model employed by the METplus GitHub repository is similar to
that described in
`A successful Git branching model <https://nvie.com/posts/a-successful-git-branching-model/>`_,
where new or updated code is created on a 'feature' branch that is based on
the `dtcenter/METplus GitHub 'develop' branch <https://github.com/dtcenter/METplus/tree/develop>`_.

The feature branch is named after the corresponding GitHub issue:

*feature_<Github Issue number>_<brief_description>*


When work is complete, the code in the feature branch is merged into the
develop branch.  When a release candidate for METplus has been determined,
then the develop branch is used to create a main_vx.y release of METplus,
which includes data tarballs for use in running use cases.

.. _wo-development-project:

GitHub Projects to Manage Development
=====================================

Software development for official METplus releases is organized into development cycles.
While the length of a development cycle can vary widely, they are nominally 6 weeks long.
GitHub issues and pull requests assigned to each cycle are either completed during the
time window for that cycle or reassigned to a future development cycle.


Each development cycle culminates in the creation of a software release. The
:ref:`releaseTypes` section describes the various types of software releases
(development, official, or bugfix).  Each development cycle culminates in a beta release,
a release candidate, or the official release. Generally, a **beta** development cycle results
in a **beta** development release while an **rc** development cycle results in an **rc**
development release.


The METplus team uses GitHub projects to manage these development cycles as well as the support
of official releases.  In earlier versions, each development cycle was managed by an individual
GitHub project but more recent versions use a single GitHub project to manage all of the
development cycles.  Listed below are instructions for creating a single GitHub project to
manage development toward a new official release.  Note that sufficient permissions in GitHub
are required to perform the following steps.


1. Create a **New project**.

   - From the `DTCenter GitHub Projects page <https://github.com/orgs/dtcenter/projects?query=is%3Aopen>`_,
     select the **New project** button.

   - In the **Create Project** popup window, select the
     **Project templates: From your organization** option on the left side,
     click on **[TEMPLATE] METplus-X.Y Development**,
     change the title to **METplus-X.Y Development**
     (e.g., **METplus-6.1 Development**),
     then click the **Create Project** button.

2. Update the project **Settings**.

   - Click on the three dots to the right of the project name to see **More options**
     and select **Settings**.  Modify these settings as follows.

      - Add a description: Add **Development toward {METplus Component} version {Target Version Number}.**

      - README: Add additional details as needed to the **README** section.  Projects managing development
        for multiple repositories, such as METplus-Analysis, should list the target version number for
        each repository.

      - Scroll down to the **Danger zone** and change **Visibility** from its default value of **Private**
        to **Public**.

      - Scroll up and click on the green **Save changes** button.

   - Select **Manage access** on the left hand navigation bar.

      - By default, the project creator has **Admin** access.

      - Add **Admin** access for any user with that level of access to any one
        of the repositories managed by this project.
        To add access, enter GitHub usernames under **Invite collaborators**,
        change role to **Admin**, and click the **Invite** button.

      - Add **Write** access for the **METplus** group.
        To add access, enter METplus under **Invite collaborators**,
        change role to **Write**, and click the **Invite** button.

   - Click the back arrow to return to the project page.

3. Create project **Views** for beta cycles.

   - Each view appears as a tab on the project page.
     Create a new view for each known betaN cycle as described below.

      - Click on the down arrow next to the **RC 1** tab and select **Duplicate view**.

      - The new view will be added to the end (right) of the existing tabs.
        Click on the down arrow next to it, click **Rename view**,
        rename it as **Beta 1**, and hit **Enter**.

      - Modify the search criteria next to the magnifying glass icon to change
        **cycle:"RC 1"** to **cycle:"Beta 1"**.

      - Click on the down arrow next to the tab and click the green **Save** button.

      - Drag the tab to the left so it appears first.

      - Repeat for any other known Beta N development cycles.

4. Create cycles for each beta.

   - Click on the *...* icon at the top right of the project board,
     click on **Settings**, then click on **Cycle** in the left menu.

   - Click the **+ Add Iteration** button, rename the new cycle to **Beta N**,
     and adjust the dates. Be sure to adjust any other cycles that may have
     shifted from the changes.

   - Click on the green **Save** button.

5. Refine the project settings, development cycle dates, and views, as needed,
   based on the preferences of the development team.

6. Link the new project to each repository.

   - Navigate to the project page for each METplus component repository:

      - `METplus <https://github.com/dtcenter/METplus/projects>`_,
        `MET <https://github.com/dtcenter/MET/projects>`_,
        `METviewer <https://github.com/dtcenter/METviewer/projects>`_,
        `METexpress <https://github.com/dtcenter/METexpress/projects>`_,
        `METplotpy <https://github.com/dtcenter/METplotpy/projects>`_,
        `METcalcpy <https://github.com/dtcenter/METcalcpy/projects>`_,
        `METdataio <https://github.com/dtcenter/METdataio/projects>`_

   - Click the **Link a project** button and find/select this newly created project.

.. _wo-support-project:

GitHub Projects to Manage Support
=================================

Support for coordinated METplus releases is managed using a *single* GitHub project
for all components.  Bugfix issues and the corresponding pull request fixes are added
to that support project.  Each fix is assigned to the current bugfix milestone of
the corresponding source code repository.


The :ref:`releaseTypes` section describes the various types of software releases
(development, official, or bugfix).  The GitHub support project contains issues and
pull requests that apply only to bugfix releases.


Listed below are instructions for creating a GitHub project to manage support after an
official coordinated METplus release.  Note that sufficient permissions in GitHub are
required to perform the following steps.


1. Create a **New project**.

   - From the `DTCenter GitHub Projects <https://github.com/orgs/dtcenter/projects>`_
     page, select the **New project** button.

   - In the **Create Project** popup window, select the
     **Project templates: From your organization** option on the left side,
     then click on **[TEMPLATE] Coordinated METplus-X.Y Support**,
     change the title to **Coordinated METplus-X.Y Support**
     (e.g., **Coordinated METplus-6.1 Support**),
     then click the **Create Project** button.

2. Update the project **Settings**.

   - Click on the three dots to the right of the project name to see **More options**
     and select **Settings**.  Modify these settings as follows.

      - Add a description: Add **Issues related to support for the METplus X.Y
        coordinated release.**

      - README: List the X.Y version number for each METplus component contained within
        the coordinated release.

      - Scroll down to the **Danger zone** and change **Visibility** from its default value
        of **Private** to **Public**.

      - Scroll up and click on the green **Save changes** button.

   - Select **Manage access** on the left hand navigation bar.

      - By default, the project creator has **Admin** access.

      - Add **Admin** access for any user with that level of access to any one
        of the repositories managed by this project.
        To add access, enter GitHub usernames under **Invite collaborators**,
        change role to **Admin**, and click the **Invite** button.

      - Add **Write** access for the **METplus** group.
        To add access, enter METplus under **Invite collaborators**,
        change role to **Write**, and click the **Invite** button.

   - Click the back arrow to return to the project page.

3. Refine the project settings and views, as needed, based on the preferences of the support team.

4. Link the new project to each repository.

   - Navigate to the project page for each METplus component repository:

      - `METplus <https://github.com/dtcenter/METplus/projects>`_,
        `MET <https://github.com/dtcenter/MET/projects>`_,
        `METviewer <https://github.com/dtcenter/METviewer/projects>`_,
        `METexpress <https://github.com/dtcenter/METexpress/projects>`_,
        `METplotpy <https://github.com/dtcenter/METplotpy/projects>`_,
        `METcalcpy <https://github.com/dtcenter/METcalcpy/projects>`_,
        `METdataio <https://github.com/dtcenter/METdataio/projects>`_

   - Click the **Link a project** button and find/select this newly created support project.

.. _wo-github-labels:

GitHub Labels to Organize Issues
================================

The METplus system consists of several software components, each with its own GitHub
repository.  Each issue in the METplus component repositories is assigned multiple
labels to keep the work well-organized.  Each label begins with a prefix to indicate
its category and, generally, all labels of the same category share a common color.
Over 70 labels common to all METplus component repositories fall into the following
categories:


  - **alert** labels are colored yellow, are added to each new issue by default, but
    are intended to be addressed and removed by the time work for the issue begins.

  - **component** labels are colored blue and roughly categorize the work by topic.
    Additional repository-specific **component** labels are encouraged.

  - **priority** labels are colored green, yellow, or red to indicate priority level.

  - **pull request** labels are colored light green and, unlike the other
    categories, are applied to pull requests rather than issues. They flag
    pull requests that change what users see, for reviewers, for release
    notes, and for anyone comparing output across versions. Apply each one
    that fits, based on the changes actually made rather than on the
    pull request's intent:

    - **pull request: MODIFIES OUTPUT FORMAT** when the pull request adds,
      removes, renames, or reorders anything in the layout of an output
      file. That includes columns, line types, output files and their
      names, and NetCDF variables, dimensions, and attributes. Additions
      count, since they still break readers that parse by position.

    - **pull request: MODIFIES OUTPUT DATA** when any existing output value
      changes, which in practice means the unit test or use case truth
      data needs to be updated. A change that alters only log messages
      does not qualify. Adding a column, line type, or variable also
      changes the truth data, but on its own needs only **MODIFIES OUTPUT
      FORMAT**. Apply both labels when the layout changes and existing
      values change too.

    - **pull request: MODIFIES CONFIG OPTIONS** when the pull request adds,
      removes, or renames a configuration option, changes a default value,
      or changes which values an option accepts or what an existing
      setting does. A change in meaning counts even when the name and
      syntax of the option are unchanged.

  - **reporting** labels are colored light orange and are generally assigned by
    project managers to indicate where progress on this work will be reported.

  - **requestor** labels are colored purple and indicate which organization(s) have
    requested the work.

  - **required** labels are colored pink and indicate whether the work is actually
    required for the development cycle and/or official release to which it has been
    assigned.

  - **type** labels are colored tan and differentiate between, for example, bugfixes,
    new features, enhancements, and miscellaneous tasks. Generally, each type label
    corresponds to a GitHub issue template.  Additional repository-specific **type**
    labels are supported.

The other label categories describe the issue and should not be applied to
its pull request.

In general, new **alert**, **priority**, **reporting**, and **requestor** labels
should be added to this common location and defined consistently across all
METplus repositories.  Each repository should define a relevant set of **component**
labels since they will vary widely depending on the code base.  New **type** labels
should only be added to a repository when a corresponding GitHub issue template is
also added to its :code:`.github/ISSUE_TEMPLATE` directory.


.. _wo-update-labels:

Managing Labels with update_labels.sh
-------------------------------------

The common labels are defined and managed by files in the
:code:`.github/labels` directory of the METplus repository:

  - :code:`common_labels.txt` defines the name, color, description, and archived
    state for each of the labels common to all METplus repositories. It contains
    one JSON object per line, as accepted by the GitHub labels API:

    .. code-block:: none

      {"name": "type: bug","color": "e5bf7e","description": "Fix something that is not working","archived": false}

  - :code:`update_labels.sh` manages the labels for all of the METplus component
    repositories, either by synchronizing them with :code:`common_labels.txt` or
    by operating on individual labels.

How It Works
^^^^^^^^^^^^

The script uses the `GitHub CLI <https://cli.github.com>`_ (:code:`gh`),
which must be installed and authenticated by running :code:`gh auth login`
before use. The :code:`--sync` option also requires
`jq <https://jqlang.org>`_.

Note that the script **DOES NOT** actually add, modify, or delete any labels
directly. Instead, it queries each repository, generates the :code:`gh`
commands for the requested actions, and writes them to shell scripts in the
:code:`.github/labels/commands` sub-directory:

  - :code:`update_labels_<repo>_cmd.sh` contains the commands for a single
    METplus repository.

  - :code:`update_labels_all_cmd.sh` runs each of the per-repository command
    files listed above.

Each run first removes the command files left over from any previous run, so
the :code:`commands` sub-directory only contains the commands from the most
recent one. Each generated command file stops at the first command that fails.

If any GitHub query for a repository fails, no commands are written for that
repository, since an incomplete set of commands could, for example, archive a
label before its issues and pull requests are reassigned. The script reports
the skipped repositories and exits with a non-zero status, so they can be
processed again using the :code:`--repos` option.

The user should carefully review the generated commands before running
:code:`update_labels_all_cmd.sh` to apply them. The commands are written in
dependency order (unarchive, create, rename/merge/update, assign, archive,
strip, delete), so that a label can be created, assigned, and archived in a
single run.

When a run creates a label that is not yet defined in
:code:`common_labels.txt`, the script also prints the line that would define
it there, ready to be copied into that file if the label should be common to
all repositories.

Note that *archiving* a label retains its history on existing issues and pull
requests but prevents it from being added to new ones, whereas *deleting* a
label removes it everywhere and cannot be undone. Archiving is the preferred
way to retire a label.

Options
^^^^^^^

Run :code:`.github/labels/update_labels.sh --help` for the complete usage
statement. The options are summarized below:

.. list-table::
   :header-rows: 1
   :widths: 30 70
   :class: wrap-table

   * - Option
     - Description
   * - :code:`--sync [FILE]`
     - Make every repository match the common label definitions in
       :code:`common_labels.txt` (or FILE), creating missing labels and
       correcting colors, descriptions, and archived state.
   * - :code:`--prune`
     - With :code:`--sync`, also delete repository labels that are not
       defined in the label file. The repository-specific **component** and
       **type** labels are always kept, as are archived labels.
   * - :code:`--create "NAME"`
     - Create label NAME in each repository that does not already define it.
       Requires :code:`--color`.
   * - :code:`--delete "NAME"`
     - Permanently delete label NAME, removing it from every issue and pull
       request.
   * - :code:`--assign "NEW"`
     - Add label NEW to every *open* issue and pull request.
   * - :code:`--assign "OLD=>NEW"`
     - Add label NEW to every *open* issue and pull request labeled OLD,
       leaving OLD in place. If NEW does not exist, it is created with the color
       and description of OLD.
   * - :code:`--unassign "NAME"`
     - Remove label NAME from every *open* issue and pull request, keeping the
       label itself.
   * - :code:`--strip-archived`
     - Remove every archived label from the *open* issues and pull requests,
       leaving their history on closed ones intact.
   * - :code:`--rename "OLD=>NEW"`
     - Rename label OLD to NEW, preserving its existing assignments. If label
       NEW already exists, merge OLD into it instead by adding NEW to every open
       and closed issue and pull request labeled OLD and then deleting label
       OLD.
   * - :code:`--update "NAME"`
     - Update the color and/or description of label NAME in place.
   * - :code:`--archive "NAME"`
     - Archive label NAME.
   * - :code:`--unarchive "NAME"`
     - Restore previously archived label NAME.
   * - :code:`--color HEX`
     - Set the color of the label named by the preceding :code:`--create`,
       :code:`--assign`, :code:`--rename`, or :code:`--update` option.
   * - :code:`--description TEXT`
     - Set the description of the label named by the preceding
       :code:`--create`, :code:`--assign`, :code:`--rename`, or
       :code:`--update` option.
   * - :code:`--repos "R1 R2 ..."`
     - Space-separated list of repositories to process. Defaults to all of the
       METplus repositories.
   * - :code:`--org ORG`
     - GitHub organization. Defaults to :code:`dtcenter`.

Examples
^^^^^^^^

Step-by-step examples of common tasks, such as adding a new common label,
adding a custom label to a single repository, and replacing an existing label
with a new one, are provided in the
`README.md <https://github.com/dtcenter/METplus/blob/develop/.github/labels/README.md>`_
file of the :code:`.github/labels` directory.



Sequence of Events - Contributing Code
======================================

*Prerequisite:*

The user must set up a GitHub account if one does not already exist.
Log into the account.  For more information about GitHub accounts, please refer
to the GitHub Documentation on
`GitHub accounts <https://docs.github.com/en/account-and-profile/how-tos/account-management/creating-an-account-on-github>`_.


Workflow Overview
-----------------

Contributors will follow these instructions for new development.
Detailed instructions for each item can be found below or by clicking the link.

#. :ref:`wo-find-issue`
#. :ref:`wo-fork-repo`
#. :ref:`wo-clone-repo`
#. :ref:`wo-set-upstream`
#. :ref:`wo-feature-branch`
#. :ref:`wo-make-changes`
#. :ref:`wo-commit-changes`
#. :ref:`wo-push-changes`

.. _wo-find-issue:

Find or Create a GitHub Issue
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

* Go to the `METplus repository <https://github.com/dtcenter/METplus>`_  and
  click on the `Issues tab <https://github.com/dtcenter/METplus/issues>`_.

* Search for an existing issue that describes the contribution.
  If one exists, take note of the issue number.
  If one cannot be found, create a
  `new Discussion <https://github.com/login?return_to=https%3A%2F%2Fgithub.com%2Fdtcenter%2FMETplus%2Fdiscussions%2Fnew>`_ on
  the METplus GitHub Discussions page to ask if an issue should be created.

* If creating a new issue, select the
  `"New Issue" <https://github.com/login?return_to=https%3A%2F%2Fgithub.com%2Fdtcenter%2FMETplus%2Fissues%2Fnew%2Fchoose>`_ button
  and review the categories of issues (e.g., Bug report, Documentation,
  Enhancement request, New feature request, New use case, Sub-Issue, Task).  Find an appropriate
  category and click on "Get Started" next to the category.

  Create a short, but descriptive title. In the 'write' window, follow the
  directions and fill in the template.  Add any additional comments/details.
  When filling in the template, be sure to "Define the PR metadata, as
  permissions allow. Select: **Assignee(s), Project(s)**, and **Milestone**". 

  Before an issue is created, a "Project" can be selected, but there is no
  option to select a cycle.

  .. image:: figure/1Issue-before-created.png
    :width: 400

  After the issue is created, more options appear under the "Project" section.

  .. image:: figure/2Issue-after-created.png
    :width: 400

  Click the "Status" drop down and select "Todo".

  .. image:: figure/3Issue-set-status.png
    :width: 400

  Click on "+1 more" then under "Cycle", click "Choose an iteration" and
  select the current development cycle.

  .. image:: figure/4Issue-plus-one-set-cycle.png
    :width: 400

  After selecting the appropriate "Cycle", be sure to remove the
  **alert: NEED CYCLE ASSIGNMENT** label, which is added by default.

  If the description of the issue is clear and does not need further
  definition, be sure to remove the **alert: NEED MORE DEFINITION**
  label, which is added by default.

.. _wo-fork-repo:

Fork the dtcenter/METplus Repository
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

* **If the contributor has write access to the dtcenter/METplus repository,
  then forking the repository is not necessary.** If so, skip to the
  instructions related to creating a fork and keeping the fork in sync with
  the dtcenter/METplus repository.

* Retrieve a copy of the source code by forking the *dtcenter/METplus*
  repository into the user's own GitHub repository. Click on the **Fork**
  button in the upper right hand side of the
  `METplus repository <https://github.com/dtcenter/METplus>`_.

* Verify that your GitHub username is shown in the **Owner** pull down menu.
  If it is not, then the forked repository likely already exists. If so,
  continue to :ref:`wo-clone-repo`.

* Unselect the checkbox that says *Copy the main_vX.Y branch only*.

* The web page will refresh to the GitHub repository. For example:

  .. code-block:: ini

    https://github.com/{github-username}/METplus

  Where *{github-username}* is the user's GitHub username.
  An entire copy of the *dtcenter/METplus* GitHub repository is now in the
  user's area.

.. _wo-clone-repo:

Clone the Repository Locally
^^^^^^^^^^^^^^^^^^^^^^^^^^^^

* Change directories to a working directory. From the command line,
  enter the following:

  .. code-block:: ini

    git clone https://github.com/{github-username}/METplus

  replacing *{github-username}* with the user's GitHub username.
  If not working from a fork, then use *dtcenter*.

* Change directories to the METplus directory:

  .. code-block:: ini

    cd METplus

  This is the local METplus repository.

.. _wo-set-upstream:

Set Upstream Remote
^^^^^^^^^^^^^^^^^^^

* **If working from the dtcenter/METplus repository, skip this step.**

* Add a remote named origin to the clone of the local Git repository, which
  will allow changes to be pushed to the repository that was forked above.

  .. code-block:: ini

    git remote add upstream https://github.com/dtcenter/METplus

* To verify that the upstream and origin are correct, at the command
  line enter:

  .. code-block:: ini

    git remote -v

  Something like the following will be output:

  .. code-block:: ini

    origin      https://github.com/{github-username}/METplus (fetch)
    origin      https://github.com/{github-username}/METplus (push)
    upstream    https://github.com/dtcenter/METplus (fetch)
    upstream    https://github.com/dtcenter/METplus (push)

  where *{github-username}* is the user's GitHub username.

.. _wo-feature-branch:

Create a Feature Branch
^^^^^^^^^^^^^^^^^^^^^^^

* Generate a feature branch from the *develop* branch for new development
  following this naming convention:

  *feature_<Github Issue number>_<brief_description>*

  For example, for GitHub issue #777 that creates new wrapper xyz, the
  feature branch would be named:

  *feature_777_wrapper_xyz*


* Create the feature branch based off the develop branch:

  .. code-block:: ini

    git fetch upstream develop
    git checkout develop

* Verify the current development branch is active by running:

  .. code-block:: ini

    git branch

  Something like the following will be output:

  .. code-block:: ini

    * develop
    main_v4.1

  The asterisk (*) indicates the active branch.

* Ensure that the develop branch is in sync with the upstream develop branch:

  .. code-block:: ini

   git fetch upstream
   git merge upstream/develop
   git push origin develop

* Create and checkout the feature branch. For example:

  .. code-block:: ini

    git checkout -b feature_777_wrapper_xyz

  replacing *feature_777_wrapper_xyz* with the feature branch name.

* Verify that the user is working in the correct branch by running:

  .. code-block:: ini

    git branch

  Something like the following will be output:

  .. code-block:: ini

    develop
    main_v4.1
    * feature_777_wrapper_xyz

  The asterisk (*) indicates the active branch.

.. _wo-make-changes:

Make Changes to Code in the Feature Branch
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Users should make changes to their feature branch and commit changes to their
local repository.

* If adding a new METplus use case:

    * Follow the instructions on the :ref:`adding-use-cases` section of the
      Contributor's Guide.

* If making code changes:

    * Follow the coding standards in the :ref:`codingstandards` section of the
      Contributor's Guide.

    * Add unit tests using the pytest framework

    * Add documentation

* If the changes affect what users of the last release will see:

    * Add an entry for the GitHub issue to the release notes under the
      current version in the :ref:`release-notes`. Adding entries as the
      work is done reduces the work needed when the release is created.

    * Update the :ref:`upgrade-instructions` if users upgrading from the
      last release will need to change anything, such as their configuration
      files.

    * Neither is needed for changes to functionality that has not been
      released yet, such as a fix for a bug introduced during the current
      development cycle.

* If working in a forked repository, keep the fork in sync with the origin
  repository:

    * New changes to the origin repository may be added by others during
      development. Periodically apply these changes to the feature branch to
      avoid conflicts.

    * To merge the latest changes from the origin develop branch into the
      feature branch, run the following from the feature branch:

  .. code-block:: ini

    git fetch upstream
    git merge upstream/develop

  The *fetch* command obtains all new changes from the upstream (dtcenter)
  repository.
  The *merge* command merges the latest changes from the upstream develop
  branch into the feature branch.

* If not working in a forked repository, keep the feature branch in sync with
  the develop branch:

  .. code-block:: ini

    git fetch
    git merge develop

* If the console output includes the text *CONFLICT*, then there are
  conflicts between the two branches that must be resolved manually.
  Refer to the GitHub documentation for help with
  `Resolving a merge conflict using the command line <https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/resolving-a-merge-conflict-using-the-command-line>`_

.. _wo-commit-changes:

Commit Changes to Feature Branch
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

* View all files that have changed since the last commit:

  .. code-block:: ini

    git status

* It is recommended to group related changes into a single commit.
  Mark files to be committed using the *git add* followed by the filename:

  .. code-block:: ini

    git add <filename1>
    git add <filename2>

* Check the status again to verify that the correct files have been staged
  for commit:

  .. code-block:: ini

    git status

* Commit the files by running the *git commit* command. The -m argument can
  be used to add a commit message to describe the changes.

  .. code-block:: ini

    git commit

  A popup window will appear. Enter a description about this commit, using the
  editor the user selected when the Git account was set up.
  Please refer to the
  `Git Setup <https://git-scm.com/book/en/v2/Getting-Started-First-Time-Git-Setup>`_
  documentation on configuring a Git account.

  For the first line of the commit comment, enter a brief description,
  such as the GitHub
  Issue number and a brief description.  On the second and subsequent lines,
  provide a detailed description of the changes/additions that were made.

  **Note**: It is a best practice to commit one change per commit,
  rather than wait
  until there are multiple changes to include in one commit.

* Alternatively, the -m argument can be used to add a commit message to
  describe the changes.

  .. code-block:: ini

    git commit -m "{commit_message}"

  where {commit_message} is a descriptive message about the changes.


.. _wo-push-changes:

Push the Feature Branch to GitHub
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Pushing changes up to GitHub periodically is recommended to avoid losing
progress by relying on the local copy of the changes.

* To push changes to GitHub, run the following:

  .. code-block:: ini

    git push origin <feature_777_wrapper_xyz>

  replacing *<feature_777_wrapper_xyz>* with the feature branch name


.. _pull-request-browser:
  
Open a Pull Request
^^^^^^^^^^^^^^^^^^^

* To request to have the changes be incorporated into the remote repository
  (i.e., the
  `GitHub METplus repository <https://github.com/dtcenter/METplus>`_).

* An authorized METplus developer will need to approve the request and
  then merge the files into the repository's develop branch.
  The develop branch will be used to create a future METplus release.

* If working from a fork, navigate to
  https://github.com/<github-user>/METplus where *<github-user>* is
  the user's GitHub username. If working from a branch in the dtcenter
  organization, navigate to https://github.com/dtcenter/METplus

* Click the 'Pull Requests' tab and click the green "New pull request" button.

* If working from a fork, a web page with four grey buttons should appear:

  * On the left-most button (for setting the base repository),
    make sure the 'base repository:dtcenter/METplus' is selected.

  * For the base button, make sure to select 'base:develop'.

  * For the head repository button, make sure to select
    'head repository:<your-github-user>/METplus'
    with the appropriate replacement for
    <your-github-user>.

  * For the compare button, make sure to select
    'compare:<your_feature_branch>'
    where <your_feature_branch> corresponds to the feature branch
    where the changes have been made (e.g., feature_777_wrapper_xyz).

* If working from a branch in the dtcenter organization, there should be
  two grey buttons.

  * For the **base** button, select *develop*.
  * For the **compare** button, select the feature or bugfix branch.

* In the 'write' window, follow the directions and fill in the template.
  Add any additional comments/details.  When filling in the template,
  be sure to "Define the PR metadata, as permissions allow.
  Select: **Reviewer(s), Project(s)**, and **Milestone**". Also apply any
  of the **pull request** labels that fit the changes, as described in
  :ref:`wo-github-labels`. When selecting a
  reviewer, internal contributors submitting pull requests should select
  the appropriate reviewer(s) and let the reviewer know that the pull
  request has been assigned to them. If external contributors are unsure
  who to assign as a reviewer, create a post in the
  `METplus GitHub Discussions Forum <https://github.com/dtcenter/METplus/discussions>`_
  asking for help with the assignment of a reviewer.
      
* When everything looks satisfactory, click on the green 'Create pull
  request' button.

* Before a pull request is created, a "Project" can be selected, but there
  is no option to select a cycle.

  .. figure:: figure/1PR-before-created.png

  After the pull request is created, more options appear under the "Project" section.

  .. figure:: figure/2PR-after-created.png

  Click the "Status" drop down and select "Review".

  .. figure:: figure/3PR-set-status.png

  Click on "+1 more" then under "Cycle", click "Choose an iteration" and
  select the current development cycle.

  .. figure:: figure/4PR-plus-one-set-cycle.png

  To link the issue that corresponds to the pull request, click on the
  gear next to "Development," type the issue number, then select the issue
  that is displayed.

* An authorized METplus developer will accept the pull request (if
  everything meets acceptance criteria) and merge the code into the remote
  repository's develop branch.

Approve a Pull Request Using a Browser
--------------------------------------

Submitting a pull request allows a user to propose changes, request a
review of the contributions and have the proposed changes merged into a
different branch. Pull requests allow the reviewer to see the differences
in the content from both branches.

For issues with sub-tasks, it may be desired to get some changes into the
develop branch sooner, rather than later. If the changes seem to make sense
on their own and don't rely on other sub-tasks to be complete, creating a pull
request for a sub-task may make sense. If a sub-task does rely on other
sub-tasks to be complete, then it may be best to wait to create a pull request
until the other sub-tasks are also complete.


Reviewing a Pull Request
^^^^^^^^^^^^^^^^^^^^^^^^

1.  Click on the “Pull requests” tab in the GitHub repository and
    click on the assigned pull request.
2.  Ensure the continuous integration (CI) tests from
    `GitHub Actions <https://github.com/dtcenter/METplus/actions>`_ have
    passed.  See "All checks have passed" in the figure below. If the tests
    were not successful or if there are conflicts with the base branch,
    ask the requestor to make changes.

    .. figure:: figure/checks_pass_no_conflicts.png
    
3.  Take a look at the description of the testing already performed for
    these changes and then see what the recommended testing is for the
    reviewer to perform.
4.  Perform any testing that is requested of the reviewer.
5.  Check to ensure the correct "base" branch is selected. In most cases, the
    "base" branch will be the "develop" branch.
6.  Click on the “Files Changed” tab to review the differences in code
    between the “base” branch and the “compare” branch.
7.  Review each file and ensure that the changes seem reasonable.

    A reviewer can suggest changes be made by:
    
    a. Mousing over the line to comment on.

       .. figure:: figure/add_comment_on_line.png

         A blue box with a plus will appear. Click on the blue box.

       .. figure:: figure/insert_suggestion.png
    
         Click on the icon of a paper with +/- to “Insert a Suggestion”.
         The line
         will be quoted and the reviewer can enter their suggestion below.
         Then, click on
         the “Add Single Comment” button, so that the requestor will get an
         email letting them know the reviewer has made a suggested change.

    b. Or, a reviewer can edit the file directly on the web by clicking on the
       “...” icon (three dots) in the right hand corner next to the
       “Viewed” icon and selecting “Edit file”.

       .. figure:: figure/how_to_edit_file.png

8.  Ensure the requestor has made all necessary documentation updates.

9.  Ensure the requestor has made all necessary testing updates.

10.  If any changes were made, note that the CI tests will rerun.
     Before moving on, make sure "All checks have passed." and make sure
     “This branch has no conflicts with the base branch”.  Let the requestor
     know if the checks do not pass or if there is a conflict with the base
     branch so that they can make the  necessary changes.

11.  A reviewer has three possible options:

     * **Comment**: Submit general feedback without explicitly approving the
       changes or requesting additional changes.
     
     * **Approve**: Submit feedback and approve merging the changes proposed in
       the pull request.

     * **Request changes**: Submit feedback that must be addressed before the
       pull request can be merged.

     .. figure:: figure/review_approve_changes.png

         A reviewer should click on: "Review changes", add comments to
         the "Write box", and select either  "Comment", "Approve",
         or "Request Changes", and then click on "Submit Review".

12. Once the recommended testing is complete and any necessary changes have
    been made, approve the request.


Merging Pull Requests
^^^^^^^^^^^^^^^^^^^^^
Once the pull request has been approved it is ready to be merged.  **As
permissions allow, the requestor is responsible for merging the pull request
once it has been approved.**


There are three merge methods to choose from: "Create a merge commit",
"Squash and merge", and "Rebase and merge". It is recommended to use the
**Squash and merge** method because all of the merge request’s commits are
combined into one and a clean history is retained. Click on the chosen merge
method.  

After merging, the requestor can then decide whether or not to delete
the branch.

.. figure:: figure/delete_branch.png

If the requestor wishes to delete the “compare” branch, the “Delete branch”
button should be selected and the corresponding GitHub issue should be closed.


Clean Up After a Successfully Merged Pull Request
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

* After an authorized METplus developer has accepted the changes and merged
  them into the develop repository, update the local clone by pulling changes
  from the original repository's (i.e., the
  `METplus develop branch <https://github.com/dtcenter/METplus/tree/develop>`_):

* Checkout the develop branch:

  .. code-block:: ini

    git checkout develop

* Verify that the develop branch is now active:

  .. code-block:: ini

    git branch

* Merge changes from the upstream develop branch with the local develop branch:

  .. code-block:: ini

    git pull upstream develop

* The local cloned repository should now have all the latest changes from the
  original repository's develop branch.

  Now the feature branch can be deleted:

  .. code-block:: ini

    *git branch -D <branch name>*
    *git push --delete origin <branch name>*

  where <branch name> is the feature branch name, e.g., feature_777_wrapper_xyz.

  Verify that the feature branch has been successfully removed/deleted
  via the web browser. Navigate to
  https://github.com/<your-github-user>/METplus,
  replacing <your-github-user> appropriately. Under the 'Branch'
  pulldown menu, the feature branch name should no longer be seen
  as an option.
