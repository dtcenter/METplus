import os
import sys
import datetime as dt
import pandas as pd
import numpy as np

pd.set_option('display.max_rows', None)

# Accept command line arguments from METplus
usage = ("Usage: read_nysm.py VALID_TIME USECASE_DIR OBS_DIR MIN_LATENT_HEAT_FLUX"
         " WINDOW_SECONDS GEN_WINDOW_SECONDS BOWEN_MIN_SAMPLES")
arg_cnt = len(sys.argv)
if arg_cnt < 8:
    print("ERROR: read_nysm.py -> Missing command line argument(s).")
    print(usage)
    sys.exit(1)

last_index = 8
if last_index < arg_cnt:
    print(" INFO: read_nysm.py -> Too many arguments, ignored {o}.".format(
        o=' '.join(sys.argv[last_index:])))
    print(usage)

valid_time = sys.argv[1]
metplus_usecase_dir = sys.argv[2]
metplus_obs_input_dir = sys.argv[3]
min_latent_heat_flux = float(sys.argv[4])
window_around_valid_seconds = float(sys.argv[5])
gen_window_seconds = float(sys.argv[6])
bowen_min_samples = int(sys.argv[7])

# Set the list of variables to include.
orig_variable_list = ['TMP', 'TSOIL', 'SOILW', 'WIND', 'SNOD']
orig_flux_var_list = ['LHTFL', 'SHTFL', 'FRICV', 'GFLUX']

# Set the list of levels for soil temp and moisture
orig_level_list = ['0-0.1m', '0.1-0.4m', '0.4-1m']

# Set the list of flux site qc variables to include
LE_OK = 'flux LE_ok'
H_OK = 'flux H_ok'
G_6CM_OK = 'flux G_6cm_ok'
flux_site_qc_vars = [LE_OK, H_OK, G_6CM_OK, 'flux LE_QC', 'flux H_QC']

def flux_qc_passes(qc_vals):
    """Return True where a flux passes the test that POINT_STAT_OBS_QUALITY_INC
    applies to it: a flag of 11 to 16, or no flag (NA, stored as -9999)."""
    return ((qc_vals.values >= 11) & (qc_vals.values <= 16)) | (qc_vals.values == -9999)

# Custom QC flag variables to use with MET
flux_site_qc_flags = ['flux_LE_flag','flux_H_flag','flux_G_6cm_flag']

# Dictionary mapping grib variable names to variable names in the obs files
var_map = {'RH': 'relh',
           'SNOD': 'snow_depth',
           'SOILW': 'sm',
           'TMP': 'tair',
           'TSOIL': 'ts',
           'WIND': 'wspd_merge',
           'LHTFL': 'flux_LE',
           'SHTFL': 'flux_H',
           'FRICV': 'flux_USTAR',
           'GFLUX': 'flux_G_6cm',
           }
level_map = {'0-0.1m': '05',
             '0.1-0.4m': '25',
             '0.4-1m': '50'}
variable_list = []
for var in orig_variable_list:
    if var in ['RH', 'SNOD', 'TMP', 'WIND', 'LHTFL', 'SHTFL', 'FRICV', 'GFLUX']:
        variable_list.append(var_map[var])
    elif var in ['SOILW', 'TSOIL']:
        for lev in orig_level_list:
            variable_list.append('{}{}'.format(var_map[var], level_map[lev]))
flux_var_list = []
for var in orig_flux_var_list:
    flux_var_list.append(var_map[var])
flux_var_list_file = ['flux LE', 'flux H', 'flux USTAR', 'flux G_6cm'] + flux_site_qc_vars
full_var_list = variable_list + flux_var_list

# Determine whether a single monthly file or two monthly files are needed based on the valid
# time and the time window (WINDOW_SECONDS before and after the valid time).
# Flux files are yearly instead of monthly, so they need a separate file date list.
time_window = window_around_valid_seconds
valid_beg_dt = dt.datetime.strptime(valid_time, '%Y%m%d%H')
valid_end_dt = dt.datetime.strptime(valid_time, '%Y%m%d%H')
valid_time_window_beg = valid_beg_dt - dt.timedelta(seconds=time_window)
valid_time_window_end = valid_end_dt + dt.timedelta(seconds=time_window)
valid_time_beg_str = valid_time_window_beg.strftime('%Y%m%d%H')
valid_time_end_str = valid_time_window_end.strftime('%Y%m%d%H')

