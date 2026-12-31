import sys
import datetime as dt
import numpy as np
import xarray as xr
from pathlib import Path

# Accept command line arguments from METplus
usage = ("Usage: read_bowen_fcst.py VALID_TIME LEAD_TIME FCST_DIR"
         " SHTFL_SHORTNAME LHTFL_SHORTNAME MIN_LATENT_HEAT_FLUX")
arg_cnt = len(sys.argv)
if arg_cnt < 7:
    print("ERROR: read_bowen_fcst.py -> Missing command line argument(s).")
    print(usage)
    sys.exit(1)

last_index = 7
if last_index < arg_cnt:
    print(" INFO: read_bowen_fcst.py -> Too many arguments, ignored {o}.".format(
        o=' '.join(sys.argv[last_index:])))
    print(usage)

valid_time = sys.argv[1]
lead_time = sys.argv[2]
fcst_dir = sys.argv[3]
sens_heat_flux_shortName = sys.argv[4]
latent_heat_flux_shortName = sys.argv[5]
min_latent_heat_flux = float(sys.argv[6])

# Calculate datetime information
valid_dt = dt.datetime.strptime(valid_time, '%Y%m%d%H')
lead_td = dt.timedelta(hours=int(lead_time))
init_dt = valid_dt - lead_td

# Set the forecast file name
fcst_file_grib = '{0}/{1}/{1}.f{2}.grib2'.format(fcst_dir, init_dt.strftime('%Y%m%d%H'), lead_time.zfill(3))
print(f"\nINFO: read_bowen_fcst.py opening file: {fcst_file_grib}")
path_obj = Path(fcst_file_grib)
if not path_obj.exists():
  print(f"ERROR: read_bowen_fcst.py -> No such file: {fcst_file_grib}")
  sys.exit(1)

# Read sensible heat flux
shtfl = xr.open_dataset(fcst_file_grib,engine='cfgrib',backend_kwargs={'indexpath':'','filter_by_keys':{'shortName':sens_heat_flux_shortName}}).squeeze()

# Read latent heat flux
lhtfl = xr.open_dataset(fcst_file_grib,engine='cfgrib',backend_kwargs={'indexpath':'','filter_by_keys':{'shortName':latent_heat_flux_shortName}}).squeeze()

# Get grid dimensions
nx = shtfl.sizes['longitude']
ny = shtfl.sizes['latitude']

# Calculate bowen ratio
# bowen ratio = sensible heat flux / latent heat flux
bowen = shtfl[sens_heat_flux_shortName] / lhtfl[latent_heat_flux_shortName]
# Set the Bowen ratio to MET's missing data value (-9999) where the latent heat
# flux is within min_latent_heat_flux of zero, so those points are not verified.
cond = abs(lhtfl[latent_heat_flux_shortName]) >= min_latent_heat_flux
bowen = xr.where(cond,bowen,-9999.0)
bowen = bowen.values 

# Convert data into a format METplus can read
met_data = bowen.copy()[::-1].astype(np.float64)

# Create the attrs dictionary
attrs = {
   'valid': valid_dt.strftime('%Y%m%d_%H%M%S'),
   'init': init_dt.strftime('%Y%m%d_%H%M%S'),
   'lead': lead_time,
   'accum': '00',
   'name': 'BOWEN',
   'long_name': 'Bowen Ratio',
   'level': 'L0',
   'units': 'none',
   'grid': {
       'name': 'hr1.conus',
       'type': 'Gaussian',
       'lon_zero': 0.,
       'nx': nx,
       'ny': ny,
    }
}
