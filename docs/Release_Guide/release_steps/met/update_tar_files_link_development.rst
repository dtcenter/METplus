Update Tar File Links
^^^^^^^^^^^^^^^^^^^^^

Tar files containing the source code for the libraries upon which MET depends are provided on the DTC website.
For rc1 development releases, create the versioned tar file link for the upcoming official release.
Release candidates use the same tar file as the official release, while betaN releases and the develop branch use **tar_files.met-base-develop.tgz**.

.. dropdown:: If creating an rc1 release

  - On the DTC web server machine (i.e., mohawk) navigate to installation directory as the met_test user.

  .. parsed-literal::

     runas met_test
     cd /d2/www/dtcenter/dfiles/code/METplus/MET/installation

  - Find the METbaseimage version in the **met_base_tag** setting of
    **.github/jobs/get_met_base_image.sh** on the MET *develop* branch
    (e.g., **13.0**, which gives **tar_files.met-base-v13.0.tgz**).

  - Confirm that the tar file for that METbaseimage version exists.

  .. parsed-literal::

     # Replace "A.B" with the METbaseimage version
     ls -l tar_files.met-base-vA.B.tgz

  - If it does not exist, stop and ask the METbaseimage maintainers to publish it before continuing.

  - Add a link for the upcoming MET release to that METbaseimage version.

  .. parsed-literal::

     # Replace "A.B" with the METbaseimage version
     # upon which the MET "X.Y" version depends
     ln -sf tar_files.met-base-vA.B.tgz tar_files.met-vX.Y.tgz

  - Confirm the result at https://dtcenter.ucar.edu/dfiles/code/METplus/MET/installation.

.. dropdown:: If creating a betaN or rc2+ release

  - For a betaN release, continue to the next instruction.

  - For an rc2+ release, check which METbaseimage version the **tar_files.met-vX.Y.tgz** link points to.

  .. parsed-literal::

     runas met_test
     cd /d2/www/dtcenter/dfiles/code/METplus/MET/installation
     ls -l tar_files.met-vX.Y.tgz

  - Compare it with the **met_base_tag** setting of **.github/jobs/get_met_base_image.sh**
    on the MET *main_vX.Y* branch.

  - If it no longer matches,
    rerun the **ln -sf** command from the *If creating an rc1 release* instructions above with the correct "A.B" version.
    Otherwise, continue to the next instruction.
