#!/bin/bash

# assumes SOURCE_BRANCH and METPLUS_VERSION are set before calling script
# SOURCE_BRANCH is METplus branch or tag used to clone METplus repo
# METPLUS_VERSION is branch or tag with v prefix removed used to get
#   component versions and set Docker tag names
# DOCKERFILE_DIR is the directory containing the Dockerfiles to use. Set it to
#   the release's own copy so each release is built with the Dockerfiles it
#   shipped with. Defaults to the Dockerfiles in the current checkout.

source "${GITHUB_WORKSPACE}"/.github/jobs/bash_functions.sh

dockerfile_dir=${DOCKERFILE_DIR:-${GITHUB_WORKSPACE}/internal/scripts/docker}

dockerhub_repo=${DOCKERHUB_BASE_REPO}
dockerhub_repo_analysis=${DOCKERHUB_ANALYSIS_REPO}

component_versions=${GITHUB_WORKSPACE}/develop/metplus/component_versions.py

# Build every release image on released versions of the other components so
# that the content of the image is determined by released code alone.
# metplus/component_versions.py gives the X.Y.Z version of each component in
# the coordinated release that the METplus version belongs to. The MET image
# and the METdataio, METcalcpy, and METplotpy tags are then:
#   official release X.Y.Z -> dtcenter/met:X.Y-latest, so that a scheduled
#                             rebuild picks up MET bugfix releases, and vX.Y.Z
#   X.Y.Z-betaN or X.Y.Z-rc1 -> the release with the same suffix, e.g.
#                             dtcenter/met:13.0.0-rc1 and v13.0.0-rc1. These
#                             releases are coordinated across the components.
#   X.Y.Z-rcN with N >= 2  -> the highest X.Y.Z-rcM release of each component.
#                             Later release candidates are created only for
#                             the components that need one, so a component may
#                             not have an rcN, or may have an rc newer than N.
# The highest rc is found when the image is built, not when the METplus rc was
# released. Rebuilding an older METplus rc after a component has released a
# newer rc builds it with that newer rc. This is accepted so that later
# release candidates do not have to be coordinated across the components.
if [[ "${METPLUS_VERSION}" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
  version_source=official
elif [[ "${METPLUS_VERSION}" =~ ^[0-9]+\.[0-9]+\.[0-9]+-(beta[0-9]+|rc1)$ ]]; then
  version_source=coordinated
elif [[ "${METPLUS_VERSION}" =~ ^[0-9]+\.[0-9]+\.[0-9]+-rc([2-9]|[1-9][0-9]+)$ ]]; then
  version_source=latest_rc
else
  echo "ERROR: METplus version ${METPLUS_VERSION} is not a release version"
  exit 1
fi

# Print the highest vX.Y.Z-rcN tag of a dtcenter GitHub repository.
# Arguments: repository name, X.Y.Z version
function get_latest_rc_tag {
  local repo=$1
  local version=$2
  # [.] matches a literal dot in the version
  local tag_regex="^refs/tags/v${version//./[.]}-rc([0-9]+)$"
  local refs
  local ref
  local rc_num
  local latest_rc=0
  if ! refs=$(git ls-remote --tags --refs "https://github.com/dtcenter/${repo}" "v${version}-rc*"); then
    echo "ERROR: Could not list the tags of dtcenter/${repo}" >&2
    return 1
  fi
  while read -r _ ref; do
    if [[ "${ref}" =~ ${tag_regex} ]]; then
      rc_num=${BASH_REMATCH[1]}
      if (( rc_num > latest_rc )); then
        latest_rc=${rc_num}
      fi
    fi
  done <<< "${refs}"
  if [ "${latest_rc}" -eq 0 ]; then
    echo "ERROR: dtcenter/${repo} has no v${version}-rcN tag" >&2
    return 1
  fi
  echo "v${version}-rc${latest_rc}"
}

# Print the version of a component to build with, as described above.
# Arguments: component name, component_versions.py output format to use for
#   official and coordinated releases
# MET image tags have no v prefix, so the prefix is removed from MET versions
function get_build_version {
  local component=$1
  local format=$2
  local version
  if [ "${version_source}" == "latest_rc" ]; then
    format="{X}.{Y}.{Z}"
  fi
  version=$("${component_versions}" -v "${METPLUS_VERSION}" -o "${component}" -f "${format}")
  if [ -z "${version}" ]; then
    echo "ERROR: Could not get ${component} version for METplus version ${METPLUS_VERSION}." >&2
    echo "Add an entry for this X.Y coordinated release to metplus/component_versions.py on the develop branch, as described in the 'Add Next Version to Lookup Table' release step." >&2
    return 1
  fi
  if [ "${version_source}" == "latest_rc" ]; then
    if ! version=$(get_latest_rc_tag "${component}" "${version}"); then
      return 1
    fi
  fi
  if [ "${component}" == "MET" ]; then
    version=${version#v}
  fi
  echo "${version}"
}

echo "Choosing component versions for METplus ${METPLUS_VERSION} (rule: ${version_source})"

if [ "${version_source}" == "official" ]; then
  met_format="{X}.{Y}-latest"
else
  met_format="{X}.{Y}.{Z}{N}"
fi

MET_DOCKER_REPO=met
if ! met_tag=$(get_build_version MET "${met_format}"); then
  exit 1
fi

met_image=dtcenter/${MET_DOCKER_REPO}:${met_tag}
echo "Using MET image: ${met_image}"

# The MET release image may be pushed to DockerHub after the METplus release
# is published. Fail instead of building on a different image.
if ! docker manifest inspect "${met_image}" > /dev/null; then
  echo "ERROR: MET image ${met_image} could not be verified (not found or DockerHub unreachable)."
  if [ "${version_source}" == "latest_rc" ]; then
    echo "MET has released v${met_tag}, its highest release candidate, so an earlier release candidate is not used instead."
  fi
  echo "Check the error above. If the image has not been pushed yet, run this workflow manually for ${SOURCE_BRANCH} once it is available."
  exit 1
fi

# get METplus Analysis tool versions
if ! METDATAIO_VERSION=$(get_build_version METdataio "v{X}.{Y}.{Z}{N}"); then
  exit 1
fi
if ! METCALCPY_VERSION=$(get_build_version METcalcpy "v{X}.{Y}.{Z}{N}"); then
  exit 1
fi
if ! METPLOTPY_VERSION=$(get_build_version METplotpy "v{X}.{Y}.{Z}{N}"); then
  exit 1
fi
echo "Using METdataio ${METDATAIO_VERSION}"
echo "Using METcalcpy ${METCALCPY_VERSION}"
echo "Using METplotpy ${METPLOTPY_VERSION}"

# Build metplus image
METPLUS_IMAGE_NAME=${dockerhub_repo}:${METPLUS_VERSION}
if ! time_command docker build -t "$METPLUS_IMAGE_NAME" \
       --build-arg SOURCE_VERSION="$SOURCE_BRANCH" \
       --build-arg MET_TAG="$met_tag" \
       --build-arg MET_DOCKER_REPO="$MET_DOCKER_REPO" \
       -f "${dockerfile_dir}"/Dockerfile \
       "${GITHUB_WORKSPACE}"; then
    exit 1
fi

# Build metplus-analysis image
METPLUS_A_IMAGE_NAME=${dockerhub_repo_analysis}:${METPLUS_VERSION}
if ! time_command docker build -t "$METPLUS_A_IMAGE_NAME" \
       --build-arg METPLUS_BASE_TAG="${METPLUS_VERSION}" \
       --build-arg METDATAIO_VERSION="${METDATAIO_VERSION}" \
       --build-arg METCALCPY_VERSION="${METCALCPY_VERSION}" \
       --build-arg METPLOTPY_VERSION="${METPLOTPY_VERSION}" \
       -f "${dockerfile_dir}"/Dockerfile.metplus-analysis \
       "${GITHUB_WORKSPACE}"; then
    exit 1
fi
