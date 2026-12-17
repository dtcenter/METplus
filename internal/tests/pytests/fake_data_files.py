"""! Fake input files used by the METplus unit tests.

The fake_data_dir fixture in conftest.py writes these files to a temporary
directory once per test session. Most of the files are empty because the
tests only check that they exist or how their names are matched to a
filename template. A few hold text that the tests read, and a few are
compressed so the tests can decompress them.
"""

# files that are created empty
EMPTY_FILES = (
    'accum/20160904/file.2016090412.01h',
    'accum/20160904/file.2016090413.01h',
    'accum/20160904/file.2016090414.01h',
    'accum/20160904/file.2016090415.01h',
    'accum/20160904/file.2016090416.01h',
    'accum/20160904/file.2016090417.01h',
    'accum/20160904/file.2016090418.01h',
    'accum/20160904/file.2016090418.06h',
    'ascii/precip24_2010010112.ascii',
    'ascii/precip24_2010010118.ascii',
    'config_metplus/both/metplus_config/defaults.conf',
    'config_metplus/both/metplus_config/metplus_data.conf',
    'config_metplus/both/metplus_config/metplus_logging.conf',
    'config_metplus/both/metplus_config/metplus_runtime.conf',
    'config_metplus/both/metplus_config/metplus_system.conf',
    'config_metplus/new/metplus_config/defaults.conf',
    'config_metplus/old/metplus_config/metplus_data.conf',
    'config_metplus/old/metplus_config/metplus_logging.conf',
    'config_metplus/old/metplus_config/metplus_runtime.conf',
    'config_metplus/old/metplus_config/metplus_system.conf',
    'daily/file.20180131.txt',
    'daily/file.20180201.txt',
    'daily/file.20180202.txt',
    'daily/file.20180207.txt',
    'ens/2009123106/arw-fer-gep1/d01_2009123106_02400.grib',
    'ens/2009123106/arw-fer-gep5/d01_2009123106_02400.grib',
    'ens/2009123106/arw-sch-gep6/d01_2009123106_02400.grib',
    'ens/2009123106/arw-tom-gep3/d01_2009123106_02400.grib',
    'ens/2009123106/arw-tom-gep7/d01_2009123106_02400.grib',
    'ens/2009123112/arw-fer-gep1/d01_2009123112_02400.grib',
    'ens/2009123112/arw-fer-gep1/d01_2009123112_04800.grib',
    'ens/2009123112/arw-fer-gep5/d01_2009123112_02400.grib',
    'ens/2009123112/arw-fer-gep5/d01_2009123112_04800.grib',
    'ens/2009123112/arw-sch-gep2/d01_2009123112_02400.grib',
    'ens/2009123112/arw-sch-gep2/d01_2009123112_04800.grib',
    'ens/2009123112/arw-sch-gep6/d01_2009123112_02400.grib',
    'ens/2009123112/arw-sch-gep6/d01_2009123112_04800.grib',
    'ens/2009123112/arw-tom-gep3/d01_2009123112_02400.grib',
    'ens/2009123112/arw-tom-gep3/d01_2009123112_04800.grib',
    'ens/2009123112/arw-tom-gep7/d01_2009123112_02400.grib',
    'ens/2009123112/arw-tom-gep7/d01_2009123112_04800.grib',
    'ens/2009123118/arw-fer-gep1/d01_2009123118_02400.grib',
    'ens/2009123118/arw-fer-gep1/d01_2009123118_04800.grib',
    'ens/2009123118/arw-fer-gep5/d01_2009123118_02400.grib',
    'ens/2009123118/arw-fer-gep5/d01_2009123118_04800.grib',
    'ens/2009123118/arw-sch-gep2/d01_2009123118_02400.grib',
    'ens/2009123118/arw-sch-gep2/d01_2009123118_04800.grib',
    'ens/2009123118/arw-sch-gep6/d01_2009123118_02400.grib',
    'ens/2009123118/arw-sch-gep6/d01_2009123118_04800.grib',
    'ens/2009123118/arw-tom-gep3/d01_2009123118_02400.grib',
    'ens/2009123118/arw-tom-gep3/d01_2009123118_04800.grib',
    'ens/2009123118/arw-tom-gep7/d01_2009123118_02400.grib',
    'ens/2009123118/arw-tom-gep7/d01_2009123118_04800.grib',
    'fake/20180201/data_2018020100.nc',
    'fake/20180201/data_2018020106.nc',
    'fake/20180201/data_2018020112.nc',
    'fake/20180201/data_2018020118.nc',
    'fcst/20160904/file.2016090415f003.nc',
    'fcst/20160904/file.2016090415f009.nc',
    'fcst/20170510/20170510_i00_f003_HRRRTLE_PHPT.grb2',
    'fcst/20170510/20170510_i01_f002_HRRRTLE_PHPT.grb2',
    'fcst/20170510/20170510_i02_f001_HRRRTLE_PHPT.grb2',
    'fcst/20170510/20170510_i03_f001_HRRRTLE_PHPT.grb2',
    'fcst/20170510/20170510_i03_f002_HRRRTLE_PHPT.grb2',
    'fcst/20170510/20170510_i03_f003_HRRRTLE_PHPT.grb2',
    'fcst/20170510/20170510_i03_f006_HRRRTLE_PHPT.grb2',
    'fcst/20170510/20170510_i03_f012_HRRRTLE_PHPT.grb2',
    'fcst/20180201/file.2018020112f009.nc',
    'fcst/20180201/file.2018020115f006.nc',
    'fcst/20180201/file.2018020118f003.nc',
    'fcst/20180201/file.2018020119f003.nc',
    'fcst/file.2018013118f012.nc',
    'fcst/file.2018020115f006.nc',
    'fcst/file.2018020118f003.nc',
    'fcst/file.2018020119f003.nc',
    'madis/metar_2019040912_F000.nc',
    'madis/metar_2019040918_F000.nc',
    'obs/14z.prepbufr.tm02.20200201',
    'obs/18z.prepbufr.tm06.20200201',
    'obs/2010010106_obs_file',
    'obs/2010010112_obs_file',
    'obs/2010010118_obs_file',
    'obs/2010010218_obs_file',
    'obs/20170510/qpe_2017051003_A06.nc',
    'obs/20170510/qpe_2017051004_A06.nc',
    'obs/20170510/qpe_2017051005_A06.nc',
    'obs/20170510/qpe_2017051006_A06.nc',
    'obs/20170510/qpe_2017051009_A06.nc',
    'obs/20170510/qpe_2017051012_A06.nc',
    'obs/20170510/qpe_2017051015_A06.nc',
    'obs/20180131/20180131_2345',
    'obs/20180201/20180201_0013',
    'obs/20180201_0045',
    'obs/20180202/20180202_0013',
    'pcp_in/add/20190802_i1800_m0_f1805.nc',
    'pcp_in/add/20190802_i1800_m0_f1810.nc',
    'pcp_in/add/20190802_i1800_m0_f1815.nc',
    'pcp_in/bucket/2012040900_F006.grib',
    'pcp_in/bucket/2012040900_F012.grib',
    'pcp_in/bucket/2012040900_F015.grib',
    'pcp_in/derive/2005080700/00.tm00_G212',
    'pcp_in/derive/2005080700/03.tm00_G212',
    'pcp_in/derive/2005080700/06.tm00_G212',
    'pcp_in/derive/2005080700/09.tm00_G212',
    'pcp_in/derive/2005080700/12.tm00_G212',
    'pcp_in/derive/2005080700/15.tm00_G212',
    'pcp_in/derive/2005080700/18.tm00_G212',
    'pcp_in/derive/2005080700/21.tm00_G212',
    'pcp_in/derive/2005080700/24.tm00_G212',
    'pcp_in/loop_custom/ens1/2009123112_02400.grib',
    'pcp_in/loop_custom/ens2/2009123112_02400.grib',
    'pcp_in/loop_custom/ens3/2009123112_02400.grib',
    'pcp_in/loop_custom/ens4/2009123112_02400.grib',
    'pcp_in/loop_custom/ens5/2009123112_02400.grib',
    'pcp_in/loop_custom/ens6/2009123112_02400.grib',
    'stat_data/empty_filter.tcst',
    'tc_gen/edeck/edeck_fake_2016020100',
    'tc_gen/edeck/edeck_fake_2016020112',
    'tc_gen/edeck/edeck_fake_2016020200',
    'tc_gen/edeck/edeck_fake_2016020212',
    'tc_gen/edeck/edeck_fake_2016103100',
    'tc_gen/edeck/edeck_fake_2017020100',
    'tc_gen/edeck/edeck_fake_2017020112',
    'tc_gen/edeck/edeck_fake_2017020200',
    'tc_gen/edeck/edeck_fake_2017020212',
    'tc_gen/edeck/edeck_fake_2017103100',
    'tc_gen/edeck/edeck_fake_2017103112',
    'tc_gen/edeck/edeck_fake_2017123018',
    'tc_gen/genesis/genesis_fake_2016020100',
    'tc_gen/genesis/genesis_fake_2016020112',
    'tc_gen/genesis/genesis_fake_2016020200',
    'tc_gen/genesis/genesis_fake_2016020212',
    'tc_gen/genesis/genesis_fake_2016103100',
    'tc_gen/genesis/genesis_fake_2016103112',
    'tc_gen/genesis/genesis_fake_2017020100',
    'tc_gen/genesis/genesis_fake_2017020112',
    'tc_gen/genesis/genesis_fake_2017020200',
    'tc_gen/genesis/genesis_fake_2017020212',
    'tc_gen/genesis/genesis_fake_2017103100',
    'tc_gen/genesis/genesis_fake_2017103112',
    'tc_gen/genesis/genesis_fake_2017123018',
    'tc_gen/shape/shape_fake_2016020100',
    'tc_gen/shape/shape_fake_2016020112',
    'tc_gen/shape/shape_fake_2016020200',
    'tc_gen/shape/shape_fake_2016020212',
    'tc_gen/shape/shape_fake_2017020100',
    'tc_gen/shape/shape_fake_2017020112',
    'tc_gen/shape/shape_fake_2017020200',
    'tc_gen/shape/shape_fake_2017020212',
    'tc_gen/shape/shape_fake_2017103100',
    'tc_gen/shape/shape_fake_2017103112',
    'tc_gen/shape/shape_fake_2017123018',
    'tc_gen/track/track_fake_2016020100',
    'tc_gen/track/track_fake_2016020112',
    'tc_gen/track/track_fake_2016020200',
    'tc_gen/track/track_fake_2016020212',
    'tc_gen/track/track_fake_2016103100',
    'tc_gen/track/track_fake_2016103112',
    'tc_gen/track/track_fake_2017020100',
    'tc_gen/track/track_fake_2017020112',
    'tc_gen/track/track_fake_2017020200',
    'tc_gen/track/track_fake_2017020212',
    'tc_gen/track/track_fake_2017103100',
    'tc_gen/track/track_fake_2017103112',
    'tc_gen/track/track_fake_2017123018',
    'tc_gen/track/track_fake_2018020100',
    'tc_gen/track/track_fake_2018020112',
    'tc_gen/track/track_fake_2018020200',
    'tc_gen/track/track_fake_2018020212',
    'tc_gen/track/track_fake_2018103100',
    'tc_gen/track/track_fake_2018103112',
    'tc_pairs/adeck/amlq2014123118.gfso.0104',
    'tc_pairs/adeck/amlq2014123118.gfso.0106',
    'tc_pairs/adeck/fake_file',
    'tc_pairs/bdeck/bmlq2014123118.gfso.0104',
    'tc_pairs/bdeck/bmlq2014123118.gfso.0106',
    'tc_pairs/bdeck/get_bdeck_balq2014123118.gfso.0104',
    'tc_pairs/bdeck/get_bdeck_bmlq2014123118.gfso.0104',
    'tc_pairs/bdeck/get_bdeck_bmlq2014123118.gfso.0105',
    'tc_pairs/bdeck/get_bdeck_bmlq2019123118.gfso.0104',
    'tc_pairs/bdeck/storm_id_bal092019.dat',
    'tc_pairs/bdeck/storm_id_bal102019.dat',
    'tc_pairs/bdeck/storm_id_bml092019.dat',
    'tc_pairs/bdeck/storm_id_bml102019.dat',
    'tc_pairs/edeck/emlq2014123118.gfso.0104',
    'tc_pairs/edeck/storm_id_eal092019.dat',
    'tc_pairs/edeck/storm_id_eal102019.dat',
    'tc_pairs/edeck/storm_id_eml092019.dat',
    'tc_pairs/edeck/storm_id_eml102019.dat',
    'tiles/fcst/20141214_00/ML1201072014/FCST_TILE_F000_gfs_4_20141214_0000_000.nc',
    'tiles/fcst/20141214_00/ML1201072014/FCST_TILE_F006_gfs_4_20141214_0000_006.nc',
    'tiles/fcst/20141214_00/ML1201072014/FCST_TILE_F012_gfs_4_20141214_0000_012.nc',
    'tiles/fcst/20141214_00/ML1221072014/FCST_TILE_F000_gfs_4_20141214_0000_000.nc',
    'tiles/fcst/20141214_00/ML1221072014/FCST_TILE_F006_gfs_4_20141214_0000_006.nc',
    'tiles/fcst/20141214_00/ML1221072014/FCST_TILE_F012_gfs_4_20141214_0000_012.nc',
    'tiles/fcst/20141215_00/ML1291072014/FCST_TILE_F000_gfs_4_20141215_0000_000.nc',
    'tiles/fcst/20141215_00/ML1291072014/FCST_TILE_F006_gfs_4_20141215_0000_006.nc',
    'tiles/fcst/20141215_00/ML1291072014/FCST_TILE_F012_gfs_4_20141215_0000_012.nc',
    'tiles/obs/20141214_00/ML1201072014/OBS_TILE_F000_gfs_4_20141214_0000_000.nc',
    'tiles/obs/20141214_00/ML1201072014/OBS_TILE_F006_gfs_4_20141214_0000_006.nc',
    'tiles/obs/20141214_00/ML1201072014/OBS_TILE_F012_gfs_4_20141214_0000_012.nc',
    'tiles/obs/20141214_00/ML1221072014/OBS_TILE_F000_gfs_4_20141214_0000_000.nc',
    'tiles/obs/20141214_00/ML1221072014/OBS_TILE_F006_gfs_4_20141214_0000_006.nc',
    'tiles/obs/20141214_00/ML1221072014/OBS_TILE_F012_gfs_4_20141214_0000_012.nc',
    'tiles/obs/20141215_00/ML1291072014/OBS_TILE_F000_gfs_4_20141215_0000_000.nc',
    'tiles/obs/20141215_00/ML1291072014/OBS_TILE_F006_gfs_4_20141215_0000_006.nc',
    'tiles/obs/20141215_00/ML1291072014/OBS_TILE_F012_gfs_4_20141215_0000_012.nc',
    'user_script/init_20141024093015_valid_20141031093015_lead_168.nc',
    'user_script/init_20141024213015_valid_20141031213015_lead_168.nc',
    'user_script/init_20141025093015_valid_20141031093015_lead_144.nc',
    'user_script/init_20141025093015_valid_20141101093015_lead_168.nc',
    'user_script/init_20141025213015_valid_20141031213015_lead_144.nc',
    'user_script/init_20141026093015_valid_20141031093015_lead_120.nc',
    'user_script/init_20141026093015_valid_20141101093015_lead_144.nc',
    'user_script/init_20141026213015_valid_20141031213015_lead_120.nc',
    'user_script/init_20141027093015_valid_20141031093015_lead_096.nc',
    'user_script/init_20141027093015_valid_20141101093015_lead_120.nc',
    'user_script/init_20141027213015_valid_20141031213015_lead_096.nc',
    'user_script/init_20141028093015_valid_20141031093015_lead_072.nc',
    'user_script/init_20141028093015_valid_20141101093015_lead_096.nc',
    'user_script/init_20141028213015_valid_20141031213015_lead_072.nc',
    'user_script/init_20141029093015_valid_20141031093015_lead_048.nc',
    'user_script/init_20141029093015_valid_20141101093015_lead_072.nc',
    'user_script/init_20141029213015_valid_20141031213015_lead_048.nc',
    'user_script/init_20141030093015_valid_20141031093015_lead_024.nc',
    'user_script/init_20141030093015_valid_20141101093015_lead_048.nc',
    'user_script/init_20141030213015_valid_20141031093015_lead_012.nc',
    'user_script/init_20141030213015_valid_20141031213015_lead_024.nc',
    'user_script/init_20141031093015_valid_20141031093015_lead_000.nc',
    'user_script/init_20141031093015_valid_20141031213015_lead_012.nc',
    'user_script/init_20141031093015_valid_20141101093015_lead_024.nc',
    'user_script/init_20141031093015_valid_20141102093015_lead_048.nc',
    'user_script/init_20141031093015_valid_20141103093015_lead_072.nc',
    'user_script/init_20141031093015_valid_20141104093015_lead_096.nc',
    'user_script/init_20141031093015_valid_20141105093015_lead_120.nc',
    'user_script/init_20141031093015_valid_20141106093015_lead_144.nc',
    'user_script/init_20141031093015_valid_20141107093015_lead_168.nc',
    'user_script/init_20141031213015_valid_20141031213015_lead_000.nc',
    'user_script/init_20141031213015_valid_20141101093015_lead_012.nc',
    'user_script/init_20141031213015_valid_20141101213015_lead_024.nc',
    'user_script/init_20141031213015_valid_20141102213015_lead_048.nc',
    'user_script/init_20141031213015_valid_20141103213015_lead_072.nc',
    'user_script/init_20141031213015_valid_20141104213015_lead_096.nc',
    'user_script/init_20141031213015_valid_20141105213015_lead_120.nc',
    'user_script/init_20141031213015_valid_20141106213015_lead_144.nc',
    'user_script/init_20141031213015_valid_20141107213015_lead_168.nc',
    'user_script/init_20141101093015_valid_20141101093015_lead_000.nc',
    'user_script/init_20141101093015_valid_20141101213015_lead_012.nc',
    'user_script/init_20141101093015_valid_20141102093015_lead_024.nc',
    'user_script/init_20141101093015_valid_20141103093015_lead_048.nc',
    'user_script/init_20141101093015_valid_20141104093015_lead_072.nc',
    'user_script/init_20141101093015_valid_20141105093015_lead_096.nc',
    'user_script/init_20141101093015_valid_20141106093015_lead_120.nc',
    'user_script/init_20141101093015_valid_20141107093015_lead_144.nc',
    'user_script/init_20141101093015_valid_20141108093015_lead_168.nc',
    'zip/testfile4.txt',
)

