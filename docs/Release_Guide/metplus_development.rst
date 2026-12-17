METplus Development Release
---------------------------

.. |projectRepo| replace:: METplus

Create a new vX.Y.Z-betaN or vX.Y.Z-rcN development release while working
toward an official vX.Y.Z release. Beta and rc1 releases are created from the
develop branch, and rc2+ releases are created from the main_vX.Y branch.

.. include:: release_steps/open_release_issue.rst
.. include:: release_steps/clone_project_repository.rst
.. include:: release_steps/checkout_source_branch.rst
.. include:: release_steps/create_release_feature_branch.rst
.. include:: release_steps/metplus/update_version.rst
.. include:: release_steps/update_release_notes_development.rst
.. include:: release_steps/update_upgrade_instructions.rst
.. include:: release_steps/update_appendix_a_python.rst
.. include:: release_steps/metplus/update_development_timeline.rst
.. include:: release_steps/metplus/update_existing_builds_docker.rst
.. include:: release_steps/merge_release_issue.rst
.. include:: release_steps/metplus/create_release_reference_branch.rst
.. include:: release_steps/metplus/create_release_on_github.rst
.. include:: release_steps/metplus/update_version_on_develop.rst
.. include:: release_steps/metplus/update_dtc_website.rst
.. include:: release_steps/finalize_release_on_github_development.rst
.. include:: release_steps/metplus/update_web_server_data.rst
.. include:: release_steps/release_acceptance_testing.rst
