Update DockerHub Info in Existing Builds
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Update existing build information on DockerHub.

.. dropdown:: Instructions

  * In **docs/Users_Guide/existing_builds.rst**, update the information under the
    DockerHub dropdown menu.

    * Review the version numbers for the
      MET, METplus, and METplus Analysis
      DockerHub items and update them as needed.

    * Update the "Last Updated:" information to include the release date,
      e.g., November 14, 2024.

    * If you are creating a **beta1** release, remove the text that says
      "- Coming Soon!" in the dropdown menu label.

  * Commit changes and push to GitHub.

  .. note::

    Each branch's Existing Builds page describes the release that branch is
    building toward. After the main_vX.Y branch is created for an rc1
    release, the develop branch holds the information for the next release.

    * Changes to version numbers and "Last Updated:" dates for the X.Y
      release (rc2 and later, official, and bugfix releases) go to the
      main_vX.Y branch only.

    * All other changes, such as paths, compilers, module commands, machines,
      wording, and links, go to both the develop branch and the main_vX.Y
      branch.

    * When a machine is filled in, remove "- Coming Soon!" from its dropdown
      menu label. If it is the first machine filled in under its group (NCAR
      machines, NOAA machines, or Community machines), also remove
      "- Coming Soon!" from the group's dropdown menu label.
