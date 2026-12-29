"""
PointStat: Verify UFS Land-Atmosphere Fields and Bowen Ratio with NYSM Observations
===================================================================================

model_applications/land/PointStat_fcstUFS_obsNYSM_BowenRatio.conf

"""
##############################################################################
# .. contents::
#   :depth: 1
#   :local:
#   :backlinks: none

##############################################################################
# Scientific Objective
# --------------------
#
# This use case examines differences in land surface and near-surface
# atmospheric forecast performance between two prototype configurations, hr1
# and hr3, of the Unified Forecast System (UFS) Global Forecast System version
# 17 (GFSv17). Accurate representation of land states and land-atmosphere
# exchanges is important for predicting near-surface weather, atmospheric
# boundary layer evolution, and convection. Evaluating land states, surface
# energy fluxes, and near-surface meteorological variables together provides a
# more comprehensive assessment of model performance and helps identify
# potential trade-offs in forecast skill associated with model development.
#
# Here, observations from the standard and flux networks of the New York State
# Mesonet (NYSM) are used to evaluate forecasts of near-surface temperature and
# wind, soil moisture and temperature at multiple depths, snow depth, surface
# energy fluxes, friction velocity, and the Bowen ratio, a diagnostic of
# turbulent surface energy partitioning. Verification results are summarized
# in a scorecard that allows for rapid assessment of the relative performance
# of the two model configurations and of the statistical significance of
# differences across variables, soil depths, and forecast lead times. This
# approach provides a concise assessment of coupled land-atmosphere model
# performance and can help identify areas for further process-level
# investigation and model improvement.

##############################################################################
# Version Added
# -------------
#
# METplus version 13.0

##############################################################################
# Datasets
# --------
#
# **Forecast:** UFS GFS prototypes hr1 and hr3, on the global 3072 x 1536
# Gaussian grid (about 13 km). The sample data contains a subset of the
# surface fields from each forecast, for initializations at 00 UTC on 1, 4,
# and 7 June 2020 and lead times of 24, 72, and 120 hours. The latent,
# sensible, and ground heat fluxes are verified as averages over the 6 hours
# ending at the valid time (GRIB2 product definition template 4.8).
#
# **Observation:** New York State Mesonet (NYSM) observations for June 2020.
# The 126 standard sites report every 5 minutes. The 15 flux sites report
# surface energy fluxes as 30-minute averages. The station metadata is read
# from nysm_standard.csv and nysm_flux.csv in the use case directory.
#
# **Climatology:** None
#
# **Location:** All of the input data required for this use case can be
# found in a sample data tarball. Each use case category will have
# one or more sample data tarballs. It is only necessary to download
# the tarball with the use case’s dataset and not the entire collection
# of sample data. Click here to access the METplus releases page and download sample data
# for the appropriate release: https://github.com/dtcenter/METplus/releases
# This tarball should be unpacked into the directory that you will
# set the value of INPUT_BASE. See :ref:`running-metplus` section for more information.

##############################################################################
# METplus Components
# ------------------
#
# This use case calls ASCII2NC once for each valid time to read the NYSM
# observations with Python embedding. It calls Point-Stat three times for each
# forecast and model: once for the general variables, once for the surface
# heat fluxes, and once for the Bowen ratio. It calls Gen-Vx-Mask once for
# each forecast to combine a New York mask with a local solar time mask.
# Finally, it calls User-Script once to draw the scorecard.
#
# METcalcpy, METplotpy, and METdataio are required to draw the scorecard. The
# scorecard is drawn by:
#
# * metplotpy/plots/scorecard/scorecard_plot.py
#
# which uses METdataio to reformat the Point-Stat output and METcalcpy to
# compute the differences between the models and their significance.
#
# The Python embedding scripts require the xarray, cfgrib, pandas, and numpy
# packages, and METdataio requires lxml.

