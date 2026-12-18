Create Release Branch
^^^^^^^^^^^^^^^^^^^^^

For rc1 development releases, create a new main branch for the upcoming official release.

.. dropdown:: If creating an rc1 release

  * Create a new 'main_vX.Y' branch from the develop branch for the upcoming
    official release. All remaining development for the upcoming official
    release occurs on this new 'main_vX.Y' branch.

    .. parsed-literal::

      cd |projectRepo|
      git checkout develop
      git pull
      git checkout -b main_vX.Y

  * On the new 'main_vX.Y' branch, change the minimum versions (**>=**) in
    **requirements.txt** to compatible release versions (**~=**). This keeps
    a release on the versions of its Python dependencies that it was tested
    with while still allowing their bugfix releases. For example,
    **numpy~=2.4.3** means **>=2.4.3,<2.5**. Leave **nco_requirements.txt**
    unchanged. The develop branch keeps using **>=**.

    ::

      perl -pi -e 's/>=/~=/g' requirements.txt
      grep -n ',' requirements.txt

    The **grep** command lists any requirement that has more than one version
    limit, e.g. **matplotlib~=3.10.8,<3.11**. Remove an upper limit that
    **~=** already implies (**matplotlib~=3.10.8**) and keep any other limit.

    .. note::

      The number of parts in the version controls the range that **~=**
      allows. **~=X.Y.Z** allows any X.Y.* version from X.Y.Z, while
      **~=X.Y** allows any X.* version from X.Y. Check packages that use
      calendar versions, such as xarray: **xarray~=2026.4.0** allows only
      2026.4.* versions, which is close to an exact version because these
      packages rarely release them.

    Review the changes and commit them:

    ::

      git diff
      git add requirements.txt
      git commit -m "Use compatible release versions (~=) for Python requirements on main_vX.Y"

    Keep using **~=** when a requirement is changed on the 'main_vX.Y' branch
    for a later bugfix release.

  * Push the release branch to GitHub.

    ::

      git push -u origin main_vX.Y

.. dropdown:: If creating a betaN or rc2+ release

  Continue to the next instruction.
