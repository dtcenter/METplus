Update Version Number for Release
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

.. dropdown:: If creating a betaN release

  Remove **-dev** from the version number:

  * As of METplus v4.0.0-beta2, we are naming releases with X.Y.Z format even if Z is 0.
    As of METplus v4.0.0-beta4, the file containing the version number is located at metplus/VERSION
    (in earlier releases, the file was located at docs/version or doc/version).

  * In the develop branch, the version should match the upcoming release with -dev
    added to the end like X.Y.Z-betaN-dev, i.e., 4.0.0-beta1-dev

  * Remove **-dev** from the version number so that it matches the release you are creating.

  * Commit changes and push to GitHub.


.. dropdown:: If creating an rc1 release

  Continue to the next instruction. The version number for an rc1 release is
  updated on the main_vX.Y-ref branch in the
  **Create Release Reference Branch** step.


.. dropdown:: If creating an rc2+ release

  Update the release candidate number:

  * The release feature branch was created from the main_vX.Y branch, so the
    version in metplus/VERSION is that of the previous release candidate,
    like X.Y.Z-rc1, with no -dev suffix.

  * Increase the release candidate number so that it matches the release you
    are creating, i.e., change 13.0.0-rc1 to 13.0.0-rc2.

  * Commit changes and push to GitHub.