print("")
print("INFO: in read_nysm.py:")
print(f"INFO: LOOKING FOR OBSERVATIONS AROUND: {valid_time}")
print(f"INFO: STARTING AT: {valid_time_beg_str}")
print(f"INFO: ENDING AT: {valid_time_end_str}")
print("")

if valid_time_window_beg.strftime('%Y%m') == valid_time_window_end.strftime('%Y%m'):
    file_date_list = [valid_time_window_beg]
else:
    file_date_list = [valid_time_window_beg, valid_time_window_end]

if valid_time_window_beg.strftime('%Y') == valid_time_window_end.strftime('%Y'):
    flux_date_list = [valid_time_window_beg]
else:
    flux_date_list = [valid_time_window_beg, valid_time_window_end]

site_data = []

# Open the station metadata files (nysm_standard.csv and nysm_flux.csv).
station_file = os.path.join(metplus_usecase_dir,'nysm_standard.csv')
station_metadata = pd.read_csv(station_file, usecols=['stid', 'lat [degrees]', 'lon [degrees]', 'elevation [m]'])
station_metadata = station_metadata.rename(columns={'lat [degrees]': 'lat', 'lon [degrees]': 'lon', 'elevation [m]': 'elevation'})
flux_file = os.path.join(metplus_usecase_dir,'nysm_flux.csv')
flux_sites = pd.read_csv(flux_file, usecols=['stid'])
flux_sites = flux_sites['stid'].to_list()

