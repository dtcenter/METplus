.. _vx-data-nysm:

New York State Mesonet (NYSM) Data
==================================

Description
  The New York State Mesonet (NYSM) is a statewide network of surface weather stations operated by the University at Albany.
  It consists of Standard, Profiler, Flux, and Snow sub-networks.
  The 126 Standard sites measure near-surface meteorology along with soil moisture and soil temperature.
  A subset of the sites also host eddy covariance flux instruments, which measure the surface energy budget directly.

  See https://nysmesonet.org/ for more information.

Sample image
  Locations of the 126 Standard sites and 15 flux sites used in the
  :ref:`sphx_glr_generated_model_applications_land_PointStat_fcstUFS_obsNYSM_BowenRatio.py` use case.

  .. image:: images/nysm.png
   :width: 600

Recommended use
  Verification of near-surface temperature, humidity, and wind, soil moisture and soil temperature, and the surface energy fluxes from NWP and land surface models over New York State.
  The flux sites are well suited to evaluating land-atmosphere coupling, such as through the latent, sensible, and ground heat fluxes and the Bowen ratio.
  The flux observations are 30-minute averages, so care must be taken to compare them with model fluxes defined over a consistent averaging period.

File format
  CSV.
  Standard site observations are provided in one file per site per month, and flux site observations in one file per site per year.

Location of data
  Data are requested from the NYSM:
  https://nysmesonet.org/about/data

  Subsets collected for field campaigns are also archived by the NCAR Earth Observing Laboratory, such as
  https://data.eol.ucar.edu/dataset/602.002.

Access restrictions
  NYSM data are free to the general public for personal use.
  The data access fee is waived for educational institutions using the data for research, while commercial use is charged according to the NYSM pricing rates.
  Users must agree to the NYSM Data Access Policy
  (https://www.nysmesonet.org/documents/NYS_Mesonet_Data_Access_Policy.pdf),
  and publications using NYSM data should reference Brotzge et al. (2020).

Spatial resolution, grid, or coverage
  Point observations across New York State, with at least one Standard site in every county.

Temporal resolution
  Standard sites report every 5 minutes.
  Flux sites report 30-minute averages.

Starting and/or ending dates
  The Standard sites were commissioned between August 2015 and February 2018, and the network continues to operate.
  The record at each site begins on its commissioning date.

Data latency
  Observations are displayed on the NYSM website in near real time.
  Archived data are provided on request.

Variables available
  Standard sites: air temperature, relative humidity, wind speed and direction, precipitation, pressure, solar radiation, snow depth, and soil moisture and soil temperature at 5, 25, and 50 cm.

  Flux sites: latent, sensible, and ground heat fluxes, friction velocity, and the Bowen ratio, with quality control flags.

METplus Use Cases
  Link to
  `METplus Use Cases <https://metplus.readthedocs.io/en/develop/search.html?q=VxDataNYSM&check_keywords=yes&area=default>`_
  for this dataset.

Keywords
  .. note:: **Current Dataset:** VxDataNYSM

  .. note:: **Data Labels:** DataTypePoint, DataLevelSurface, DataProviderUAlbany, DataApplicationLandSurface, DataApplicationShortRange, DataApplicationMediumRange
