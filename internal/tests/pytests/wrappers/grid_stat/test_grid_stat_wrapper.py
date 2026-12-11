#!/usr/bin/env python3

import pytest

import os

from metplus.wrappers.grid_stat_wrapper import GridStatWrapper
from internal.tests.pytests.conftest import stat_runtime_freq_test_params

fcst_dir = '/some/path/fcst'
obs_dir = '/some/path/obs'
fcst_name = 'APCP'
fcst_level = 'A03'
obs_name = 'APCP_03'
obs_level_no_quotes = '(*,*)'
obs_level = f'"{obs_level_no_quotes}"'
both_thresh = ' lt-0.5,gt-0.5 && lt0.5,gt0.5 '
fcst_fmt = f'field = [{{ name="{fcst_name}"; level="{fcst_level}"; cat_thresh=[{both_thresh}]; }}];'
obs_fmt = (f'field = [{{ name="{obs_name}"; '
           f'level="{obs_level_no_quotes}"; cat_thresh=[{both_thresh}]; }}];')
time_fmt = '%Y%m%d%H'
run_times = ['2005080700', '2005080712']

ugrid_config_file = '/some/path/UgridConfig_fake'


def set_minimum_config_settings(config):
    # set config variables to prevent command from running and bypass check
    # if input files actually exist
    config.set('config', 'DO_NOT_RUN_EXE', True)
    config.set('config', 'INPUT_MUST_EXIST', False)

    # set process and time config variables
    config.set('config', 'PROCESS_LIST', 'GridStat')
    config.set('config', 'LOOP_BY', 'INIT')
    config.set('config', 'INIT_TIME_FMT', time_fmt)
    config.set('config', 'INIT_BEG', run_times[0])
    config.set('config', 'INIT_END', run_times[-1])
    config.set('config', 'INIT_INCREMENT', '12H')
    config.set('config', 'LEAD_SEQ', '12H')
    config.set('config', 'GRID_STAT_CONFIG_FILE',
               '{PARM_BASE}/met_config/GridStatConfig_wrapped')
    config.set('config', 'FCST_GRID_STAT_INPUT_DIR', fcst_dir)
    config.set('config', 'OBS_GRID_STAT_INPUT_DIR', obs_dir)
    config.set('config', 'FCST_GRID_STAT_INPUT_TEMPLATE',
               '{init?fmt=%Y%m%d%H}/fcst_file_F{lead?fmt=%3H}')
    config.set('config', 'OBS_GRID_STAT_INPUT_TEMPLATE',
               '{valid?fmt=%Y%m%d%H}/obs_file')
    config.set('config', 'GRID_STAT_OUTPUT_DIR',
               '{OUTPUT_BASE}/GridStat/output')
    config.set('config', 'GRID_STAT_OUTPUT_TEMPLATE', '{valid?fmt=%Y%m%d%H}')

    config.set('config', 'FCST_VAR1_NAME', fcst_name)
    config.set('config', 'FCST_VAR1_LEVELS', fcst_level)
    config.set('config', 'OBS_VAR1_NAME', obs_name)
    config.set('config', 'OBS_VAR1_LEVELS', obs_level)
    config.set('config', 'BOTH_VAR1_THRESH', both_thresh)


@pytest.mark.parametrize(
    'once_per_field, missing, run, thresh, errors, allow_missing', stat_runtime_freq_test_params
)
@pytest.mark.wrapper_b
def test_grid_stat_missing_inputs(metplus_config, get_test_data_dir, run_all_and_check_missing,
                                  once_per_field, missing, run, thresh, errors,
                                  allow_missing):
    config = metplus_config
    set_minimum_config_settings(config)
    config.set('config', 'INPUT_MUST_EXIST', True)
    config.set('config', 'GRID_STAT_ALLOW_MISSING_INPUTS', allow_missing)
    config.set('config', 'GRID_STAT_INPUT_THRESH', thresh)
    config.set('config', 'INIT_BEG', '2017051001')
    config.set('config', 'INIT_END', '2017051003')
    config.set('config', 'INIT_INCREMENT', '2H')
    config.set('config', 'LEAD_SEQ', '1,2,3,6,9,12')
    config.set('config', 'FCST_GRID_STAT_INPUT_DIR', get_test_data_dir('fcst'))
    config.set('config', 'OBS_GRID_STAT_INPUT_DIR', get_test_data_dir('obs'))
    config.set('config', 'FCST_GRID_STAT_INPUT_TEMPLATE',
               '{init?fmt=%Y%m%d}/{init?fmt=%Y%m%d_i%H}_f{lead?fmt=%3H}_HRRRTLE_PHPT.grb2')
    config.set('config', 'OBS_GRID_STAT_INPUT_TEMPLATE',
               '{valid?fmt=%Y%m%d}/qpe_{valid?fmt=%Y%m%d%H}_A06.nc')
    # add 2nd set of fields to test ONCE_PER_FIELD
    config.set('config', 'FCST_VAR2_NAME', fcst_name)
    config.set('config', 'FCST_VAR2_LEVELS', fcst_level)
    config.set('config', 'OBS_VAR2_NAME', obs_name)
    config.set('config', 'OBS_VAR2_LEVELS', obs_level)
    config.set('config', 'GRID_STAT_ONCE_PER_FIELD', once_per_field)

    wrapper = GridStatWrapper(config)
    run_all_and_check_missing(wrapper, missing, run, errors)


@pytest.mark.parametrize(
    'config_overrides, expected_values', [
        # 0 generic FCST is prob
        ({'FCST_IS_PROB': True},
         {'FCST_IS_PROB': True, 'OBS_IS_PROB': False}),
        # 1 generic OBS is prob
        ({'OBS_IS_PROB': True},
         {'FCST_IS_PROB': False, 'OBS_IS_PROB': True}),
        # 2 generic FCST and OBS is prob
        ({'FCST_IS_PROB': True, 'OBS_IS_PROB': True},
         {'FCST_IS_PROB': True, 'OBS_IS_PROB': True}),
        # 3 generic FCST true, wrapper FCST false
        ({'FCST_IS_PROB': True, 'FCST_GRID_STAT_IS_PROB': False},
         {'FCST_IS_PROB': False, 'OBS_IS_PROB': False}),
        # 4 generic OBS true, wrapper OBS false
        ({'OBS_IS_PROB': True, 'OBS_GRID_STAT_IS_PROB': False},
         {'FCST_IS_PROB': False, 'OBS_IS_PROB': False}),
        # 5 generic FCST unset, wrapper FCST true
        ({'FCST_GRID_STAT_IS_PROB': True},
         {'FCST_IS_PROB': True, 'OBS_IS_PROB': False}),
        # 6 generic OBS unset, wrapper OBS true
        ({'OBS_GRID_STAT_IS_PROB': True},
         {'FCST_IS_PROB': False, 'OBS_IS_PROB': True}),
        # 7 generic FCST false, wrapper FCST true
        ({'FCST_IS_PROB': False, 'FCST_GRID_STAT_IS_PROB': True},
         {'FCST_IS_PROB': True, 'OBS_IS_PROB': False}),
        # 8 generic FCST true, wrapper FCST false
        ({'FCST_IS_PROB': True, 'FCST_GRID_STAT_IS_PROB': False},
         {'FCST_IS_PROB': False, 'OBS_IS_PROB': False}),
    ]
)
@pytest.mark.wrapper_b
def test_grid_stat_is_prob(metplus_config, config_overrides, expected_values):
    config = metplus_config

    set_minimum_config_settings(config)

    # set config variable overrides
    for key, value in config_overrides.items():
        config.set('config', key, value)

    wrapper = GridStatWrapper(config)
    assert wrapper.is_ok
    for key, expected_value in expected_values.items():
        assert expected_value == wrapper.c_dict[key]