# files that are created with this content
TEXT_FILES = {
    'file_lists/FCST_FILES_ML1200942014': """\
file_list
/fake/path/of/file/FCST_TILE_F012_gfs_4_20141214_0000_000.nc
/fake/path/of/file/FCST_TILE_F018_gfs_4_20141214_0000_000.nc
/fake/path/of/file/FCST_TILE_F000_gfs_4_20141214_0000_000.nc
/fake/path/of/file/FCST_TILE_F006_gfs_4_20141214_0000_000.nc
/fake/path/of/file/FCST_TILE_F048_gfs_4_20141214_0000_000.nc
/fake/path/of/file/FCST_TILE_F024_gfs_4_20141214_0000_000.nc
/fake/path/of/file/FCST_TILE_F042_gfs_4_20141214_0000_000.nc
/fake/path/of/file/FCST_TILE_F030_gfs_4_20141214_0000_000.nc
/fake/path/of/file/FCST_TILE_F036_gfs_4_20141214_0000_000.nc""",
    'mtd/fake_mtd_2d.txt': """\
VERSION  MODEL  DESC  FCST_LEAD       FCST_VALID  OBS_LEAD        OBS_VALID  T_DELTA  FCST_T_BEG  FCST_T_END  FCST_RAD  FCST_THR  OBS_T_BEG  OBS_T_END  OBS_RAD  OBS_THR  FCST_VAR  FCST_UNITS  FCST_LEV  OBS_VAR  OBS_UNITS  OBS_LEV  OBJECT_ID  OBJECT_CAT  TIME_INDEX   AREA  CENTROID_X  CENTROID_Y  CENTROID_LAT  CENTROID_LON  AXIS_ANG  INTENSITY_10  INTENSITY_25  INTENSITY_50  INTENSITY_75  INTENSITY_90  INTENSITY_99
V10.0.0    WRF    NA     060000  20050807_060000    000000  20050807_060000   030000          -1           1        10     >=0.0         -1          1       10    >=0.0   APCP_03      kg/m^2       A03  APCP_03     kg/m^2       A3       F001       CF001           0    972      178.00       63.50         37.26        -61.49     90.00      -9999.00      -9999.00      -9999.00      -9999.00      -9999.00      -9999.00
V10.0.0    WRF    NA     090000  20050807_090000    000000  20050807_090000   030000          -1           1        10     >=0.0         -1          1       10    >=0.0   APCP_03      kg/m^2       A03  APCP_03     kg/m^2       A3       F001       CF001           1    972      178.00       63.50         37.26        -61.49     90.00      -9999.00      -9999.00      -9999.00      -9999.00      -9999.00      -9999.00
V10.0.0    WRF    NA     120000  20050807_120000    000000  20050807_120000   030000          -1           1        10     >=0.0         -1          1       10    >=0.0   APCP_03      kg/m^2       A03  APCP_03     kg/m^2       A3       F001       CF001           2    972      178.00       63.50         37.26        -61.49     90.00      -9999.00      -9999.00      -9999.00      -9999.00      -9999.00      -9999.00
V10.0.0    WRF    NA     060000  20050807_060000    000000  20050807_060000   030000          -1           1        10     >=0.0         -1          1       10    >=0.0   APCP_03      kg/m^2       A03  APCP_03     kg/m^2       A3       F002       CF001           0    864        5.50       63.50         34.78       -138.94     90.00      -9999.00      -9999.00      -9999.00      -9999.00      -9999.00      -9999.00
V10.0.0    WRF    NA     090000  20050807_090000    000000  20050807_090000   030000          -1           1        10     >=0.0         -1          1       10    >=0.0   APCP_03      kg/m^2       A03  APCP_03     kg/m^2       A3       F002       CF001           1    864        5.50       63.50         34.78       -138.94     90.00      -9999.00      -9999.00      -9999.00      -9999.00      -9999.00      -9999.00
V10.0.0    WRF    NA     120000  20050807_120000    000000  20050807_120000   030000          -1           1        10     >=0.0         -1          1       10    >=0.0   APCP_03      kg/m^2       A03  APCP_03     kg/m^2       A3       F002       CF001           2    864        5.50       63.50         34.78       -138.94     90.00      -9999.00      -9999.00      -9999.00      -9999.00      -9999.00      -9999.00
V10.0.0    WRF    NA     060000  20050807_060000    000000  20050807_060000   030000          -1           1        10     >=0.0         -1          1       10    >=0.0   APCP_03      kg/m^2       A03  APCP_03     kg/m^2       A3       F003       CF001           0   9248       94.90       63.63         40.51        -99.21     -1.84          0.00          0.00          0.00          0.00          0.30          5.46
V10.0.0    WRF    NA     090000  20050807_090000    000000  20050807_090000   030000          -1           1        10     >=0.0         -1          1       10    >=0.0   APCP_03      kg/m^2       A03  APCP_03     kg/m^2       A3       F003       CF001           1   9248       94.90       63.63         40.51        -99.21     -1.84          0.00          0.00          0.00          0.00          0.14          4.32
V10.0.0    WRF    NA     120000  20050807_120000    000000  20050807_120000   030000          -1           1        10     >=0.0         -1          1       10    >=0.0   APCP_03      kg/m^2       A03  APCP_03     kg/m^2       A3       F003       CF001           2   9248       94.90       63.63         40.51        -99.21     -1.84          0.00          0.00          0.00          0.00          0.14          4.68
V10.0.0    WRF    NA     060000  20050807_060000    000000  20050807_060000   030000          -1           1        10     >=0.0         -1          1       10    >=0.0   APCP_03      kg/m^2       A03  APCP_03     kg/m^2       A3       O001       CO001           0    972      178.00       63.50         37.26        -61.49     90.00      -9999.00      -9999.00      -9999.00      -9999.00      -9999.00      -9999.00
V10.0.0    WRF    NA     090000  20050807_090000    000000  20050807_090000   030000          -1           1        10     >=0.0         -1          1       10    >=0.0   APCP_03      kg/m^2       A03  APCP_03     kg/m^2       A3       O001       CO001           1    972      178.00       63.50         37.26        -61.49     90.00      -9999.00      -9999.00      -9999.00      -9999.00      -9999.00      -9999.00
V10.0.0    WRF    NA     120000  20050807_120000    000000  20050807_120000   030000          -1           1        10     >=0.0         -1          1       10    >=0.0   APCP_03      kg/m^2       A03  APCP_03     kg/m^2       A3       O001       CO001           2    972      178.00       63.50         37.26        -61.49     90.00      -9999.00      -9999.00      -9999.00      -9999.00      -9999.00      -9999.00
V10.0.0    WRF    NA     060000  20050807_060000    000000  20050807_060000   030000          -1           1        10     >=0.0         -1          1       10    >=0.0   APCP_03      kg/m^2       A03  APCP_03     kg/m^2       A3       O002       CO001           0    864        5.50       63.50         34.78       -138.94     90.00      -9999.00      -9999.00      -9999.00      -9999.00      -9999.00      -9999.00
V10.0.0    WRF    NA     090000  20050807_090000    000000  20050807_090000   030000          -1           1        10     >=0.0         -1          1       10    >=0.0   APCP_03      kg/m^2       A03  APCP_03     kg/m^2       A3       O002       CO001           1    864        5.50       63.50         34.78       -138.94     90.00      -9999.00      -9999.00      -9999.00      -9999.00      -9999.00      -9999.00
V10.0.0    WRF    NA     120000  20050807_120000    000000  20050807_120000   030000          -1           1        10     >=0.0         -1          1       10    >=0.0   APCP_03      kg/m^2       A03  APCP_03     kg/m^2       A3       O002       CO001           2    864        5.50       63.50         34.78       -138.94     90.00      -9999.00      -9999.00      -9999.00      -9999.00      -9999.00      -9999.00
V10.0.0    WRF    NA     060000  20050807_060000    000000  20050807_060000   030000          -1           1        10     >=0.0         -1          1       10    >=0.0   APCP_03      kg/m^2       A03  APCP_03     kg/m^2       A3       O003       CO001           0   1662      102.79       59.38         39.06        -95.55    -17.11          0.00          0.00          0.00          0.00          0.30          2.70
V10.0.0    WRF    NA     090000  20050807_090000    000000  20050807_090000   030000          -1           1        10     >=0.0         -1          1       10    >=0.0   APCP_03      kg/m^2       A03  APCP_03     kg/m^2       A3       O003       CO001           1   1662      102.79       59.38         39.06        -95.55    -17.11          0.00          0.00          0.00          0.00          0.10          1.88
V10.0.0    WRF    NA     120000  20050807_120000    000000  20050807_120000   030000          -1           1        10     >=0.0         -1          1       10    >=0.0   APCP_03      kg/m^2       A03  APCP_03     kg/m^2       A3       O003       CO001           2   1662      102.79       59.38         39.06        -95.55    -17.11          0.00          0.00          0.00          0.01          0.06          1.01
V10.0.0    WRF    NA     060000  20050807_060000    000000  20050807_060000   030000          -1           1        10     >=0.0         -1          1       10    >=0.0   APCP_03      kg/m^2       A03  APCP_03     kg/m^2       A3      CF001       CF001           0  11084       95.21       63.61         40.51        -99.06     -0.53      -9999.00          0.00          0.00          0.00          0.17          5.09
V10.0.0    WRF    NA     090000  20050807_090000    000000  20050807_090000   030000          -1           1        10     >=0.0         -1          1       10    >=0.0   APCP_03      kg/m^2       A03  APCP_03     kg/m^2       A3      CF001       CF001           1  11084       95.21       63.61         40.51        -99.06     -0.53      -9999.00          0.00          0.00          0.00          0.07          4.05
V10.0.0    WRF    NA     120000  20050807_120000    000000  20050807_120000   030000          -1           1        10     >=0.0         -1          1       10    >=0.0   APCP_03      kg/m^2       A03  APCP_03     kg/m^2       A3      CF001       CF001           2  11084       95.21       63.61         40.51        -99.06     -0.53      -9999.00          0.00          0.00          0.00          0.08          4.16
V10.0.0    WRF    NA     060000  20050807_060000    000000  20050807_060000   030000          -1           1        10     >=0.0         -1          1       10    >=0.0   APCP_03      kg/m^2       A03  APCP_03     kg/m^2       A3      CO001       CO001           0   3498       99.66       61.54         39.82        -96.99     -0.83      -9999.00      -9999.00      -9999.00          0.00          0.00          2.00
V10.0.0    WRF    NA     090000  20050807_090000    000000  20050807_090000   030000          -1           1        10     >=0.0         -1          1       10    >=0.0   APCP_03      kg/m^2       A03  APCP_03     kg/m^2       A3      CO001       CO001           1   3498       99.66       61.54         39.82        -96.99     -0.83      -9999.00      -9999.00      -9999.00          0.00          0.00          0.50
V10.0.0    WRF    NA     120000  20050807_120000    000000  20050807_120000   030000          -1           1        10     >=0.0         -1          1       10    >=0.0   APCP_03      kg/m^2       A03  APCP_03     kg/m^2       A3      CO001       CO001           2   3498       99.66       61.54         39.82        -96.99     -0.83      -9999.00      -9999.00      -9999.00          0.00          0.01          0.31
""",
    'stat_data/another_fake_filter_20141214_00.tcst': """\
VERSION AMODEL BMODEL DESC STORM_ID     BASIN CYCLONE STORM_NAME INIT            LEAD   VALID           INIT_MASK VALID_MASK LINE_TYPE TOTAL INDEX LEVEL WATCH_WARN INITIALS ALAT  ALON  BLAT  BLON  TK_ERR    X_ERR      Y_ERR     ALTK_ERR     CRTK_ERR  ADLAND     BDLAND     AMSLP BMSLP AMAX_WIND BMAX_WIND AAL_WIND_34 BAL_WIND_34 ANE_WIND_34 BNE_WIND_34 ASE_WIND_34 BSE_WIND_34 ASW_WIND_34 BSW_WIND_34 ANW_WIND_34 BNW_WIND_34 AAL_WIND_50 BAL_WIND_50 ANE_WIND_50 BNE_WIND_50 ASE_WIND_50 BSE_WIND_50 ASW_WIND_50 BSW_WIND_50 ANW_WIND_50 BNW_WIND_50 AAL_WIND_64 BAL_WIND_64 ANE_WIND_64 BNE_WIND_64 ASE_WIND_64 BSE_WIND_64 ASW_WIND_64 BSW_WIND_64 ANW_WIND_64 BNW_WIND_64 ARADP BRADP ARRP BRRP AMRD BMRD AGUSTS BGUSTS AEYE BEYE ADIR BDIR ASPEED BSPEED ADEPTH BDEPTH
V9.1    GFSO   GFSO   NA   ML1201072014 ML    120107  -79        20141214_000000 000000 20141214_000000 NA        NA         TCMPR         9     1    NA         NA       NA -50.3 125.6 -50.3 125.6   0          0         0          0           0        936.02612  936.02612   970   970        37        37          NA          NA         335         335          NA          NA          NA          NA         320         320          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA   971   971   54   54   NA   NA    106    106    3    3 -262 -262   -368   -368     NA     NA
V9.1    GFSO   GFSO   NA   ML1221072014 ML    122107  -79        20141214_000000 060000 20141214_060000 NA        NA         TCMPR         9     2    NA         NA       NA -52.3 130.8 -52.2 131     9.48525   -7.3465   -5.99991   -3.46332     8.82852  821.02435  811.54675   969   968        32        33          NA          NA          NA         336          NA          NA          NA          NA         224         257          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA   971   970  100   91   NA   NA     82    106    3    3 -203 -211   -285   -258     NA     NA
""",
    'stat_data/fake_filter_20141214_00.tcst': """\
VERSION AMODEL BMODEL DESC STORM_ID     BASIN CYCLONE STORM_NAME INIT            LEAD   VALID           INIT_MASK VALID_MASK LINE_TYPE TOTAL INDEX LEVEL WATCH_WARN INITIALS ALAT  ALON  BLAT  BLON  TK_ERR    X_ERR      Y_ERR     ALTK_ERR     CRTK_ERR  ADLAND     BDLAND     AMSLP BMSLP AMAX_WIND BMAX_WIND AAL_WIND_34 BAL_WIND_34 ANE_WIND_34 BNE_WIND_34 ASE_WIND_34 BSE_WIND_34 ASW_WIND_34 BSW_WIND_34 ANW_WIND_34 BNW_WIND_34 AAL_WIND_50 BAL_WIND_50 ANE_WIND_50 BNE_WIND_50 ASE_WIND_50 BSE_WIND_50 ASW_WIND_50 BSW_WIND_50 ANW_WIND_50 BNW_WIND_50 AAL_WIND_64 BAL_WIND_64 ANE_WIND_64 BNE_WIND_64 ASE_WIND_64 BSE_WIND_64 ASW_WIND_64 BSW_WIND_64 ANW_WIND_64 BNW_WIND_64 ARADP BRADP ARRP BRRP AMRD BMRD AGUSTS BGUSTS AEYE BEYE ADIR BDIR ASPEED BSPEED ADEPTH BDEPTH
V9.1    GFSO   GFSO   NA   ML1201072014 ML    120107  -79        20141214_000000 000000 20141214_000000 NA        NA         TCMPR         9     1    NA         NA       NA -50.3 125.6 -50.3 125.6   0          0         0          0           0        936.02612  936.02612   970   970        37        37          NA          NA         335         335          NA          NA          NA          NA         320         320          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA   971   971   54   54   NA   NA    106    106    3    3 -262 -262   -368   -368     NA     NA
V9.1    GFSO   GFSO   NA   ML1221072014 ML    122107  -79        20141214_000000 060000 20141214_060000 NA        NA         TCMPR         9     2    NA         NA       NA -52.3 130.8 -52.2 131     9.48525   -7.3465   -5.99991   -3.46332     8.82852  821.02435  811.54675   969   968        32        33          NA          NA          NA         336          NA          NA          NA          NA         224         257          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA   971   970  100   91   NA   NA     82    106    3    3 -203 -211   -285   -258     NA     NA
V9.1    GFSO   GFSO   NA   ML1241072014 ML    124107  -79        20141214_000000 120000 20141214_120000 NA        NA         TCMPR         9     3    NA         NA       NA -54.1 134.4 -54.2 134    15.28286   14.05575   6.00014    4.93028   -14.46284  800.8028   814.67584   967   967        36        39          NA          NA          NA         206          NA          NA          NA          NA         154         194          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA   971   969  158   96   NA   NA     97    108    3    3 -184 -222   -187   -308     NA     NA
V9.1    GFSO   GFSO   NA   ML1251072014 ML    125107  -79        20141214_000000 180000 20141214_180000 NA        NA         TCMPR         9     4    NA         NA       NA -56.1 136.5 -56.1 136.1  13.38568   13.38568   0          7.14655   -11.31541  854.66962  861.70868   966   966        27        33          NA          NA         219         219          NA          NA          NA          NA         184          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA          NA   970   968  146  102   NA   NA     91    110    3    3 -168 -181   -166   -294     NA     NA
""",
    'stat_data/test_20190101.stat': """\
VERSION MODEL      DESC  FCST_LEAD FCST_VALID_BEG  FCST_VALID_END  OBS_LEAD OBS_VALID_BEG   OBS_VALID_END   FCST_VAR FCST_UNITS FCST_LEV OBS_VAR OBS_UNITS OBS_LEV OBTYPE         VX_MASK INTERP_MTHD INTERP_PNTS FCST_THRESH OBS_THRESH COV_THRESH ALPHA LINE_TYPE
V8.1    MODEL_TEST NA    720000    20190101_000000 20190101_000000 000000   20190101_000000 20190101_000000 HGT      gpm        P1000    HGT     gpm       P1000   MODEL_TEST_ANL G002    NEAREST     1           NA          NA         NA         NA    SL1L2     10512 98.71598 98.88063 19483.13889 19544.05732 19702.95244 11.18221
""",
}

# files compressed with the format named by their extension
# that each decompress to an empty file
COMPRESSED_FILES = (
    'obs/20180201_0045.gz',
    'zip/testfile.txt.gz',
    'zip/testfile2.txt.bz2',
    'zip/testfile3.txt.zip',
)
