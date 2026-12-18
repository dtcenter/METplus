---
name: reset-existing-builds
description: Reset the Existing Builds page on the METplus develop branch for the next release after the main_vX.Y branch is created for an rc1 release
argument-hint: <next version, e.g. 13.1.0>
# Commits and pushes to develop or opens a pull request, so run it only when a
# user invokes it explicitly with /reset-existing-builds.
disable-model-invocation: true
---

Reset `docs/Users_Guide/existing_builds.rst` on the dtcenter/METplus `develop`
branch for the next release, `$ARGUMENTS`. This is the rc1 step in "Update
Version on Develop Branch" in
`docs/Release_Guide/release_steps/metplus/update_version_on_develop.rst`. Read
that step first. The script
`internal/scripts/dev_tools/reset_existing_builds.py` makes the edits; this
skill runs it, checks the result, and gets it onto `develop`.

Run every `gh` command with `-R dtcenter/METplus`. Stop at every gate below
rather than working around it.

### 1. Check the starting point

- The working directory must be a clone of dtcenter/METplus. Run
  `git fetch origin` and confirm that `git status` shows no uncommitted
  changes. Stop if there are any.
- Work from an up-to-date `develop`: `git switch develop` and
  `git pull --ff-only origin develop`.
- If `$ARGUMENTS` is empty, take the version from `metplus/VERSION`, dropping
  any suffix (e.g. `13.1.0-beta1-dev` gives `13.1.0`), and ask the user to
  confirm it. If `metplus/VERSION` still shows the release being created
  (e.g. `13.0.0-rc1-dev`), the version on `develop` has not been updated yet:
  ask the user for the next version instead. The next version is
  `X.(Y+1).0` or `(X+1).0.0`; it is the user's call, not yours.
- The `main_vX.Y` branch for the release being created must exist:
  `git ls-remote --heads origin 'main_v*'`. If it does not, stop: the reset
  happens only after that branch is created.

### 2. Run the script

```bash
python3 internal/scripts/dev_tools/reset_existing_builds.py <next version> --dry-run
```

- Exit status 2 means a bad argument (such as a mistyped version) or a missing
  file. Fix the command and run it again.
- Exit status 3 means the page no longer has the structure the script expects
  (a dropdown menu was renamed or the WCOSS2 version line changed). Stop and
  show the user the error. Do not edit the page by hand in its place unless
  the user asks; the script needs updating.
- Exit status 1, from the dry run or the real run, is a warning, not a reason
  to stop: the changes shown are still valid, but the listed lines still
  contain the old version. Note them and carry on.
- If the dry run looks right, run it again without `--dry-run`.
- After the real run, show the user any lines it listed and ask how each
  should change. Edit only those lines, and only as the user says.

### 3. Check the result

- Show the user `git diff --stat` and the full `git diff` of the page.
- Check that only versions, dates, and labels changed: no paths other than
  the version parts, no compiler versions, and no module commands other than
  the component versions.
- Build the documentation if Sphinx is installed. Run it from the `docs`
  directory, since `conf.py` uses paths relative to it:
  `cd docs && sphinx-build -q -b html -D sphinx_gallery_conf.plot_gallery=0 . <scratch dir>/_build`.
  Report any warnings for `existing_builds.rst`. If Sphinx is not installed,
  say so; the Documentation check runs on push.

### 4. Get the change onto develop

Ask the user which way to go, and wait for a clear answer. Pushing to
`develop` is the usual way, so offer it first:

- **Commit to develop and push.** This is how the `metplus/VERSION` change in
  the same Release Guide step reaches `develop`, so the reset can go with it.
  Commit with a message such as
  `Reset Existing Builds page for <next version>`, then `git push origin develop`.
  If the push is rejected for lack of permission, offer a pull request
  instead.
- **Open a pull request**, for someone without push access to `develop` or
  who wants the change reviewed first. Create a branch named after the issue for the
  release work if the user gives one (`feature_<issue>_reset_existing_builds`),
  commit, push it, and open a pull request into `develop` using
  `.github/pull_request_template.md`, as `AGENTS.md` describes. Add the
  reviewer the user names. Do not set an assignee.

Report what was pushed and where.