# Loop over each station ID, open the required file(s) for station, and subset data by only keeping time window and selected variables.
for row in station_metadata.itertuples():

    data = pd.DataFrame()

    print(f'LOOKING FOR STANDARD DATA FOR: {row.stid}')

    # Only some sites are Flux sites
    isFlux = False

    # Observed Bowen ratio for this site, computed below for flux sites
    bowen = np.nan

    # Open and save the standard data.
    for file_date in file_date_list:
        file = os.path.join(metplus_obs_input_dir,"standard_sites/{}/{}_STANDARD_{}.csv".format(
                file_date.strftime('%m'), file_date.strftime('%Y%m'), row.stid))
        try:
            file_data = pd.read_csv(file, usecols=['datetime'] + variable_list)
            file_data['datetime'] = pd.to_datetime(file_data['datetime'], format='%Y%m%dT%H%M')
            file_data = file_data.loc[(file_data['datetime'] >= valid_time_window_beg) & (file_data['datetime'] <= valid_time_window_end)]
            data = pd.concat([data, file_data], ignore_index=True)
        except FileNotFoundError:
            print("File: {} does not exist. Skipping file.".format(file))

    # If there was no standard data found, report and move to the next site.
    # Check the data accumulated for this station rather than the last file
    # read, which may be empty or left over from the previous station.
    if len(data)==0:
      print(f"NO STANDARD DATA FOUND FOR {row.stid}\n")
      continue
    else:
      print(f"ADDING STANDARD DATA FOR STATION: {row.stid}\n")

    # If the station is a flux site, open and save the flux data.
    if row.stid in flux_sites:

        print(f'\nLOOKING FOR FLUX DATA FOR FLUX SITE {row.stid}')

        flux_data = pd.DataFrame()
        for flux_date in flux_date_list:
            file = os.path.join(metplus_obs_input_dir,"flux_sites/{}{}.csv".format(row.stid, flux_date.strftime('%Y')))
            try:
                file_data = pd.read_csv(file, usecols=['flux TIMESTAMP_END'] + flux_var_list_file)
                file_data = file_data.rename(columns={'flux TIMESTAMP_END': 'datetime', 'flux LE': 'flux_LE', 'flux H': 'flux_H',
                                                      'flux USTAR': 'flux_USTAR', 'flux G_6cm': 'flux_G_6cm'})
                file_data['datetime'] = pd.to_datetime(file_data['datetime'], format='%Y%m%d%H%M')
                file_data = file_data.loc[(file_data['datetime'] >= valid_time_window_beg) & (file_data['datetime'] <= valid_time_window_end)]
                flux_data = pd.concat([flux_data, file_data], ignore_index=True)
            except FileNotFoundError:
                print("File: {} does not exist. Skipping file.".format(file))

        # If no flux data was found for the date range requested, keep the
        # standard observations for this site and treat it like a standard
        # site, rather than skipping the site entirely.
        if len(flux_data)==0:
          print(f"WARNING! NO FLUX DATA FOUND FOR {row.stid} FOR REQUESTED DATES. KEEPING STANDARD DATA ONLY.\n")

        else:
          isFlux = True
          data = pd.concat([data, flux_data], ignore_index=True)

          print(f"ADDING FLUX DATA FOR STATION: {row.stid}\n")

          print(f"SETTING FLUX QC FOR STATION: {row.stid}\n")

          # Adjust the "_ok" manual QC columns to be 0 and 10 rather than 0 and 1
          data[LE_OK] = data[LE_OK].astype('float') * 10.0
          data[H_OK] = data[H_OK].astype('float') * 10.0
          data[G_6CM_OK] = data[G_6CM_OK].astype('float') * 10.0

          # Now combine the manual QC with the automated QC value for H and LE. Anything > 10 passed manual QC,
          # while anything less than 10 did not pass the manual QC. A flux that failed the manual QC gets a
          # flag of 0 even when its automated flag is missing, so that it is not passed through as NA.
          data['flux_LE_flag'] = (data[LE_OK] + data['flux LE_QC'].astype('float')).mask(data[LE_OK] < 10.0, 0.0)
          data['flux_H_flag'] = (data[H_OK] + data['flux H_QC'].astype('float')).mask(data[H_OK] < 10.0, 0.0)

          # Note there was not an automated G_6cm_QC field, so to align this with the H and LE fields,
          # we set it to 11 everywhere it is 10, and leave the value as zero or missing elsewhere
          data['flux_G_6cm_flag'] = data[G_6CM_OK].astype('float')
          data['flux_G_6cm_flag'] = data['flux_G_6cm_flag'].where((data['flux_G_6cm_flag']<10.0)|(data['flux_G_6cm_flag'].isna()),11.0)

          # Compute the observed Bowen ratio as the ratio of the average sensible and latent heat
          # fluxes over the 30-minute samples that make up the window ending at the valid time.
          # Flux timestamps mark the end of each 30-minute average. Use only the samples where
          # both fluxes are present and pass the same quality control that Point-Stat applies
          # to them, so the two averages cover the same times. Leave the Bowen ratio missing
          # where fewer than BOWEN_MIN_SAMPLES samples pass, or where the average latent heat
          # flux is within MIN_LATENT_HEAT_FLUX of zero.
          in_window = ((data['datetime'] > valid_beg_dt - dt.timedelta(seconds=window_around_valid_seconds)) &
                       (data['datetime'] <= valid_beg_dt))
          have_both = data['flux_LE'].notna() & data['flux_H'].notna()
          le_passes = flux_qc_passes(data['flux_LE_flag'].fillna(-9999).astype('int'))
          h_passes = flux_qc_passes(data['flux_H_flag'].fillna(-9999).astype('int'))
          use_bowen = in_window & have_both & le_passes & h_passes
          n_bowen = int(use_bowen.sum())
          if n_bowen >= bowen_min_samples:
            mean_le = data.loc[use_bowen, 'flux_LE'].mean()
            mean_h = data.loc[use_bowen, 'flux_H'].mean()
            if abs(mean_le) >= min_latent_heat_flux:
              bowen = mean_h / mean_le
          print(f"BOWEN RATIO FOR STATION {row.stid}: {n_bowen} SAMPLES PASS QC, VALUE {bowen}\n")

          # Drop the QC vars as they are no longer needed
          data = data.drop(flux_site_qc_vars,axis=1)

    # Standard sites, and flux sites with no flux data in the window, get
    # missing values for the flux variables
    if not isFlux:
        data[flux_var_list] = np.nan

    # Populate the 11-column object for MET
    # Read and format the input 11-column observations:
    #   (1)  string:  Message_Type
    #   (2)  string:  Station_ID
    #   (3)  string:  Valid_Time(YYYYMMDD_HHMMSS)
    #   (4)  numeric: Lat(Deg North)
    #   (5)  numeric: Lon(Deg East)
    #   (6)  numeric: Elevation(msl)
    #   (7)  string:  Var_Name(or GRIB_Code)
    #   (8)  numeric: Level
    #   (9)  numeric: Height(msl or agl)
    #   (10) string:  QC_String
    #   (11) numeric: Observation_Value

    msg_type = "ADPSFC"
    qc_string = "NA"

    # Reset the index so it's just integers and not the times
    data = data.reset_index()

    # Use "melt" from Pandas to switch this from a wide dataframe to a long dataframe for each variable and time
    # The flux sites have additional QC to carry along
    if isFlux:
      melt_var_list = full_var_list + flux_site_qc_flags
    else:
      melt_var_list = full_var_list
    met_df = pd.melt(data,
                     id_vars="datetime",
                     value_vars=melt_var_list,
                     var_name='var',
                     value_name='obs')

    # Add the station and other MET-specific columns
    met_df['sid'] = [row.stid] * len(met_df)
    met_df['lat'] = [row.lat] * len(met_df)
    met_df['lon'] = [row.lon] * len(met_df)
    met_df['elv'] = [row.elevation] * len(met_df)
    met_df['typ'] = msg_type
    met_df['qc'] = qc_string
    met_df['vld'] = met_df['datetime'].dt.strftime('%Y%m%d_%H%M%S')
    met_df['lvl'] = ['NA'] * len(met_df)
    met_df['hgt'] = [-9999.] * len(met_df)

    # Handle levels and names for some variables
    met_df.loc[met_df['var']=='tair', 'var'] = 'TMP'
    met_df.loc[met_df['var']=='relh', 'var'] = 'RH'
    met_df.loc[met_df['var']=='wspd_merge', 'var'] = 'WIND'
    met_df.loc[met_df['var']=='snow_depth', 'var'] = 'SNOD'
    hgt_zero = (met_df['var'] == 'TMP') | (met_df['var'] == 'RH') | (met_df['var'] == 'WIND') | (met_df['var'] == 'SNOD')
    met_df.loc[hgt_zero, 'hgt'] = 0

    # Handle soil moisture levels and names
    sm05 = met_df['var'] == 'sm05'
    met_df.loc[sm05, 'hgt'] = 0.05
    met_df.loc[sm05, 'var'] = 'SOILW'
    met_df.loc[sm05, 'typ'] = 'SOILWDEPTH'

    sm25 = met_df['var'] == 'sm25'
    met_df.loc[sm25, 'hgt'] = 0.25
    met_df.loc[sm25, 'var'] = 'SOILW'
    met_df.loc[sm25, 'typ'] = 'SOILWDEPTH'

    sm50 = met_df['var'] == 'sm50'
    met_df.loc[sm50, 'hgt'] = 0.5
    met_df.loc[sm50, 'var'] = 'SOILW'
    met_df.loc[sm50, 'typ'] = 'SOILWDEPTH'

    # Handle soil temperature levels and names
    ts05 = met_df['var'] == 'ts05'
    met_df.loc[ts05, 'hgt'] = 0.05
    met_df.loc[ts05, 'var'] = 'TSOIL'
    met_df.loc[ts05, 'typ'] = 'TSOILDEPTH'

    ts25 = met_df['var'] == 'ts25'
    met_df.loc[ts25, 'hgt'] = 0.25
    met_df.loc[ts25, 'var'] = 'TSOIL'
    met_df.loc[ts25, 'typ'] = 'TSOILDEPTH'

    ts50 = met_df['var'] == 'ts50'
    met_df.loc[ts50, 'hgt'] = 0.5
    met_df.loc[ts50, 'var'] = 'TSOIL'
    met_df.loc[ts50, 'typ'] = 'TSOILDEPTH'

    # Handle flux variable levels and names
    if isFlux:
      fluxLE = met_df['var'] == 'flux_LE'
      fluxLEflag = met_df['var'] == 'flux_LE_flag'
      qcLEVals = met_df[fluxLEflag]['obs']
      qcLEVals = qcLEVals.where(~qcLEVals.isna(),-9999.).astype('int')
      met_df.loc[fluxLE, 'var'] = 'LHTFL'
      met_df.loc[fluxLE, 'lvl'] = 'L0'
      met_df.loc[fluxLE, 'qc'] = qcLEVals.astype('str').replace('-9999','NA').values
      
      fluxH = met_df['var'] == 'flux_H'
      fluxHflag = met_df['var'] == 'flux_H_flag'
      qcHVals = met_df[fluxHflag]['obs']
      qcHVals = qcHVals.where(~qcHVals.isna(),-9999.).astype('int')
      met_df.loc[fluxH, 'var'] = 'SHTFL'
      met_df.loc[fluxH, 'lvl'] = 'L0'
      met_df.loc[fluxH, 'qc'] = qcHVals.astype('str').replace('-9999','NA').values

      fluxUSTAR = met_df['var'] == 'flux_USTAR'
      met_df.loc[fluxUSTAR, 'var'] = 'FRICV'
      met_df.loc[fluxUSTAR, 'lvl'] = 'L0'

      fluxG6cm = met_df['var'] == 'flux_G_6cm'
      fluxG6cmflag = met_df['var'] == 'flux_G_6cm_flag'
      qcGVals = met_df[fluxG6cmflag]['obs']
      qcGVals = qcGVals.where(~qcGVals.isna(),-9999.).astype('int')
      met_df.loc[fluxG6cm, 'var'] = 'GFLUX'
      met_df.loc[fluxG6cm, 'lvl'] = 'L0'
      met_df.loc[fluxG6cm, 'qc'] = qcGVals.astype('str').replace('-9999','NA').values

      # Remove any of the flux flags as we don't need them for MET
      met_df = met_df[~met_df['var'].isin(flux_site_qc_flags)]

      # Add the observed Bowen ratio as a single observation at the valid time. It is built
      # only from samples that pass quality control, so it is given a passing flag of 11.
      if not np.isnan(bowen):
        bowen_df = pd.DataFrame([{'typ': msg_type, 'sid': row.stid,
                                  'vld': valid_beg_dt.strftime('%Y%m%d_%H%M%S'),
                                  'lat': row.lat, 'lon': row.lon, 'elv': row.elevation,
                                  'var': 'D_BOWEN', 'lvl': 'L0', 'hgt': 0, 'qc': '11',
                                  'obs': bowen}])
        met_df = pd.concat([met_df, bowen_df], ignore_index=True)

    # Reorder the columns to the order MET expects
    met_df = met_df[['typ','sid','vld','lat','lon','elv','var','lvl','hgt','qc','obs']]
   
    # Replace NaN values with MET's missing data value
    met_df['obs'] = met_df['obs'].where(~met_df['obs'].isna(),-9999.)
    
    # Append each site's time-averaged data to a list
    site_data.append(met_df)

