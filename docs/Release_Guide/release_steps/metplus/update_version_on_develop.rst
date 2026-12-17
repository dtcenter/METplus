Update Version on Develop Branch
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Update the development version information.

.. dropdown:: If creating a betaN or rc1 release

  Switch to the develop branch and change metplus/VERSION value to the
  next release after this one with -dev added to the end.
  Releases will loosely follow these names, but are subject to change:

  +-------------------+----------------------------+
  | Release Version   | New Develop Version        |
  +===================+============================+
  |    X.Y.Z-beta1    |    X.Y.Z-beta2-dev         |
  +-------------------+----------------------------+
  |    X.Y.Z-beta2    |    X.Y.Z-beta3-dev         |
  +-------------------+----------------------------+
  |    X.Y.Z-beta3    |    X.Y.Z-rc1-dev           |
  +-------------------+----------------------------+
  |    X.Y.Z-rc1      |   (X+1).0.0-beta1-dev OR   |
  |                   |    **X.(Y+1).0-beta1-dev** |
  +-------------------+----------------------------+

  If creating an **rc1** release, also reset the Existing Builds page on the
  develop branch for the next release. From this point on, the main_vX.Y
  branch holds the Existing Builds information for the X.Y release, and the
  develop branch holds it for the next release.

  * In **docs/Users_Guide/existing_builds.rst** on the develop branch:

    * Add "- Coming Soon!" to the end of each dropdown menu label for the
      NCAR machines, NOAA machines, Community machines, and DockerHub, and
      for each machine under them, except DERECHO and WCOSS2. Skip any label
      that already ends with "- Coming Soon!".

    * Remove the date after each "Last Updated:", except for WCOSS2.

    * Replace the component version numbers with placeholders:

      * Use X.Y.Z-beta1 for each component version (e.g., 13.0.0-rc1 or
        13.0.0-beta2 becomes X.Y.Z-beta1).

      * Use X.Y.Z, with no suffix, under the NCAR/RAL Common Installation,
        because it is only updated after official releases.

      * For WCOSS2, use the next release version instead of a placeholder
        (e.g., MET v13.1.0 / METplus v13.1.0 / METplus Analysis Tools
        v13.1.0), and keep its "Last Updated:" date, note, and
        "(Unavailable)".

      * Use X.Y in the sample data names and paths
        (e.g., METplus-13.0_sample_data becomes METplus-X.Y_sample_data).

    * Do not change paths, compilers, or module commands.

    * Search the file for the old version (e.g., 13.0) to confirm that no
      references remain. Edit the version numbers by hand or with exact
      patterns rather than a blind search and replace, so that compiler and
      module versions are not changed.

  * Commit changes and push to GitHub.

.. dropdown:: If creating an rc2+ release

  Continue to the next instruction. The rc2+ release is created from the
  main_vX.Y branch, and the version on the develop branch was already updated
  for the next release after the rc1 release.
