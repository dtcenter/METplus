#! /bin/sh

################################################################################
# Environment: mp_analysis_cfgrib.v13.0
# Last Updated: 2026-12-17 (mccabe@ucar.edu)
# Notes: Adds cfgrib package to read GRIB data into Xarray to
#   METplus Analysis packages
# Python Packages:
#   All packages from mp_analysis
#   cfgrib
#
# Other Content: None
################################################################################

# version of METplus when the environment was updated, e.g. v6.1
METPLUS_VERSION="$1"

# Conda environment to create
ENV_NAME=mp_analysis_cfgrib.${METPLUS_VERSION}

# Conda environment to use as base for new environment
BASE_ENV=mp_analysis.${METPLUS_VERSION}

conda create -y --clone "${BASE_ENV}" --name "${ENV_NAME}"
mamba install -y --name "${ENV_NAME}" -c conda-forge \
  cfgrib~=0.9.15.1