# If we found no data report and exit
if len(site_data)==0:
  print("NO DATA TO PROCESS.")
  sys.exit(1)

# Concatenate data from all sites into a single Dataframe
all_sites = pd.concat(site_data)

# Keep only the observations that Point-Stat can use, which makes the
# ASCII2NC output much smaller and Point-Stat much faster. Drop missing
# values. Keep the flux observations in the window before the valid time,
# which are averaged, the Bowen ratio observations at the valid time, and the
# other observations within the general window around the valid time.
all_sites = all_sites[all_sites['obs'] != -9999.]
offset = (pd.to_datetime(all_sites['vld'], format='%Y%m%d_%H%M%S') - valid_beg_dt).dt.total_seconds()
is_flux = all_sites['var'].isin(['LHTFL', 'SHTFL', 'GFLUX', 'D_BOWEN'])
# Flux timestamps mark the end of each 30-minute average, so the 12 averages
# that make up the window end after its start and up to the valid time.
keep_flux = is_flux & (offset > -window_around_valid_seconds) & (offset <= 0)
keep_gen = ~is_flux & (offset.abs() <= gen_window_seconds)
all_sites = all_sites[keep_flux | keep_gen]
print(f"INFO: KEEPING {len(all_sites)} OBSERVATIONS FOR {valid_time}")

# Convert the Dataframe to the object MET expects
point_data = all_sites.values.tolist()