##############################################################################
# METplus Workflow
# ----------------
#
# **Beginning time (INIT_BEG):** 2020-06-01 00 UTC
#
# **End time (INIT_END):** 2020-06-07 00 UTC
#
# **Increment between beginning and end times (INIT_INCREMENT):** 72 hours
#
# **Sequence of forecast leads to process (LEAD_SEQ):** 24, 72, 120 hours
#
# The three initializations and three lead times give 9 forecasts for each
# model, valid at 00 UTC on 2, 4, 5, 6, 7, 8, 9, 10, and 12 June 2020.
# The steps run in this order:
#
# 1. **ASCII2NC** runs once for each of the 9 valid times. The Python
#    embedding script read_nysm.py reads the NYSM observations within 6 hours
#    (21600 seconds) of the valid time, applies quality control to the flux
#    observations, and computes the observed Bowen ratio. To keep the output
#    small, it passes ASCII2NC only the observations that Point-Stat uses:
#    the flux observations in the 6 hours before the valid time, the Bowen
#    ratio observations at the valid time, and the others within 10 minutes
#    (OBS_GEN_WINDOW_SECONDS) of it.
#    ASCII2NC writes them to a NetCDF point observation file.
#
# 2. **Point-Stat (gen)** verifies the general variables for each forecast and
#    model: 2 m temperature, 10 m wind, snow depth, friction velocity, and soil
#    temperature and moisture at 0-0.1 m, 0.1-0.4 m, and 0.4-1 m. Each
#    station is matched with its observation nearest the valid time, within
#    10 minutes, inside a New York mask (ny_mask.nc, provided with the sample
#    data).
#
# 3. **Gen-Vx-Mask** runs once for each forecast to combine the New York mask
#    with the points where the local solar time at the valid time is between
#    9 AM and 7 PM. Surface fluxes, and the Bowen ratio in particular, are
#    only meaningful in daytime, when the fluxes are large.
#
# 4. **Point-Stat (flux)** verifies the 6-hour average latent, sensible, and
#    ground heat fluxes for each forecast and model, inside the solar time
#    mask. Each forecast is compared with the unweighted mean (UW_MEAN) of the
#    12 30-minute flux observations that make up the 6 hours ending at the
#    valid time.
#
# 5. **Point-Stat (bowen)** verifies the Bowen ratio for each forecast and
#    model, inside the solar time mask. Both the forecast and the observed
#    Bowen ratios are computed from fluxes averaged over the 6 hours ending at
#    the valid time, as described below.
#
# 6. **User-Script (scorecard)** runs once and draws a scorecard comparing
#    hr1 with hr3 for the mean error (ME), root mean squared error (RMSE), and
#    bias-corrected mean squared error (BCMSE) of every variable and lead time,
#    using the CNT output of all three Point-Stat instances.
#
# **Quality control of the flux observations:** The NYSM flux files carry a
# manual quality flag (0 or 1) and an automated flag (1 to 9, or missing) for
# the latent and sensible heat fluxes. MET accepts a single quality flag for
# each observation, so read_nysm.py combines them by multiplying the manual
# flag by 10 and adding the automated flag. Point-Stat then keeps the
# observations with flags of 11 to 16 (passed the manual check, with
# an automated flag of 1 to 6) and NA (no flag), through
# POINT_STAT_OBS_QUALITY_INC. A flux that fails the manual check gets a flag
# of 0, even when its automated flag is missing. The ground heat flux has only a manual flag, so
# its passing observations are given a flag of 11. Remove NA from
# POINT_STAT_OBS_QUALITY_INC to exclude observations with no flag.
#
# **Bowen ratio:** The Bowen ratio is computed as the ratio of the average
# sensible heat flux to the average latent heat flux, rather than as an average
# of 30-minute ratios. The forecast Bowen ratio is computed from the 6-hour
# average fluxes by the Python embedding script read_bowen_fcst.py. The
# observed Bowen ratio is computed by read_nysm.py from the 12 30-minute flux
# observations that make up the 6 hours ending at the valid time, using only
# those where both fluxes pass the quality control above. It is written as a
# single D_BOWEN observation for each flux site at the valid time, and only
# where at least 8 of the 12 pass (OBS_BOWEN_MIN_SAMPLES). The Bowen ratio
# provided in the NYSM files is not used. To avoid dividing by values near
# zero, both the forecast and observed Bowen ratios are left missing, and are
# not verified, wherever the 6-hour average latent heat flux is between -5
# and 5 W m-2 (OBS_MIN_LATENT_HEAT_FLUX and FCST_MIN_LATENT_HEAT_FLUX).

##############################################################################
# METplus Configuration
# ---------------------
#
# METplus first loads all of the configuration files found in parm/metplus_config,
# then it loads any configuration files passed to METplus via the command line,
# i.e., parm/use_cases/model_applications/land/PointStat_fcstUFS_obsNYSM_BowenRatio.conf
#
# .. highlight:: bash
# .. literalinclude:: ../../../../parm/use_cases/model_applications/land/PointStat_fcstUFS_obsNYSM_BowenRatio.conf

