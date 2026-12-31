#!/bin/bash
# Rebuild MET with -O2 inside a released dtcenter/metplus image and commit the
# result as metplus-o2:<metplus_tag>.
#
# The released images build MET with internal/scripts/docker/build_met_docker.sh,
# which sources internal/scripts/environment/development.docker. That file sets
# CFLAGS="-DUNDERSCORE -fPIC", and a non-empty CFLAGS stops autoconf from
# adding its default "-g -O2", so MET in those images is unoptimized (-O0).
# This script clones the same MET tag, changes only the CFLAGS line (and make
# parallelism) in development.docker, and reruns build_met_docker.sh in the
# released image, so libraries, configure options, and compiler are identical.
#
# usage: build_met_O2.sh <metplus_tag> <met_git_tag> [make_jobs]
#   e.g. build_met_O2.sh 6.2.1 v12.2.2 3
set -euo pipefail
METPLUS_TAG=$1
MET_TAG=$2
JOBS=${3:-3}
NAME=met-o2-build-${METPLUS_TAG}
OUT=metplus-o2:${METPLUS_TAG}

docker rm -f "$NAME" >/dev/null 2>&1 || true
docker run --name "$NAME" --platform linux/amd64 \
  -e MET_TAG="$MET_TAG" -e JOBS="$JOBS" \
  "dtcenter/metplus:${METPLUS_TAG}" bash -lc '
set -e
SRC=/met/MET-$MET_TAG
rm -rf "$SRC"
git clone -q --depth 1 --branch "$MET_TAG" https://github.com/dtcenter/MET "$SRC"
cd "$SRC"
ENV=internal/scripts/environment/development.docker
cp $ENV $ENV.orig
sed -i -e "s/^export CFLAGS=\"-DUNDERSCORE -fPIC\"$/export CFLAGS=\"-DUNDERSCORE -fPIC -O2\"/" \
       -e "s/^export MAKE_ARGS=.*/export MAKE_ARGS=\"-j ${JOBS}\"/" $ENV
diff $ENV.orig $ENV || true
grep -q -- "-fPIC -O2" $ENV
# the released build runs make test too; skip it here, only install matters
sed -i "/make \${MAKE_ARGS} test/,/^fi$/d" internal/scripts/docker/build_met_docker.sh
MET_GIT_NAME=${MET_TAG}-O2 nice -n 10 bash internal/scripts/docker/build_met_docker.sh
echo "C++ compiles with -O2: $(grep -cE "g\+\+ .* -O2 .* -c " /met/logs/MET-${MET_TAG}-O2_make_install.log)"
echo "C++ compiles without -O2: $(grep -E "g\+\+ .* -c " /met/logs/MET-${MET_TAG}-O2_make_install.log | grep -vc -- " -O2 ")"
grid_stat --version | grep -i version
'
docker commit -c 'CMD ["/bin/bash"]' "$NAME" "$OUT"
docker rm "$NAME" >/dev/null
echo "built $OUT"
