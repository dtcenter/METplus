.. _vx-data-nysm:

New York State Mesonet (NYSM) Data
==================================

Description
  The New York State Mesonet (NYSM) is a statewide network of surface weather stations operated by the University at Albany.
  Its 126 Standard sites measure near-surface meteorology and soil conditions, and a subset of sites also measure the surface energy fluxes.

  See https://nysmesonet.org/ for more information.

Sample image
  NYSM Standard and flux sites.

  .. image:: images/nysm.png
   :width: 600

Recommended use
  Verification of near-surface meteorology, soil moisture and temperature, and surface energy fluxes from NWP and land surface models using point-stat.
  The flux observations are 30-minute averages, so care must be taken to compare them with model fluxes over a consistent averaging period.

File format
  CSV.

Location of data
  https://nysmesonet.org/about/data

Access restrictions
  Free for personal use and for research at educational institutions; commercial use is charged.
  Users must agree to the NYSM Data Access Policy:
  https://www.nysmesonet.org/documents/NYS_Mesonet_Data_Access_Policy.pdf

Spatial resolution, grid, or coverage
  Point observations across New York State.

Temporal resolution
  5 minutes for the Standard sites and 30-minute averages for the flux sites.

Starting and/or ending dates
  Sites were commissioned between 2015 and 2018. The network continues to operate.

Data latency
  Near real time; archived data are provided on request.

Variables available
  Air temperature, relative humidity, wind, precipitation, pressure, solar radiation, snow depth, and soil moisture and temperature at 5, 25, and 50 cm.
  Flux sites add latent, sensible, and ground heat fluxes, friction velocity, and the Bowen ratio.

METplus Use Cases
  Link to
  `METplus Use Cases <https://metplus.readthedocs.io/en/develop/search.html?q=VxDataNYSM&check_keywords=yes&area=default>`_
  for this dataset.

Keywords
  .. note:: **Current Dataset:** VxDataNYSM

  .. note:: **Data Labels:** DataTypePoint, DataLevelSurface, DataProviderUAlbany, DataApplicationLandSurface, DataApplicationShortRange, DataApplicationMediumRange
