#!/bin/bash

# Constants
SONAR_PROPERTIES_DIR=internal/scripts/sonarqube
SONAR_PROPERTIES=sonar-project.properties

# Check that this is being run from the top-level METplus directory
if [ ! -e $SONAR_PROPERTIES_DIR/$SONAR_PROPERTIES ]; then
  echo "ERROR: ${0} -> must be run from the top-level METplus directory"
  exit 1
fi

# Check required environment variables
if [ -z ${SOURCE_BRANCH+x} ]; then
  echo "ERROR: ${0} -> \$SOURCE_BRANCH not defined!"
  exit 1
fi
if [ -z ${WD_REFERENCE_BRANCH+x} ]; then
  echo "ERROR: ${0} -> \$WD_REFERENCE_BRANCH not defined!"
  exit 1
fi
if [ -z ${SONAR_HOST_URL+x} ]; then
  echo "ERROR: ${0} -> \$SONAR_HOST_URL not defined!"
  exit 1
fi
if [ -z ${SONAR_TOKEN+x} ]; then
  echo "ERROR: ${0} -> \$SONAR_TOKEN not defined!"
  exit 1
fi

# Define the version string
SONAR_PROJECT_VERSION=$(cat metplus/VERSION)

#
# Define the $SONAR_REFERENCE_BRANCH as the
#   - Target of any requests
#   - Manual setting for workflow dispatch
#   - Source branch for any pushes (e.g. develop)
#
if [ "$GITHUB_EVENT_NAME" == "pull_request" ]; then
  export SONAR_REFERENCE_BRANCH=$GITHUB_BASE_REF
  # Setting this switches the scan from branch mode to pull request mode
  export SONAR_PULLREQUEST_KEY=$PULL_REQUEST_NUMBER
elif [ "$GITHUB_EVENT_NAME" == "workflow_dispatch" ]; then
  export SONAR_REFERENCE_BRANCH=$WD_REFERENCE_BRANCH
else
  export SONAR_REFERENCE_BRANCH=$SOURCE_BRANCH
fi

# Configure the sonar-project.properties
[ -e $SONAR_PROPERTIES ] && rm $SONAR_PROPERTIES
sed -e "s|SONAR_PROJECT_VERSION|$SONAR_PROJECT_VERSION|" \
    -e "s|SONAR_HOST_URL|$SONAR_HOST_URL|" \
    -e "s|SONAR_TOKEN|$SONAR_TOKEN|" \
    $SONAR_PROPERTIES_DIR/$SONAR_PROPERTIES > $SONAR_PROPERTIES

# Scan a pull request as a pull request when its number is known, so that new
# code is the diff against the base and issue statuses transfer on merge.
# On a pull request, $SOURCE_BRANCH is refs/pull/<N>/merge, so take the head
# branch name from $GITHUB_HEAD_REF instead.
if [ -n "$SONAR_PULLREQUEST_KEY" ]; then
  echo "Scanning pull request ${SONAR_PULLREQUEST_KEY}: ${GITHUB_HEAD_REF} into ${SONAR_REFERENCE_BRANCH}"
  echo "sonar.pullrequest.key=${SONAR_PULLREQUEST_KEY}" >> $SONAR_PROPERTIES
  echo "sonar.pullrequest.branch=${GITHUB_HEAD_REF}" >> $SONAR_PROPERTIES
  echo "sonar.pullrequest.base=${SONAR_REFERENCE_BRANCH}" >> $SONAR_PROPERTIES
else
  echo "Scanning branch ${SOURCE_BRANCH}"
  echo "sonar.branch.name=${SOURCE_BRANCH}" >> $SONAR_PROPERTIES

  # Define new code when the source and reference branches differ
  if [ "$SOURCE_BRANCH" != "$SONAR_REFERENCE_BRANCH" ]; then
    echo "sonar.newCode.referenceBranch=${SONAR_REFERENCE_BRANCH}" >> $SONAR_PROPERTIES
  fi
fi

echo "Contents of the $SONAR_PROPERTIES file:"
cat $SONAR_PROPERTIES