@pytest.mark.parametrize(
    'config_overrides, env_var_values', [
        ({'MODEL': 'my_model'},
         {'METPLUS_MODEL': 'model = "my_model";'}),

        ({'GRID_STAT_DESC': 'my_desc'},
         {'METPLUS_DESC': 'desc = "my_desc";'}),

        ({'DESC': 'my_desc'},
         {'METPLUS_DESC': 'desc = "my_desc";'}),

        ({'OBTYPE': 'my_obtype'},
         {'METPLUS_OBTYPE': 'obtype = "my_obtype";'}),

        ({'GRID_STAT_REGRID_TO_GRID': 'FCST',
          },
         {'METPLUS_REGRID_DICT': 'regrid = {to_grid = FCST;}'}),

        ({'GRID_STAT_REGRID_METHOD': 'NEAREST',
          },
         {'METPLUS_REGRID_DICT': 'regrid = {method = NEAREST;}'}),

        ({'GRID_STAT_REGRID_WIDTH': '1',
          },
         {'METPLUS_REGRID_DICT': 'regrid = {width = 1;}'}),

        ({'GRID_STAT_REGRID_VLD_THRESH': '0.5',
          },
         {'METPLUS_REGRID_DICT': 'regrid = {vld_thresh = 0.5;}'}),

        ({'GRID_STAT_REGRID_SHAPE': 'SQUARE',
          },
         {'METPLUS_REGRID_DICT': 'regrid = {shape = SQUARE;}'}),

        ({'GRID_STAT_REGRID_CONVERT': '2*x', },
         {'METPLUS_REGRID_DICT': 'regrid = {convert(x) = 2*x;}'}),

        ({'GRID_STAT_REGRID_CENSOR_THRESH': '>12000,<5000', },
         {'METPLUS_REGRID_DICT': 'regrid = {censor_thresh = [>12000, <5000];}'}),

        ({'GRID_STAT_REGRID_CENSOR_VAL': '12000,5000', },
         {'METPLUS_REGRID_DICT': 'regrid = {censor_val = [12000, 5000];}'}),

        ({'GRID_STAT_REGRID_TO_GRID': 'FCST',
          'GRID_STAT_REGRID_METHOD': 'NEAREST',
          'GRID_STAT_REGRID_WIDTH': '1',
          'GRID_STAT_REGRID_VLD_THRESH': '0.5',
          'GRID_STAT_REGRID_SHAPE': 'SQUARE',
          'GRID_STAT_REGRID_CONVERT': '2*x',
          'GRID_STAT_REGRID_CENSOR_THRESH': '>12000,<5000',
          'GRID_STAT_REGRID_CENSOR_VAL': '12000,5000',
          },
         {'METPLUS_REGRID_DICT': ('regrid = {to_grid = FCST;method = NEAREST;'
                                  'width = 1;vld_thresh = 0.5;shape = SQUARE;'
                                  'convert(x) = 2*x;'
                                  'censor_thresh = [>12000, <5000];'
                                  'censor_val = [12000, 5000];}'
                                  )}),

        ({'GRID_STAT_CLIMO_MEAN_INPUT_TEMPLATE':
              '/some/path/climo/filename.nc',
          },
         {'METPLUS_CLIMO_MEAN_DICT':
              'climo_mean = {file_name = ["/some/path/climo/filename.nc"];}'}),
        ({'GRID_STAT_CLIMO_STDEV_INPUT_TEMPLATE':
              '/some/path/climo/stdfile.nc',
          },
         {'METPLUS_CLIMO_STDEV_DICT':
              'climo_stdev = {file_name = ["/some/path/climo/stdfile.nc"];}'}),
        # mask grid and poly (old config var)
        ({'GRID_STAT_MASK_GRID': 'FULL',
          'GRID_STAT_VERIFICATION_MASK_TEMPLATE': 'one, two',
          },
         {'METPLUS_MASK_DICT':
              'mask = {grid = ["FULL"];poly = ["one", "two"];}',
          }),
        # mask grid and poly (new config var)
        ({'GRID_STAT_MASK_GRID': 'FULL',
          'GRID_STAT_MASK_POLY': 'one, two',
          },
         {'METPLUS_MASK_DICT':
              'mask = {grid = ["FULL"];poly = ["one", "two"];}',
          }),
        # mask grid value
        ({'GRID_STAT_MASK_GRID': 'FULL',
          },
         {'METPLUS_MASK_DICT':
              'mask = {grid = ["FULL"];}',
          }),
        # mask grid empty string (should create empty list)
        ({'GRID_STAT_MASK_GRID': '',
          },
         {'METPLUS_MASK_DICT':
              'mask = {grid = [];}',
          }),
        # mask poly (old config var)
        ({'GRID_STAT_VERIFICATION_MASK_TEMPLATE': 'one, two',
          },
         {'METPLUS_MASK_DICT':
              'mask = {poly = ["one", "two"];}',
          }),
        # mask poly (new config var)
        ({'GRID_STAT_MASK_POLY': 'one, two',
          },
         {'METPLUS_MASK_DICT':
              'mask = {poly = ["one", "two"];}',
          }),

        ({'GRID_STAT_NEIGHBORHOOD_COV_THRESH': '>=0.5'},
         {'METPLUS_NBRHD_COV_THRESH': 'cov_thresh = [>=0.5];'}),

        ({'GRID_STAT_NEIGHBORHOOD_WIDTH': '1,2'},
         {'METPLUS_NBRHD_WIDTH': 'width = [1, 2];'}),

        ({'GRID_STAT_NEIGHBORHOOD_SHAPE': 'CIRCLE'},
         {'METPLUS_NBRHD_SHAPE': 'shape = CIRCLE;'}),

        ({'GRID_STAT_OUTPUT_PREFIX': 'my_output_prefix'},
         {'METPLUS_OUTPUT_PREFIX': 'output_prefix = "my_output_prefix";'}),

        ({'GRID_STAT_OUTPUT_FLAG_FHO': 'STAT', },
         {'METPLUS_OUTPUT_FLAG_DICT': 'output_flag = {fho = STAT;}'}),

        ({'GRID_STAT_OUTPUT_FLAG_CTC': 'STAT', },
         {'METPLUS_OUTPUT_FLAG_DICT': 'output_flag = {ctc = STAT;}'}),

        ({'GRID_STAT_OUTPUT_FLAG_CTS': 'STAT', },
         {'METPLUS_OUTPUT_FLAG_DICT': 'output_flag = {cts = STAT;}'}),

        ({'GRID_STAT_OUTPUT_FLAG_MCTC': 'STAT', },
         {'METPLUS_OUTPUT_FLAG_DICT': 'output_flag = {mctc = STAT;}'}),

        ({'GRID_STAT_OUTPUT_FLAG_MCTS': 'STAT', },
         {'METPLUS_OUTPUT_FLAG_DICT': 'output_flag = {mcts = STAT;}'}),

        ({'GRID_STAT_OUTPUT_FLAG_CNT': 'STAT', },
         {'METPLUS_OUTPUT_FLAG_DICT': 'output_flag = {cnt = STAT;}'}),

        ({'GRID_STAT_OUTPUT_FLAG_SL1L2': 'STAT', },
         {'METPLUS_OUTPUT_FLAG_DICT': 'output_flag = {sl1l2 = STAT;}'}),

        ({'GRID_STAT_OUTPUT_FLAG_SAL1L2': 'STAT', },
         {'METPLUS_OUTPUT_FLAG_DICT': 'output_flag = {sal1l2 = STAT;}'}),

        ({'GRID_STAT_OUTPUT_FLAG_VL1L2': 'STAT', },
         {'METPLUS_OUTPUT_FLAG_DICT': 'output_flag = {vl1l2 = STAT;}'}),

        ({'GRID_STAT_OUTPUT_FLAG_VAL1L2': 'STAT', },
         {'METPLUS_OUTPUT_FLAG_DICT': 'output_flag = {val1l2 = STAT;}'}),

        ({'GRID_STAT_OUTPUT_FLAG_VCNT': 'STAT', },
         {'METPLUS_OUTPUT_FLAG_DICT': 'output_flag = {vcnt = STAT;}'}),

        ({'GRID_STAT_OUTPUT_FLAG_PCT': 'STAT', },
         {'METPLUS_OUTPUT_FLAG_DICT': 'output_flag = {pct = STAT;}'}),

        ({'GRID_STAT_OUTPUT_FLAG_PSTD': 'STAT', },
         {'METPLUS_OUTPUT_FLAG_DICT': 'output_flag = {pstd = STAT;}'}),

        ({'GRID_STAT_OUTPUT_FLAG_PJC': 'STAT', },
         {'METPLUS_OUTPUT_FLAG_DICT': 'output_flag = {pjc = STAT;}'}),

        ({'GRID_STAT_OUTPUT_FLAG_PRC': 'STAT', },
         {'METPLUS_OUTPUT_FLAG_DICT': 'output_flag = {prc = STAT;}'}),

        ({'GRID_STAT_OUTPUT_FLAG_ECLV': 'STAT', },
         {'METPLUS_OUTPUT_FLAG_DICT': 'output_flag = {eclv = STAT;}'}),

        ({'GRID_STAT_OUTPUT_FLAG_NBRCTC': 'STAT', },
         {'METPLUS_OUTPUT_FLAG_DICT': 'output_flag = {nbrctc = STAT;}'}),

        ({'GRID_STAT_OUTPUT_FLAG_NBRCTS': 'STAT', },
         {'METPLUS_OUTPUT_FLAG_DICT': 'output_flag = {nbrcts = STAT;}'}),

        ({'GRID_STAT_OUTPUT_FLAG_NBRCNT': 'STAT', },
         {'METPLUS_OUTPUT_FLAG_DICT': 'output_flag = {nbrcnt = STAT;}'}),

        ({'GRID_STAT_OUTPUT_FLAG_GRAD': 'STAT', },
         {'METPLUS_OUTPUT_FLAG_DICT': 'output_flag = {grad = STAT;}'}),

        ({'GRID_STAT_OUTPUT_FLAG_DMAP': 'STAT', },
         {'METPLUS_OUTPUT_FLAG_DICT': 'output_flag = {dmap = STAT;}'}),

        ({'GRID_STAT_OUTPUT_FLAG_SEEPS': 'STAT', },
         {'METPLUS_OUTPUT_FLAG_DICT': 'output_flag = {seeps = STAT;}'}),

        ({
             'GRID_STAT_OUTPUT_FLAG_FHO': 'STAT',
             'GRID_STAT_OUTPUT_FLAG_CTC': 'STAT',
             'GRID_STAT_OUTPUT_FLAG_CTS': 'STAT',
             'GRID_STAT_OUTPUT_FLAG_MCTC': 'STAT',
             'GRID_STAT_OUTPUT_FLAG_MCTS': 'STAT',
             'GRID_STAT_OUTPUT_FLAG_CNT': 'STAT',
             'GRID_STAT_OUTPUT_FLAG_SL1L2': 'STAT',
             'GRID_STAT_OUTPUT_FLAG_SAL1L2': 'STAT',
             'GRID_STAT_OUTPUT_FLAG_VL1L2': 'STAT',
             'GRID_STAT_OUTPUT_FLAG_VAL1L2': 'STAT',
             'GRID_STAT_OUTPUT_FLAG_VCNT': 'STAT',
             'GRID_STAT_OUTPUT_FLAG_PCT': 'STAT',
             'GRID_STAT_OUTPUT_FLAG_PSTD': 'STAT',
             'GRID_STAT_OUTPUT_FLAG_PJC': 'STAT',
             'GRID_STAT_OUTPUT_FLAG_PRC': 'STAT',
             'GRID_STAT_OUTPUT_FLAG_ECLV': 'STAT',
             'GRID_STAT_OUTPUT_FLAG_NBRCTC': 'STAT',
             'GRID_STAT_OUTPUT_FLAG_NBRCTS': 'STAT',
             'GRID_STAT_OUTPUT_FLAG_NBRCNT': 'STAT',
             'GRID_STAT_OUTPUT_FLAG_GRAD': 'STAT',
             'GRID_STAT_OUTPUT_FLAG_DMAP': 'STAT',
             'GRID_STAT_OUTPUT_FLAG_SEEPS': 'STAT',
         },
         {
             'METPLUS_OUTPUT_FLAG_DICT': (
                     'output_flag = {fho = STAT;ctc = STAT;cts = STAT;'
                     'mctc = STAT;mcts = STAT;cnt = STAT;sl1l2 = STAT;'
                     'sal1l2 = STAT;vl1l2 = STAT;val1l2 = STAT;'
                     'vcnt = STAT;pct = STAT;pstd = STAT;pjc = STAT;'
                     'prc = STAT;eclv = STAT;nbrctc = STAT;nbrcts = STAT;'
                     'nbrcnt = STAT;grad = STAT;dmap = STAT;seeps = STAT;}')}),

        ({'GRID_STAT_NC_PAIRS_FLAG_LATLON': 'TRUE', },
         {'METPLUS_NC_PAIRS_FLAG_DICT': 'nc_pairs_flag = {latlon = TRUE;}'}),

        ({'GRID_STAT_NC_PAIRS_FLAG_RAW': 'TRUE', },
         {'METPLUS_NC_PAIRS_FLAG_DICT': 'nc_pairs_flag = {raw = TRUE;}'}),

        ({'GRID_STAT_NC_PAIRS_FLAG_DIFF': 'TRUE', },
         {'METPLUS_NC_PAIRS_FLAG_DICT': 'nc_pairs_flag = {diff = TRUE;}'}),

        ({'GRID_STAT_NC_PAIRS_FLAG_CLIMO': 'TRUE', },
         {'METPLUS_NC_PAIRS_FLAG_DICT': 'nc_pairs_flag = {climo = TRUE;}'}),

        ({'GRID_STAT_NC_PAIRS_FLAG_CLIMO_CDP': 'TRUE', },
         {
             'METPLUS_NC_PAIRS_FLAG_DICT': 'nc_pairs_flag = {climo_cdp = TRUE;}'}),

        ({'GRID_STAT_NC_PAIRS_FLAG_WEIGHT': 'TRUE', },
         {'METPLUS_NC_PAIRS_FLAG_DICT': 'nc_pairs_flag = {weight = TRUE;}'}),

        ({'GRID_STAT_NC_PAIRS_FLAG_NBRHD': 'TRUE', },
         {'METPLUS_NC_PAIRS_FLAG_DICT': 'nc_pairs_flag = {nbrhd = TRUE;}'}),

        ({'GRID_STAT_NC_PAIRS_FLAG_FOURIER': 'TRUE', },
         {'METPLUS_NC_PAIRS_FLAG_DICT': 'nc_pairs_flag = {fourier = TRUE;}'}),

        ({'GRID_STAT_NC_PAIRS_FLAG_GRADIENT': 'TRUE', },
         {
             'METPLUS_NC_PAIRS_FLAG_DICT': 'nc_pairs_flag = {gradient = TRUE;}'}),

        ({'GRID_STAT_NC_PAIRS_FLAG_DISTANCE_MAP': 'TRUE', },
         {
             'METPLUS_NC_PAIRS_FLAG_DICT': 'nc_pairs_flag = {distance_map = TRUE;}'}),

        ({'GRID_STAT_NC_PAIRS_FLAG_APPLY_MASK': 'TRUE', },
         {
             'METPLUS_NC_PAIRS_FLAG_DICT': 'nc_pairs_flag = {apply_mask = TRUE;}'}),

        ({'GRID_STAT_NC_PAIRS_FLAG_SEEPS': 'TRUE', },
         {'METPLUS_NC_PAIRS_FLAG_DICT': 'nc_pairs_flag = {seeps = TRUE;}'}),

        ({
             'GRID_STAT_NC_PAIRS_FLAG_LATLON': 'TRUE',
             'GRID_STAT_NC_PAIRS_FLAG_RAW': 'TRUE',
             'GRID_STAT_NC_PAIRS_FLAG_DIFF': 'TRUE',
             'GRID_STAT_NC_PAIRS_FLAG_CLIMO': 'TRUE',
             'GRID_STAT_NC_PAIRS_FLAG_CLIMO_CDP': 'TRUE',
             'GRID_STAT_NC_PAIRS_FLAG_WEIGHT': 'TRUE',
             'GRID_STAT_NC_PAIRS_FLAG_NBRHD': 'TRUE',
             'GRID_STAT_NC_PAIRS_FLAG_FOURIER': 'TRUE',
             'GRID_STAT_NC_PAIRS_FLAG_GRADIENT': 'TRUE',
             'GRID_STAT_NC_PAIRS_FLAG_DISTANCE_MAP': 'TRUE',
             'GRID_STAT_NC_PAIRS_FLAG_APPLY_MASK': 'TRUE',
             'GRID_STAT_NC_PAIRS_FLAG_SEEPS': 'TRUE',
         },
         {'METPLUS_NC_PAIRS_FLAG_DICT': (
                 'nc_pairs_flag = {latlon = TRUE;raw = TRUE;diff = TRUE;'
                 'climo = TRUE;climo_cdp = TRUE;weight = TRUE;nbrhd = TRUE;'
                 'fourier = TRUE;gradient = TRUE;distance_map = TRUE;'
                 'apply_mask = TRUE;seeps = TRUE;}'
         )}),

        ({'GRID_STAT_CLIMO_CDF_CDF_BINS': '1', },
         {'METPLUS_CLIMO_CDF_DICT': 'climo_cdf = {cdf_bins = 1.0;}'}),

        ({'GRID_STAT_CLIMO_CDF_CENTER_BINS': 'True', },
         {'METPLUS_CLIMO_CDF_DICT': 'climo_cdf = {center_bins = TRUE;}'}),

        ({'GRID_STAT_CLIMO_CDF_WRITE_BINS': 'False', },
         {'METPLUS_CLIMO_CDF_DICT': 'climo_cdf = {write_bins = FALSE;}'}),

        ({'GRID_STAT_CLIMO_CDF_DIRECT_PROB': 'False', },
         {'METPLUS_CLIMO_CDF_DICT': 'climo_cdf = {direct_prob = FALSE;}'}),

        ({
             'GRID_STAT_CLIMO_CDF_CDF_BINS': '1',
             'GRID_STAT_CLIMO_CDF_CENTER_BINS': 'True',
             'GRID_STAT_CLIMO_CDF_WRITE_BINS': 'False',
             'GRID_STAT_CLIMO_CDF_DIRECT_PROB': 'False',
         },
         {
             'METPLUS_CLIMO_CDF_DICT': 'climo_cdf = {cdf_bins = 1.0;center_bins = TRUE;write_bins = FALSE;direct_prob = FALSE;}'}),

        ({'GRID_STAT_INTERP_FIELD': 'NONE', },
         {'METPLUS_INTERP_DICT': 'interp = {field = NONE;}'}),

        ({'GRID_STAT_INTERP_VLD_THRESH': '0.8', },
         {'METPLUS_INTERP_DICT': 'interp = {vld_thresh = 0.8;}'}),

        ({'GRID_STAT_INTERP_SHAPE': 'CIRCLE', },
         {'METPLUS_INTERP_DICT': 'interp = {shape = CIRCLE;}'}),

        ({'GRID_STAT_INTERP_TYPE_METHOD': 'BILIN', },
         {'METPLUS_INTERP_DICT': 'interp = {type = {method = [BILIN];}}'}),

        ({'GRID_STAT_INTERP_TYPE_WIDTH': '2', },
         {'METPLUS_INTERP_DICT': 'interp = {type = {width = [2];}}'}),
        # multiple interp type methods
        ({'GRID_STAT_INTERP_TYPE_METHOD': 'BILIN, NEAREST', },
         {'METPLUS_INTERP_DICT': 'interp = {type = {method = [BILIN, NEAREST];}}'}),
        # multiple interp type methods
        ({'GRID_STAT_INTERP_TYPE_WIDTH': '2,3', },
         {'METPLUS_INTERP_DICT': 'interp = {type = {width = [2, 3];}}'}),

        ({
             'GRID_STAT_INTERP_FIELD': 'NONE',
             'GRID_STAT_INTERP_VLD_THRESH': '0.8',
             'GRID_STAT_INTERP_SHAPE': 'CIRCLE',
             'GRID_STAT_INTERP_TYPE_METHOD': 'BILIN',
             'GRID_STAT_INTERP_TYPE_WIDTH': '2',
         },
         {'METPLUS_INTERP_DICT': ('interp = {vld_thresh = 0.8;'
                                  'shape = CIRCLE;'
                                  'type = {method = [BILIN];width = [2];}'
                                  'field = NONE;}')}),

        ({'GRID_STAT_CLIMO_MEAN_FILE_NAME': '/some/climo_mean/file.txt', },
         {'METPLUS_CLIMO_MEAN_DICT': ('climo_mean = {file_name = '
                                      '["/some/climo_mean/file.txt"];}')}),

        ({'GRID_STAT_CLIMO_MEAN_FIELD': '{name="UGRD"; level=["P850","P500","P250"];}', },
         {'METPLUS_CLIMO_MEAN_DICT': 'climo_mean = {field = [{name="UGRD"; level=["P850","P500","P250"];}];}'}),

        ({'GRID_STAT_CLIMO_MEAN_FIELD': '{name="CLM_NAME"; level="(0,0,*,*)";}', },
         {'METPLUS_CLIMO_MEAN_DICT': 'climo_mean = {field = [{name="CLM_NAME"; level="(0,0,*,*)";}];}'}),
        # ignore USE_FCST because FIELD is set
        ({'GRID_STAT_CLIMO_MEAN_FIELD': '{name="CLM_NAME"; level="(0,0,*,*)";}',
          'GRID_STAT_CLIMO_MEAN_USE_FCST': 'TRUE'},
         {'METPLUS_CLIMO_MEAN_DICT': 'climo_mean = {field = [{name="CLM_NAME"; level="(0,0,*,*)";}];}'}),
        # ignore USE_OBS because FIELD is set
        ({'GRID_STAT_CLIMO_MEAN_FIELD': '{name="CLM_NAME"; level="(0,0,*,*)";}',
          'GRID_STAT_CLIMO_MEAN_USE_OBS': 'TRUE'},
        {'METPLUS_CLIMO_MEAN_DICT': 'climo_mean = {field = [{name="CLM_NAME"; level="(0,0,*,*)";}];}'}),
        # use fcst no other climo_mean
        ({'GRID_STAT_CLIMO_MEAN_USE_FCST': 'TRUE'},
        {'METPLUS_CLIMO_MEAN_DICT': 'climo_mean = fcst;'}),
        # use obs no other climo_mean
        ({'GRID_STAT_CLIMO_MEAN_USE_OBS': 'TRUE'},
         {'METPLUS_CLIMO_MEAN_DICT': 'climo_mean = obs;'}),
        # use fcst with other climo_mean
        ({'GRID_STAT_CLIMO_MEAN_REGRID_METHOD': 'NEAREST',
          'GRID_STAT_CLIMO_MEAN_USE_FCST': 'TRUE'},
         {'METPLUS_CLIMO_MEAN_DICT': 'climo_mean = {regrid = {method = NEAREST;}}climo_mean = fcst;'}),
        # use obs with other climo_mean
        ({'GRID_STAT_CLIMO_MEAN_REGRID_METHOD': 'NEAREST',
          'GRID_STAT_CLIMO_MEAN_USE_OBS': 'TRUE'},
         {'METPLUS_CLIMO_MEAN_DICT': 'climo_mean = {regrid = {method = NEAREST;}}climo_mean = obs;'}),

        ({'GRID_STAT_CLIMO_MEAN_REGRID_METHOD': 'NEAREST', },
         {'METPLUS_CLIMO_MEAN_DICT': 'climo_mean = {regrid = {method = NEAREST;}}'}),

        ({'GRID_STAT_CLIMO_MEAN_REGRID_WIDTH': '1', },
         {'METPLUS_CLIMO_MEAN_DICT': 'climo_mean = {regrid = {width = 1;}}'}),

        ({'GRID_STAT_CLIMO_MEAN_REGRID_VLD_THRESH': '0.5', },
         {
             'METPLUS_CLIMO_MEAN_DICT': 'climo_mean = {regrid = {vld_thresh = 0.5;}}'}),

        ({'GRID_STAT_CLIMO_MEAN_REGRID_SHAPE': 'SQUARE', },
         {'METPLUS_CLIMO_MEAN_DICT': 'climo_mean = {regrid = {shape = SQUARE;}}'}),

        ({'GRID_STAT_CLIMO_MEAN_TIME_INTERP_METHOD': 'NEAREST', },
         {
             'METPLUS_CLIMO_MEAN_DICT': 'climo_mean = {time_interp_method = NEAREST;}'}),

        ({'GRID_STAT_CLIMO_MEAN_DAY_INTERVAL': '30', },
         {'METPLUS_CLIMO_MEAN_DICT': 'climo_mean = {day_interval = 30;}'}),

        ({'GRID_STAT_CLIMO_MEAN_DAY_INTERVAL': 'NA', },
         {'METPLUS_CLIMO_MEAN_DICT': 'climo_mean = {day_interval = NA;}'}),

        ({'GRID_STAT_CLIMO_MEAN_HOUR_INTERVAL': '12', },
         {'METPLUS_CLIMO_MEAN_DICT': 'climo_mean = {hour_interval = 12;}'}),

        ({'GRID_STAT_CLIMO_MEAN_HOUR_INTERVAL': 'NA', },
         {'METPLUS_CLIMO_MEAN_DICT': 'climo_mean = {hour_interval = NA;}'}),

        ({
             'GRID_STAT_CLIMO_MEAN_FILE_NAME': '/some/climo_mean/file.txt',
             'GRID_STAT_CLIMO_MEAN_FIELD': '{name="CLM_NAME"; level="(0,0,*,*)";}',
             'GRID_STAT_CLIMO_MEAN_REGRID_METHOD': 'NEAREST',
             'GRID_STAT_CLIMO_MEAN_REGRID_WIDTH': '1',
             'GRID_STAT_CLIMO_MEAN_REGRID_VLD_THRESH': '0.5',
             'GRID_STAT_CLIMO_MEAN_REGRID_SHAPE': 'SQUARE',
             'GRID_STAT_CLIMO_MEAN_TIME_INTERP_METHOD': 'NEAREST',
             'GRID_STAT_CLIMO_MEAN_DAY_INTERVAL': '30',
             'GRID_STAT_CLIMO_MEAN_HOUR_INTERVAL': '12',
         },
         {'METPLUS_CLIMO_MEAN_DICT': ('climo_mean = {file_name = '
                                      '["/some/climo_mean/file.txt"];'
                                      'field = [{name="CLM_NAME"; level="(0,0,*,*)";}];'
                                      'regrid = {method = NEAREST;width = 1;'
                                      'vld_thresh = 0.5;shape = SQUARE;}'
                                      'time_interp_method = NEAREST;'
                                      'day_interval = 30;'
                                      'hour_interval = 12;}')}),

        # climo stdev
        ({'GRID_STAT_CLIMO_STDEV_FILE_NAME': '/some/climo_stdev/file.txt', },
         {'METPLUS_CLIMO_STDEV_DICT': ('climo_stdev = {file_name = '
                                      '["/some/climo_stdev/file.txt"];}')}),

        ({'GRID_STAT_CLIMO_STDEV_FIELD': '{name="CLM_NAME"; level="(0,0,*,*)";}', },
         {'METPLUS_CLIMO_STDEV_DICT': 'climo_stdev = {field = [{name="CLM_NAME"; level="(0,0,*,*)";}];}'}),

        ({'GRID_STAT_CLIMO_STDEV_REGRID_METHOD': 'NEAREST', },
         {
             'METPLUS_CLIMO_STDEV_DICT': 'climo_stdev = {regrid = {method = NEAREST;}}'}),

        ({'GRID_STAT_CLIMO_STDEV_REGRID_WIDTH': '1', },
         {'METPLUS_CLIMO_STDEV_DICT': 'climo_stdev = {regrid = {width = 1;}}'}),

        ({'GRID_STAT_CLIMO_STDEV_REGRID_VLD_THRESH': '0.5', },
         {
             'METPLUS_CLIMO_STDEV_DICT': 'climo_stdev = {regrid = {vld_thresh = 0.5;}}'}),

        ({'GRID_STAT_CLIMO_STDEV_REGRID_SHAPE': 'SQUARE', },
         {
             'METPLUS_CLIMO_STDEV_DICT': 'climo_stdev = {regrid = {shape = SQUARE;}}'}),

        ({'GRID_STAT_CLIMO_STDEV_TIME_INTERP_METHOD': 'NEAREST', },
         {
             'METPLUS_CLIMO_STDEV_DICT': 'climo_stdev = {time_interp_method = NEAREST;}'}),

        ({'GRID_STAT_CLIMO_STDEV_DAY_INTERVAL': '30', },
         {'METPLUS_CLIMO_STDEV_DICT': 'climo_stdev = {day_interval = 30;}'}),

        ({'GRID_STAT_CLIMO_STDEV_HOUR_INTERVAL': '12', },
         {'METPLUS_CLIMO_STDEV_DICT': 'climo_stdev = {hour_interval = 12;}'}),

        ({
             'GRID_STAT_CLIMO_STDEV_FILE_NAME': '/some/climo_stdev/file.txt',
             'GRID_STAT_CLIMO_STDEV_FIELD': '{name="CLM_NAME"; level="(0,0,*,*)";}',
             'GRID_STAT_CLIMO_STDEV_REGRID_METHOD': 'NEAREST',
             'GRID_STAT_CLIMO_STDEV_REGRID_WIDTH': '1',
             'GRID_STAT_CLIMO_STDEV_REGRID_VLD_THRESH': '0.5',
             'GRID_STAT_CLIMO_STDEV_REGRID_SHAPE': 'SQUARE',
             'GRID_STAT_CLIMO_STDEV_TIME_INTERP_METHOD': 'NEAREST',
             'GRID_STAT_CLIMO_STDEV_DAY_INTERVAL': '30',
             'GRID_STAT_CLIMO_STDEV_HOUR_INTERVAL': '12',
         },
         {'METPLUS_CLIMO_STDEV_DICT': ('climo_stdev = {file_name = '
                                      '["/some/climo_stdev/file.txt"];'
                                      'field = [{name="CLM_NAME"; level="(0,0,*,*)";}];'
                                      'regrid = {method = NEAREST;width = 1;'
                                      'vld_thresh = 0.5;shape = SQUARE;}'
                                      'time_interp_method = NEAREST;'
                                      'day_interval = 30;'
                                      'hour_interval = 12;}')}),
        # ignore USE_FCST because FIELD is set
        (
        {'GRID_STAT_CLIMO_STDEV_FIELD': '{name="CLM_NAME"; level="(0,0,*,*)";}',
         'GRID_STAT_CLIMO_STDEV_USE_FCST': 'TRUE'},
        {
            'METPLUS_CLIMO_STDEV_DICT': 'climo_stdev = {field = [{name="CLM_NAME"; level="(0,0,*,*)";}];}'}),
        # ignore USE_OBS because FIELD is set
        (
        {'GRID_STAT_CLIMO_STDEV_FIELD': '{name="CLM_NAME"; level="(0,0,*,*)";}',
         'GRID_STAT_CLIMO_STDEV_USE_OBS': 'TRUE'},
        {
            'METPLUS_CLIMO_STDEV_DICT': 'climo_stdev = {field = [{name="CLM_NAME"; level="(0,0,*,*)";}];}'}),
        # use fcst no other climo_stdev
        ({'GRID_STAT_CLIMO_STDEV_USE_FCST': 'TRUE'},
         {'METPLUS_CLIMO_STDEV_DICT': 'climo_stdev = fcst;'}),
        # use obs no other climo_stdev
        ({'GRID_STAT_CLIMO_STDEV_USE_OBS': 'TRUE'},
         {'METPLUS_CLIMO_STDEV_DICT': 'climo_stdev = obs;'}),
        # use fcst with other climo_stdev
        ({'GRID_STAT_CLIMO_STDEV_REGRID_METHOD': 'NEAREST',
          'GRID_STAT_CLIMO_STDEV_USE_FCST': 'TRUE'},
         {'METPLUS_CLIMO_STDEV_DICT': 'climo_stdev = {regrid = {method = NEAREST;}}climo_stdev = fcst;'}),
        # use obs with other climo_stdev
        ({'GRID_STAT_CLIMO_STDEV_REGRID_METHOD': 'NEAREST',
          'GRID_STAT_CLIMO_STDEV_USE_OBS': 'TRUE'},
         {'METPLUS_CLIMO_STDEV_DICT': 'climo_stdev = {regrid = {method = NEAREST;}}climo_stdev = obs;'}),

        ({'GRID_STAT_GRID_WEIGHT_FLAG': 'COS_LAT', },
         {'METPLUS_GRID_WEIGHT_FLAG': 'grid_weight_flag = COS_LAT;'}),

        ({'FCST_GRID_STAT_FILE_TYPE': 'NETCDF_NCCF', },
         {'METPLUS_FCST_FILE_TYPE': 'file_type = NETCDF_NCCF;'}),
        ({'OBS_GRID_STAT_FILE_TYPE': 'NETCDF_NCCF', },
         {'METPLUS_OBS_FILE_TYPE': 'file_type = NETCDF_NCCF;'}),
        ({'GRID_STAT_HSS_EC_VALUE': '0.5', },
         {'METPLUS_HSS_EC_VALUE': 'hss_ec_value = 0.5;'}),
        ({'GRID_STAT_DISTANCE_MAP_BADDELEY_P': '1', },
         {'METPLUS_DISTANCE_MAP_DICT': 'distance_map = {baddeley_p = 1;}'}),

        ({'GRID_STAT_DISTANCE_MAP_BADDELEY_MAX_DIST': '2.3', },
         {'METPLUS_DISTANCE_MAP_DICT': 'distance_map = {baddeley_max_dist = 2.3;}'}),

        ({'GRID_STAT_DISTANCE_MAP_FOM_ALPHA': '4.5', },
         {'METPLUS_DISTANCE_MAP_DICT': 'distance_map = {fom_alpha = 4.5;}'}),

        ({'GRID_STAT_DISTANCE_MAP_ZHU_WEIGHT': '0.5', },
         {'METPLUS_DISTANCE_MAP_DICT': 'distance_map = {zhu_weight = 0.5;}'}),

        ({'GRID_STAT_DISTANCE_MAP_BETA_VALUE_N': 'n * n / 3.0', },
         {'METPLUS_DISTANCE_MAP_DICT': 'distance_map = {beta_value(n) = n * n / 3.0;}'}),
        ({
             'GRID_STAT_DISTANCE_MAP_BADDELEY_P': '1',
             'GRID_STAT_DISTANCE_MAP_BADDELEY_MAX_DIST': '2.3',
             'GRID_STAT_DISTANCE_MAP_FOM_ALPHA': '4.5',
             'GRID_STAT_DISTANCE_MAP_ZHU_WEIGHT': '0.5',
             'GRID_STAT_DISTANCE_MAP_BETA_VALUE_N': 'n * n / 3.0',
         },
         {'METPLUS_DISTANCE_MAP_DICT': ('distance_map = {baddeley_p = 1;'
                                        'baddeley_max_dist = 2.3;'
                                        'fom_alpha = 4.5;zhu_weight = 0.5;'
                                        'beta_value(n) = n * n / 3.0;}')}),
        ({'GRID_STAT_FOURIER_WAVE_1D_BEG': '0,4,10', },
         {'METPLUS_FOURIER_DICT': 'fourier = {wave_1d_beg = [0, 4, 10];}'}),

        ({'GRID_STAT_FOURIER_WAVE_1D_END': '3,9,20', },
         {'METPLUS_FOURIER_DICT': 'fourier = {wave_1d_end = [3, 9, 20];}'}),

        ({'GRID_STAT_FOURIER_WAVE_1D_BEG': '0,4,10',
          'GRID_STAT_FOURIER_WAVE_1D_END': '3,9,20',},
         {'METPLUS_FOURIER_DICT': ('fourier = {wave_1d_beg = [0, 4, 10];'
                                   'wave_1d_end = [3, 9, 20];}')}),
        ({'GRID_STAT_CENSOR_THRESH': '>12000,<5000', },
         {'METPLUS_CENSOR_THRESH': 'censor_thresh = [>12000, <5000];'}),

        ({'GRID_STAT_CENSOR_VAL': '12000, 5000', },
         {'METPLUS_CENSOR_VAL': 'censor_val = [12000, 5000];'}),

        ({'GRID_STAT_SEEPS_P1_THRESH': 'ge0.1&&le0.85', },
         {'METPLUS_SEEPS_P1_THRESH': 'seeps_p1_thresh = ge0.1&&le0.85;'}),
        ({'GRID_STAT_CAT_THRESH': 'NA', },
         {'METPLUS_CAT_THRESH': 'cat_thresh = [NA];'}),
        ({'GRID_STAT_UGRID_DATASET': 'mpas', },
         {'METPLUS_UGRID_DATASET': 'ugrid_dataset = "mpas";'}),
        ({'GRID_STAT_UGRID_MAX_DISTANCE_KM': '30', },
         {'METPLUS_UGRID_MAX_DISTANCE_KM': 'ugrid_max_distance_km = 30;'}),
        ({'GRID_STAT_UGRID_COORDINATES_FILE': '/met/test/input/ugrid_data/mpas/static.40962_reduced.nc', },
         {'METPLUS_UGRID_COORDINATES_FILE': 'ugrid_coordinates_file = "/met/test/input/ugrid_data/mpas/static.40962_reduced.nc";'}),
        ({'GRID_STAT_UGRID_CONFIG_FILE': ugrid_config_file, }, {}),

        ({'GRID_STAT_TIME_OFFSET_WARN': 3},
         {'METPLUS_TIME_OFFSET_WARN': 'time_offset_warn = 3;'}),
        ({'TIME_OFFSET_WARN': 2},
         {'METPLUS_TIME_OFFSET_WARN': 'time_offset_warn = 2;'}),
        ({'TIME_OFFSET_WARN': 2, 'GRID_STAT_TIME_OFFSET_WARN': 4},
         {'METPLUS_TIME_OFFSET_WARN': 'time_offset_warn = 4;'}),
        # legacy config variable name
        ({'GRID_STAT_TIME_OFFSET_WARNING': 3},
         {'METPLUS_TIME_OFFSET_WARN': 'time_offset_warn = 3;'}),
        ({'TIME_OFFSET_WARNING': 2},
         {'METPLUS_TIME_OFFSET_WARN': 'time_offset_warn = 2;'}),
        ({'TIME_OFFSET_WARNING': 2, 'GRID_STAT_TIME_OFFSET_WARN': 4},
         {'METPLUS_TIME_OFFSET_WARN': 'time_offset_warn = 4;'}),
        # fcst climo_mean
        ({'GRID_STAT_FCST_CLIMO_MEAN_FILE_NAME': '/some/climo_mean/file.txt', },
         {'METPLUS_FCST_CLIMO_MEAN_DICT': 'climo_mean = {file_name = ["/some/climo_mean/file.txt"];}'}),
        ({'GRID_STAT_FCST_CLIMO_MEAN_FIELD': '{name="UGRD"; level=["P850","P500","P250"];}', },
         {'METPLUS_FCST_CLIMO_MEAN_DICT': 'climo_mean = {field = [{name="UGRD"; level=["P850","P500","P250"];}];}'}),
        ({'GRID_STAT_FCST_CLIMO_MEAN_VAR1_NAME': 'UGRD', 'GRID_STAT_FCST_CLIMO_MEAN_VAR1_LEVELS':'P850,P500,P250', },
         {'METPLUS_FCST_CLIMO_MEAN_DICT': 'climo_mean = {field = [{ name="UGRD"; level="P850"; }, { name="UGRD"; level="P500"; }, { name="UGRD"; level="P250"; }];}'}),
        ({'GRID_STAT_FCST_CLIMO_MEAN_VAR1_NAME': 'UGRD', 'GRID_STAT_FCST_CLIMO_MEAN_VAR1_LEVELS': 'P850',
          'GRID_STAT_FCST_CLIMO_MEAN_VAR2_NAME': 'VGRD', 'GRID_STAT_FCST_CLIMO_MEAN_VAR2_LEVELS': 'P500',},
        {'METPLUS_FCST_CLIMO_MEAN_DICT': 'climo_mean = {field = [{ name="UGRD"; level="P850"; }, { name="VGRD"; level="P500"; }];}'}),
        ({'GRID_STAT_FCST_CLIMO_MEAN_REGRID_METHOD': 'NEAREST', },
         {'METPLUS_FCST_CLIMO_MEAN_DICT': 'climo_mean = {regrid = {method = NEAREST;}}'}),
        ({'GRID_STAT_FCST_CLIMO_MEAN_REGRID_WIDTH': '1', },
         {'METPLUS_FCST_CLIMO_MEAN_DICT': 'climo_mean = {regrid = {width = 1;}}'}),
        ({'GRID_STAT_FCST_CLIMO_MEAN_REGRID_VLD_THRESH': '0.5', },
         {'METPLUS_FCST_CLIMO_MEAN_DICT': 'climo_mean = {regrid = {vld_thresh = 0.5;}}'}),
        ({'GRID_STAT_FCST_CLIMO_MEAN_REGRID_SHAPE': 'SQUARE', },
         {'METPLUS_FCST_CLIMO_MEAN_DICT': 'climo_mean = {regrid = {shape = SQUARE;}}'}),
        ({'GRID_STAT_FCST_CLIMO_MEAN_TIME_INTERP_METHOD': 'NEAREST', },
         {'METPLUS_FCST_CLIMO_MEAN_DICT': 'climo_mean = {time_interp_method = NEAREST;}'}),
        ({'GRID_STAT_FCST_CLIMO_MEAN_DAY_INTERVAL': '30', },
         {'METPLUS_FCST_CLIMO_MEAN_DICT': 'climo_mean = {day_interval = 30;}'}),
        ({'GRID_STAT_FCST_CLIMO_MEAN_DAY_INTERVAL': 'NA', },
         {'METPLUS_FCST_CLIMO_MEAN_DICT': 'climo_mean = {day_interval = NA;}'}),
        ({'GRID_STAT_FCST_CLIMO_MEAN_HOUR_INTERVAL': '12', },
         {'METPLUS_FCST_CLIMO_MEAN_DICT': 'climo_mean = {hour_interval = 12;}'}),
        ({'GRID_STAT_FCST_CLIMO_MEAN_HOUR_INTERVAL': 'NA', },
         {'METPLUS_FCST_CLIMO_MEAN_DICT': 'climo_mean = {hour_interval = NA;}'}),
        ({'GRID_STAT_FCST_CLIMO_MEAN_FILE_NAME': '/some/climo_mean/file.txt',
          'GRID_STAT_FCST_CLIMO_MEAN_FIELD': '{name="CLM_NAME"; level="(0,0,*,*)";}',
          'GRID_STAT_FCST_CLIMO_MEAN_REGRID_METHOD': 'NEAREST',
          'GRID_STAT_FCST_CLIMO_MEAN_REGRID_WIDTH': '1',
          'GRID_STAT_FCST_CLIMO_MEAN_REGRID_VLD_THRESH': '0.5',
          'GRID_STAT_FCST_CLIMO_MEAN_REGRID_SHAPE': 'SQUARE',
          'GRID_STAT_FCST_CLIMO_MEAN_TIME_INTERP_METHOD': 'NEAREST',
          'GRID_STAT_FCST_CLIMO_MEAN_DAY_INTERVAL': '30',
          'GRID_STAT_FCST_CLIMO_MEAN_HOUR_INTERVAL': '12', },
         {'METPLUS_FCST_CLIMO_MEAN_DICT': ('climo_mean = {file_name = '
                                           '["/some/climo_mean/file.txt"];'
                                           'field = [{name="CLM_NAME"; level="(0,0,*,*)";}];'
                                           'regrid = {method = NEAREST;width = 1;'
                                           'vld_thresh = 0.5;shape = SQUARE;}'
                                           'time_interp_method = NEAREST;'
                                           'day_interval = 30;'
                                           'hour_interval = 12;}')}),
        # fcst climo_stdev
        ({'GRID_STAT_FCST_CLIMO_STDEV_FILE_NAME': '/some/climo_stdev/file.txt', },
         {'METPLUS_FCST_CLIMO_STDEV_DICT': 'climo_stdev = {file_name = ["/some/climo_stdev/file.txt"];}'}),
        ({'GRID_STAT_FCST_CLIMO_STDEV_FIELD': '{name="UGRD"; level=["P850","P500","P250"];}', },
         {'METPLUS_FCST_CLIMO_STDEV_DICT': 'climo_stdev = {field = [{name="UGRD"; level=["P850","P500","P250"];}];}'}),
        ({'GRID_STAT_FCST_CLIMO_STDEV_VAR1_NAME': 'UGRD', 'GRID_STAT_FCST_CLIMO_STDEV_VAR1_LEVELS':'P850,P500,P250', },
         {'METPLUS_FCST_CLIMO_STDEV_DICT': 'climo_stdev = {field = [{ name="UGRD"; level="P850"; }, { name="UGRD"; level="P500"; }, { name="UGRD"; level="P250"; }];}'}),
        ({'GRID_STAT_FCST_CLIMO_STDEV_VAR1_NAME': 'UGRD', 'GRID_STAT_FCST_CLIMO_STDEV_VAR1_LEVELS': 'P850',
          'GRID_STAT_FCST_CLIMO_STDEV_VAR2_NAME': 'VGRD', 'GRID_STAT_FCST_CLIMO_STDEV_VAR2_LEVELS': 'P500',},
         {'METPLUS_FCST_CLIMO_STDEV_DICT': 'climo_stdev = {field = [{ name="UGRD"; level="P850"; }, { name="VGRD"; level="P500"; }];}'}),
        ({'GRID_STAT_FCST_CLIMO_STDEV_REGRID_METHOD': 'NEAREST', },
         {'METPLUS_FCST_CLIMO_STDEV_DICT': 'climo_stdev = {regrid = {method = NEAREST;}}'}),
        ({'GRID_STAT_FCST_CLIMO_STDEV_REGRID_WIDTH': '1', },
         {'METPLUS_FCST_CLIMO_STDEV_DICT': 'climo_stdev = {regrid = {width = 1;}}'}),
        ({'GRID_STAT_FCST_CLIMO_STDEV_REGRID_VLD_THRESH': '0.5', },
         {'METPLUS_FCST_CLIMO_STDEV_DICT': 'climo_stdev = {regrid = {vld_thresh = 0.5;}}'}),
        ({'GRID_STAT_FCST_CLIMO_STDEV_REGRID_SHAPE': 'SQUARE', },
         {'METPLUS_FCST_CLIMO_STDEV_DICT': 'climo_stdev = {regrid = {shape = SQUARE;}}'}),
        ({'GRID_STAT_FCST_CLIMO_STDEV_TIME_INTERP_METHOD': 'NEAREST', },
         {'METPLUS_FCST_CLIMO_STDEV_DICT': 'climo_stdev = {time_interp_method = NEAREST;}'}),
        ({'GRID_STAT_FCST_CLIMO_STDEV_DAY_INTERVAL': '30', },
         {'METPLUS_FCST_CLIMO_STDEV_DICT': 'climo_stdev = {day_interval = 30;}'}),
        ({'GRID_STAT_FCST_CLIMO_STDEV_DAY_INTERVAL': 'NA', },
         {'METPLUS_FCST_CLIMO_STDEV_DICT': 'climo_stdev = {day_interval = NA;}'}),
        ({'GRID_STAT_FCST_CLIMO_STDEV_HOUR_INTERVAL': '12', },
         {'METPLUS_FCST_CLIMO_STDEV_DICT': 'climo_stdev = {hour_interval = 12;}'}),
        ({'GRID_STAT_FCST_CLIMO_STDEV_HOUR_INTERVAL': 'NA', },
         {'METPLUS_FCST_CLIMO_STDEV_DICT': 'climo_stdev = {hour_interval = NA;}'}),
        ({'GRID_STAT_FCST_CLIMO_STDEV_FILE_NAME': '/some/climo_stdev/file.txt',
          'GRID_STAT_FCST_CLIMO_STDEV_FIELD': '{name="CLM_NAME"; level="(0,0,*,*)";}',
          'GRID_STAT_FCST_CLIMO_STDEV_REGRID_METHOD': 'NEAREST',
          'GRID_STAT_FCST_CLIMO_STDEV_REGRID_WIDTH': '1',
          'GRID_STAT_FCST_CLIMO_STDEV_REGRID_VLD_THRESH': '0.5',
          'GRID_STAT_FCST_CLIMO_STDEV_REGRID_SHAPE': 'SQUARE',
          'GRID_STAT_FCST_CLIMO_STDEV_TIME_INTERP_METHOD': 'NEAREST',
          'GRID_STAT_FCST_CLIMO_STDEV_DAY_INTERVAL': '30',
          'GRID_STAT_FCST_CLIMO_STDEV_HOUR_INTERVAL': '12', },
         {'METPLUS_FCST_CLIMO_STDEV_DICT': ('climo_stdev = {file_name = '
                                            '["/some/climo_stdev/file.txt"];'
                                            'field = [{name="CLM_NAME"; level="(0,0,*,*)";}];'
                                            'regrid = {method = NEAREST;width = 1;'
                                            'vld_thresh = 0.5;shape = SQUARE;}'
                                            'time_interp_method = NEAREST;'
                                            'day_interval = 30;'
                                            'hour_interval = 12;}')}),
        # obs climo_mean
        ({'GRID_STAT_OBS_CLIMO_MEAN_FILE_NAME': '/some/climo_mean/file.txt', },
         {'METPLUS_OBS_CLIMO_MEAN_DICT': 'climo_mean = {file_name = ["/some/climo_mean/file.txt"];}'}),
        ({'GRID_STAT_OBS_CLIMO_MEAN_FIELD': '{name="UGRD"; level=["P850","P500","P250"];}', },
         {'METPLUS_OBS_CLIMO_MEAN_DICT': 'climo_mean = {field = [{name="UGRD"; level=["P850","P500","P250"];}];}'}),
        ({'GRID_STAT_OBS_CLIMO_MEAN_VAR1_NAME': 'UGRD', 'GRID_STAT_OBS_CLIMO_MEAN_VAR1_LEVELS':'P850,P500,P250', },
         {'METPLUS_OBS_CLIMO_MEAN_DICT': 'climo_mean = {field = [{ name="UGRD"; level="P850"; }, { name="UGRD"; level="P500"; }, { name="UGRD"; level="P250"; }];}'}),
        ({'GRID_STAT_OBS_CLIMO_MEAN_VAR1_NAME': 'UGRD', 'GRID_STAT_OBS_CLIMO_MEAN_VAR1_LEVELS': 'P850',
          'GRID_STAT_OBS_CLIMO_MEAN_VAR2_NAME': 'VGRD', 'GRID_STAT_OBS_CLIMO_MEAN_VAR2_LEVELS': 'P500',},
         {'METPLUS_OBS_CLIMO_MEAN_DICT': 'climo_mean = {field = [{ name="UGRD"; level="P850"; }, { name="VGRD"; level="P500"; }];}'}),
        ({'GRID_STAT_OBS_CLIMO_MEAN_REGRID_METHOD': 'NEAREST', },
         {'METPLUS_OBS_CLIMO_MEAN_DICT': 'climo_mean = {regrid = {method = NEAREST;}}'}),
        ({'GRID_STAT_OBS_CLIMO_MEAN_REGRID_WIDTH': '1', },
         {'METPLUS_OBS_CLIMO_MEAN_DICT': 'climo_mean = {regrid = {width = 1;}}'}),
        ({'GRID_STAT_OBS_CLIMO_MEAN_REGRID_VLD_THRESH': '0.5', },
         {'METPLUS_OBS_CLIMO_MEAN_DICT': 'climo_mean = {regrid = {vld_thresh = 0.5;}}'}),
        ({'GRID_STAT_OBS_CLIMO_MEAN_REGRID_SHAPE': 'SQUARE', },
         {'METPLUS_OBS_CLIMO_MEAN_DICT': 'climo_mean = {regrid = {shape = SQUARE;}}'}),
        ({'GRID_STAT_OBS_CLIMO_MEAN_TIME_INTERP_METHOD': 'NEAREST', },
         {'METPLUS_OBS_CLIMO_MEAN_DICT': 'climo_mean = {time_interp_method = NEAREST;}'}),
        ({'GRID_STAT_OBS_CLIMO_MEAN_DAY_INTERVAL': '30', },
         {'METPLUS_OBS_CLIMO_MEAN_DICT': 'climo_mean = {day_interval = 30;}'}),
        ({'GRID_STAT_OBS_CLIMO_MEAN_DAY_INTERVAL': 'NA', },
         {'METPLUS_OBS_CLIMO_MEAN_DICT': 'climo_mean = {day_interval = NA;}'}),
        ({'GRID_STAT_OBS_CLIMO_MEAN_HOUR_INTERVAL': '12', },
         {'METPLUS_OBS_CLIMO_MEAN_DICT': 'climo_mean = {hour_interval = 12;}'}),
        ({'GRID_STAT_OBS_CLIMO_MEAN_HOUR_INTERVAL': 'NA', },
         {'METPLUS_OBS_CLIMO_MEAN_DICT': 'climo_mean = {hour_interval = NA;}'}),
        ({'GRID_STAT_OBS_CLIMO_MEAN_FILE_NAME': '/some/climo_mean/file.txt',
          'GRID_STAT_OBS_CLIMO_MEAN_FIELD': '{name="CLM_NAME"; level="(0,0,*,*)";}',
          'GRID_STAT_OBS_CLIMO_MEAN_REGRID_METHOD': 'NEAREST',
          'GRID_STAT_OBS_CLIMO_MEAN_REGRID_WIDTH': '1',
          'GRID_STAT_OBS_CLIMO_MEAN_REGRID_VLD_THRESH': '0.5',
          'GRID_STAT_OBS_CLIMO_MEAN_REGRID_SHAPE': 'SQUARE',
          'GRID_STAT_OBS_CLIMO_MEAN_TIME_INTERP_METHOD': 'NEAREST',
          'GRID_STAT_OBS_CLIMO_MEAN_DAY_INTERVAL': '30',
          'GRID_STAT_OBS_CLIMO_MEAN_HOUR_INTERVAL': '12', },
         {'METPLUS_OBS_CLIMO_MEAN_DICT': ('climo_mean = {file_name = '
                                          '["/some/climo_mean/file.txt"];'
                                          'field = [{name="CLM_NAME"; level="(0,0,*,*)";}];'
                                          'regrid = {method = NEAREST;width = 1;'
                                          'vld_thresh = 0.5;shape = SQUARE;}'
                                          'time_interp_method = NEAREST;'
                                          'day_interval = 30;'
                                          'hour_interval = 12;}')}),
        # obs climo_stdev
        ({'GRID_STAT_OBS_CLIMO_STDEV_FILE_NAME': '/some/climo_stdev/file.txt', },
         {'METPLUS_OBS_CLIMO_STDEV_DICT': 'climo_stdev = {file_name = ["/some/climo_stdev/file.txt"];}'}),
        ({'GRID_STAT_OBS_CLIMO_STDEV_FIELD': '{name="UGRD"; level=["P850","P500","P250"];}', },
         {'METPLUS_OBS_CLIMO_STDEV_DICT': 'climo_stdev = {field = [{name="UGRD"; level=["P850","P500","P250"];}];}'}),
        ({'GRID_STAT_OBS_CLIMO_STDEV_VAR1_NAME': 'UGRD', 'GRID_STAT_OBS_CLIMO_STDEV_VAR1_LEVELS':'P850,P500,P250', },
         {'METPLUS_OBS_CLIMO_STDEV_DICT': 'climo_stdev = {field = [{ name="UGRD"; level="P850"; }, { name="UGRD"; level="P500"; }, { name="UGRD"; level="P250"; }];}'}),
        ({'GRID_STAT_OBS_CLIMO_STDEV_VAR1_NAME': 'UGRD', 'GRID_STAT_OBS_CLIMO_STDEV_VAR1_LEVELS': 'P850',
          'GRID_STAT_OBS_CLIMO_STDEV_VAR2_NAME': 'VGRD', 'GRID_STAT_OBS_CLIMO_STDEV_VAR2_LEVELS': 'P500',},
         {'METPLUS_OBS_CLIMO_STDEV_DICT': 'climo_stdev = {field = [{ name="UGRD"; level="P850"; }, { name="VGRD"; level="P500"; }];}'}),
        ({'GRID_STAT_OBS_CLIMO_STDEV_REGRID_METHOD': 'NEAREST', },
         {'METPLUS_OBS_CLIMO_STDEV_DICT': 'climo_stdev = {regrid = {method = NEAREST;}}'}),
        ({'GRID_STAT_OBS_CLIMO_STDEV_REGRID_WIDTH': '1', },
         {'METPLUS_OBS_CLIMO_STDEV_DICT': 'climo_stdev = {regrid = {width = 1;}}'}),
        ({'GRID_STAT_OBS_CLIMO_STDEV_REGRID_VLD_THRESH': '0.5', },
         {'METPLUS_OBS_CLIMO_STDEV_DICT': 'climo_stdev = {regrid = {vld_thresh = 0.5;}}'}),
        ({'GRID_STAT_OBS_CLIMO_STDEV_REGRID_SHAPE': 'SQUARE', },
         {'METPLUS_OBS_CLIMO_STDEV_DICT': 'climo_stdev = {regrid = {shape = SQUARE;}}'}),
        ({'GRID_STAT_OBS_CLIMO_STDEV_TIME_INTERP_METHOD': 'NEAREST', },
         {'METPLUS_OBS_CLIMO_STDEV_DICT': 'climo_stdev = {time_interp_method = NEAREST;}'}),
        ({'GRID_STAT_OBS_CLIMO_STDEV_DAY_INTERVAL': '30', },
         {'METPLUS_OBS_CLIMO_STDEV_DICT': 'climo_stdev = {day_interval = 30;}'}),
        ({'GRID_STAT_OBS_CLIMO_STDEV_DAY_INTERVAL': 'NA', },
         {'METPLUS_OBS_CLIMO_STDEV_DICT': 'climo_stdev = {day_interval = NA;}'}),
        ({'GRID_STAT_OBS_CLIMO_STDEV_HOUR_INTERVAL': '12', },
         {'METPLUS_OBS_CLIMO_STDEV_DICT': 'climo_stdev = {hour_interval = 12;}'}),
        ({'GRID_STAT_OBS_CLIMO_STDEV_HOUR_INTERVAL': 'NA', },
         {'METPLUS_OBS_CLIMO_STDEV_DICT': 'climo_stdev = {hour_interval = NA;}'}),
        ({'GRID_STAT_OBS_CLIMO_STDEV_FILE_NAME': '/some/climo_stdev/file.txt',
          'GRID_STAT_OBS_CLIMO_STDEV_FIELD': '{name="CLM_NAME"; level="(0,0,*,*)";}',
          'GRID_STAT_OBS_CLIMO_STDEV_REGRID_METHOD': 'NEAREST',
          'GRID_STAT_OBS_CLIMO_STDEV_REGRID_WIDTH': '1',
          'GRID_STAT_OBS_CLIMO_STDEV_REGRID_VLD_THRESH': '0.5',
          'GRID_STAT_OBS_CLIMO_STDEV_REGRID_SHAPE': 'SQUARE',
          'GRID_STAT_OBS_CLIMO_STDEV_TIME_INTERP_METHOD': 'NEAREST',
          'GRID_STAT_OBS_CLIMO_STDEV_DAY_INTERVAL': '30',
          'GRID_STAT_OBS_CLIMO_STDEV_HOUR_INTERVAL': '12', },
         {'METPLUS_OBS_CLIMO_STDEV_DICT': ('climo_stdev = {file_name = '
                                          '["/some/climo_stdev/file.txt"];'
                                          'field = [{name="CLM_NAME"; level="(0,0,*,*)";}];'
                                          'regrid = {method = NEAREST;width = 1;'
                                          'vld_thresh = 0.5;shape = SQUARE;}'
                                          'time_interp_method = NEAREST;'
                                          'day_interval = 30;'
                                          'hour_interval = 12;}')}),
        ({'GRID_STAT_GRADIENT_DX': '2', },
         {'METPLUS_GRADIENT_DICT': 'gradient = {dx = [2];}'}),

        ({'GRID_STAT_GRADIENT_DY': '3', },
         {'METPLUS_GRADIENT_DICT': 'gradient = {dy = [3];}'}),

        ({'GRID_STAT_GRADIENT_DX': '4', 'GRID_STAT_GRADIENT_DY': '5',},
         {'METPLUS_GRADIENT_DICT': 'gradient = {dx = [4];dy = [5];}'}),
        ({'GRID_STAT_GRADIENT_DX': '2,3', },
         {'METPLUS_GRADIENT_DICT': 'gradient = {dx = [2, 3];}'}),
    ]
)
@pytest.mark.wrapper_b
def test_grid_stat_single_field(metplus_config, config_overrides,
                                env_var_values, compare_command_and_env_vars):

    config = metplus_config

    set_minimum_config_settings(config)

    # set config variable overrides
    for key, value in config_overrides.items():
        config.set('config', key, value)

    wrapper = GridStatWrapper(config)
    assert wrapper.is_ok

    # add extra command line arguments
    extra_args = [' '] * len(run_times)

    if 'GRID_STAT_UGRID_CONFIG_FILE' in config_overrides:
        for index in range(0, len(run_times)):
            extra_args[index] += f'-ugrid_config {ugrid_config_file} '

    app_path = os.path.join(config.getdir('MET_BIN_DIR'), wrapper.app_name)
    verbosity = f"-v {wrapper.c_dict['VERBOSITY']}"
    config_file = wrapper.c_dict.get('CONFIG_FILE')
    out_dir = wrapper.c_dict.get('OUTPUT_DIR')
    expected_cmds = [(f"{app_path} {verbosity} "
                      f"{fcst_dir}/2005080700/fcst_file_F012 "
                      f"{obs_dir}/2005080712/obs_file "
                      f"{config_file}{extra_args[0]}-outdir {out_dir}/2005080712"),
                     (f"{app_path} {verbosity} "
                      f"{fcst_dir}/2005080712/fcst_file_F012 "
                      f"{obs_dir}/2005080800/obs_file "
                      f"{config_file}{extra_args[1]}-outdir {out_dir}/2005080800"),
                     ]

    all_cmds = wrapper.run_all_times()
    special_values = {
        'METPLUS_FCST_FIELD': fcst_fmt,
        'METPLUS_OBS_FIELD': obs_fmt,
    }
    compare_command_and_env_vars(all_cmds, expected_cmds, env_var_values,
                                 wrapper, special_values)