##############################################################################
# MET Configuration
# -----------------
#
# METplus sets environment variables based on user settings in the METplus
# configuration file. See :ref:`How METplus controls MET config file settings<metplus-control-met>` for more details.
#
# **YOU SHOULD NOT SET ANY OF THESE ENVIRONMENT VARIABLES YOURSELF! THEY WILL BE OVERWRITTEN BY METPLUS WHEN IT CALLS THE MET TOOLS!**
#
# If there is a setting in the MET configuration file that is currently
# not supported by METplus you’d like to control, please refer to:
# :ref:`Overriding Unsupported MET config file settings<met-config-overrides>`
#
# .. dropdown:: PointStatConfig_wrapped
#
#   .. literalinclude:: ../../../../parm/met_config/PointStatConfig_wrapped

##############################################################################
# Python Embedding
# ----------------
#
# This use case uses two Python embedding scripts, found in
# parm/use_cases/model_applications/land/PointStat_fcstUFS_obsNYSM_BowenRatio.
#
# read_nysm.py is called by ASCII2NC. It reads the NYSM standard site and flux
# site files for the 6 hours before and after a valid time, converts them to
# the 11-column format MET uses for point observations, applies the flux
# quality control described above, and computes the observed Bowen ratio
# from the average fluxes.
#
# .. dropdown:: read_nysm.py
#
#   .. highlight:: python
#   .. literalinclude:: ../../../../parm/use_cases/model_applications/land/PointStat_fcstUFS_obsNYSM_BowenRatio/read_nysm.py
#
# read_bowen_fcst.py is called by Point-Stat (bowen). It reads the 6-hour
# average sensible and latent heat fluxes from a forecast GRIB2 file with
# cfgrib and returns their ratio on the forecast grid.
#
# .. dropdown:: read_bowen_fcst.py
#
#   .. highlight:: python
#   .. literalinclude:: ../../../../parm/use_cases/model_applications/land/PointStat_fcstUFS_obsNYSM_BowenRatio/read_bowen_fcst.py

##############################################################################
# User Scripting
# --------------
#
# User-Script runs METplotpy's scorecard_plot.py once to draw the scorecard.
# Its settings are in scorecard.yaml in the use case directory. The
# environment variables it reads, such as the input and output directories,
# are set in the [user_env_vars] section of the METplus configuration file.
#
# .. dropdown:: scorecard.yaml
#
#   .. highlight:: yaml
#   .. literalinclude:: ../../../../parm/use_cases/model_applications/land/PointStat_fcstUFS_obsNYSM_BowenRatio/scorecard.yaml

##############################################################################
# Running METplus
# ---------------
#
# Pass the use case configuration file to the run_metplus.py script along
# with any user-specific system configuration files if desired::
#
#   run_metplus.py /path/to/METplus/parm/use_cases/model_applications/land/PointStat_fcstUFS_obsNYSM_BowenRatio.conf /path/to/user_system.conf
#
# See :ref:`running-metplus` for more information.

##############################################################################
# Expected Output
# ---------------
#
# A successful run will output the following both to the screen and to the logfile::
#
#   INFO: METplus has successfully finished running.
#
# Refer to the value set for **OUTPUT_BASE** to find where the output data was
# generated. The output is written to four directories.
#
# **ascii2nc** contains one NetCDF point observation file for each valid time::
#
#   nysm_data_2020060200.nc
#   ...
#   nysm_data_2020061200.nc
#
# **masks** contains the combined New York and solar time mask for each
# forecast::
#
#   2020060100.f024_ny_solar_time.nc
#   ...
#   2020060700.f120_ny_solar_time.nc
#
# **point_stat** contains one directory for each Point-Stat instance and
# model: gen_hr1.sub, gen_hr3.sub, flux_hr1.sub, flux_hr3.sub, bowen_hr1.sub,
# and bowen_hr3.sub. Each contains a .stat file and a matched pair (MPR) file
# for each of the 9 forecasts::
#
#   point_stat_240000L_20200602_000000V.stat
#   point_stat_240000L_20200602_000000V_mpr.txt
#   ...
#
# **scorecard** contains the scorecard image and the intermediate files used
# to draw it::
#
#   filtered.txt
#   reformatted_CNT.txt
#   scorecard.png
#   scorecard_stats.txt

##############################################################################
# Keywords
# --------
#
# .. note::
#
#   * ASCII2NCToolUseCase
#   * PointStatToolUseCase
#   * GenVxMaskToolUseCase
#   * UserScriptUseCase
#   * LandAppUseCase
#   * PythonEmbeddingFileUseCase
#   * GRIB2FileUseCase
#   * MaskingFeatureUseCase
#   * METplotpyUseCase
#   * METcalcpyUseCase
#   * VxDataNYSM
#
#   Navigate to the :ref:`quick-search` page to discover other similar use cases.
#
#
#
# sphinx_gallery_thumbnail_path = '_static/land-PointStat_fcstUFS_obsNYSM_BowenRatio.png'