@pytest.mark.wrapper_b
def test_get_config_file(metplus_config):
    fake_config_name = '/my/config/file'

    config = metplus_config
    default_config_file = os.path.join(config.getdir('PARM_BASE'),
                                       'met_config',
                                       'GridStatConfig_wrapped')

    wrapper = GridStatWrapper(config)
    assert wrapper.c_dict['CONFIG_FILE'] == default_config_file

    config.set('config', 'GRID_STAT_CONFIG_FILE', fake_config_name)
    wrapper = GridStatWrapper(config)
    assert wrapper.c_dict['CONFIG_FILE'] == fake_config_name

@pytest.mark.parametrize(
    'config_overrides, expected_warning, expected_path', [
        ({}, False, 'grid_stat_120000L_20050808_000000V*'),
        # run once per field without unique prefix
        ({'GRID_STAT_ONCE_PER_FIELD': True},
         True, 'grid_stat_120000L_20050808_000000V*'),
        # run once per field with unique prefix
        ({'GRID_STAT_ONCE_PER_FIELD': True, 'GRID_STAT_OUTPUT_PREFIX': '{fcst_name}_vs_{obs_name}'},
         False, 'grid_stat_ABCD_vs_OBCD_120000L_20050808_000000V*'),
        # unique prefix from config variables that are set while the wrapper
        # runs and are not set when the wrapper is created
        ({'GRID_STAT_ONCE_PER_FIELD': True,
          'GRID_STAT_OUTPUT_PREFIX': '{CURRENT_FCST_NAME}_vs_{CURRENT_OBS_NAME}'},
         False, 'grid_stat_ABCD_vs_OBCD_120000L_20050808_000000V*'),
    ]
)
@pytest.mark.wrapper_b
def test_grid_stat_warn_on_overwrite(metplus_config, check_warn_output_overwrite,
                                     config_overrides, expected_warning, expected_path):
    config = metplus_config
    set_minimum_config_settings(config)

    # set additional settings
    config.set('config', 'FCST_VAR2_NAME', 'FBCD')
    config.set('config', 'FCST_VAR2_LEVELS', fcst_level)
    config.set('config', 'OBS_VAR2_NAME', 'OBCD')
    config.set('config', 'OBS_VAR2_LEVELS', obs_level)
    config.set('config', 'BOTH_VAR2_THRESH', both_thresh)
    config.set('config', 'GRID_STAT_OUTPUT_TEMPLATE', '')

    # set config variable overrides
    for key, value in config_overrides.items():
        config.set('config', key, value)

    wrapper = GridStatWrapper(config)

    # create one of the expected output files to ensure that the existence
    # of this file does not affect the logging of the warning message
    output_dir = wrapper.config.getdir('GRID_STAT_OUTPUT_DIR')
    os.makedirs(output_dir, exist_ok=True)
    for output_file in ('grid_stat_120000L_20050808_000000V.stat', 'grid_stat_FBCD_vs_OBCD_120000L_20050808_000000V.stat'):
        output_path = os.path.join(output_dir, output_file)
        with open(output_path, 'w') as file_handle:
            file_handle.write('')
        assert os.path.exists(output_path)

    wrapper.run_all_times()

    check_warn_output_overwrite(wrapper, expected_warning, expected_path)
