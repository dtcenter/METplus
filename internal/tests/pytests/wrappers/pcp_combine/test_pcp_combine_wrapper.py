#!/usr/bin/env python3

import pytest

import os
from datetime import datetime
from dateutil.relativedelta import relativedelta

from metplus.wrappers.pcp_combine_wrapper import PCPCombineWrapper
from metplus.util import ti_calculate

SOME_INPUT_DIR = '/some/input/dir'

def set_minimum_config_settings(config, d_type, test_data_dir):
    config.set('config', 'FCST_PCP_COMBINE_INPUT_ACCUMS', '6')
    config.set('config', 'FCST_PCP_COMBINE_INPUT_NAMES', 'P06M_NONE')
    config.set('config', 'FCST_PCP_COMBINE_INPUT_LEVELS', '"(*,*)"')
    config.set('config', 'OBS_PCP_COMBINE_INPUT_ACCUMS', '1')
    config.set('config', 'OBS_PCP_COMBINE_INPUT_NAMES', 'P01M_NONE')
    config.set('config', 'OBS_PCP_COMBINE_DATA_INTERVAL', '1')
    config.set('config', 'OBS_PCP_COMBINE_TIMES_PER_FILE', '4')
    config.set('config', 'FCST_PCP_COMBINE_METHOD', 'ADD')
    config.set('config', 'OBS_PCP_COMBINE_METHOD', 'ADD')
    config.set('config', 'OBS_PCP_COMBINE_INPUT_DIR',
               os.path.join(test_data_dir, 'accum'))
    config.set('config', 'OBS_PCP_COMBINE_OUTPUT_DIR',
               '{OUTPUT_BASE}/pcp_combine')
    config.set('config', 'FCST_PCP_COMBINE_INPUT_DIR',
               os.path.join(test_data_dir, 'fcst'))
    config.set('config', 'FCST_PCP_COMBINE_OUTPUT_DIR',
               '{OUTPUT_BASE}/pcp_combine')
    config.set('config', 'OBS_PCP_COMBINE_INPUT_TEMPLATE',
               '{valid?fmt=%Y%m%d}/file.{valid?fmt=%Y%m%d%H}.{level?fmt=%HH}h')
    config.set('config', 'OBS_PCP_COMBINE_OUTPUT_TEMPLATE',
               '{valid?fmt=%Y%m%d}/outfile.{valid?fmt=%Y%m%d%H}_A{level?fmt=%HH}h')
    config.set('config', 'FCST_PCP_COMBINE_INPUT_TEMPLATE',
               '{init?fmt=%Y%m%d}/file.{init?fmt=%Y%m%d%H}f{lead?fmt=%HHH}.nc')
    config.set('config', 'FCST2_PCP_COMBINE_INPUT_TEMPLATE',
               'file.{init?fmt=%Y%m%d%H}f{lead?fmt=%HHH}.nc')
    config.set('config', 'FCST_PCP_COMBINE_OUTPUT_TEMPLATE',
               '{valid?fmt=%Y%m%d}/file.{valid?fmt=%Y%m%d%H}_A{level?fmt=%HHH}.nc')

    if d_type == "FCST":
        config.set('config', 'FCST_PCP_COMBINE_RUN', True)
    elif d_type == "OBS":
        config.set('config', 'OBS_PCP_COMBINE_RUN', True)

def pcp_combine_wrapper(metplus_config, d_type, test_data_dir):
    """! Returns a default PCPCombineWrapper with /path/to entries in the
         metplus_system.conf and metplus_runtime.conf configuration
         files.  Subsequent tests can customize the final METplus configuration
         to over-ride these /path/to values."""
    config = metplus_config
    set_minimum_config_settings(config, d_type, test_data_dir)
    return PCPCombineWrapper(config)

def set_pcp_combine_by_init(config, init_fmt, init_beg, init_end=None):
    config.set('config', 'PROCESS_LIST', 'PCPCombine')
    config.set('config', 'LOOP_BY', 'INIT')
    config.set('config', 'INIT_TIME_FMT', init_fmt)
    config.set('config', 'INIT_BEG', init_beg)
    if init_end is None:
        init_end = init_beg
    config.set('config', 'INIT_END', init_end)


@pytest.mark.wrapper
def test_get_accumulation_1_to_6(metplus_config, get_test_data_dir):
    data_src = "OBS"
    pcw = pcp_combine_wrapper(metplus_config, data_src, get_test_data_dir())
    input_dir = get_test_data_dir('accum')
    task_info = {
        'valid': datetime.strptime("2016090418", '%Y%m%d%H'),
    }
    time_info = ti_calculate(task_info)
    # 6 hours in seconds
    accum = 6 * 3600

    pcw.c_dict[f'{data_src}_INPUT_DIR'] = input_dir
    pcw._build_input_accum_list(data_src)

    files_found = pcw.get_accumulation(time_info, accum, data_src)
    in_files = [item[0] for item in files_found]
    assert (len(in_files) == 6 and
            input_dir+"/20160904/file.2016090418.01h" in in_files and
            input_dir+"/20160904/file.2016090417.01h" in in_files and
            input_dir+"/20160904/file.2016090416.01h" in in_files and
            input_dir+"/20160904/file.2016090415.01h" in in_files and
            input_dir+"/20160904/file.2016090414.01h" in in_files and
            input_dir+"/20160904/file.2016090413.01h" in in_files)


@pytest.mark.wrapper
def test_get_accumulation_6_to_6(metplus_config, get_test_data_dir):
    data_src = "FCST"
    pcw = pcp_combine_wrapper(metplus_config, data_src, get_test_data_dir())
    input_dir = get_test_data_dir('accum')
    task_info = {
        'valid': datetime.strptime("2016090418", '%Y%m%d%H'),
    }
    time_info = ti_calculate(task_info)
    accum = 6 * 3600

    template = "{valid?fmt=%Y%m%d}/file.{valid?fmt=%Y%m%d%H}.{level?fmt=%HH}h"
    pcw.c_dict['FCST_INPUT_TEMPLATE'] = template

    pcw.c_dict[f'{data_src}_INPUT_DIR'] = input_dir
    pcw._build_input_accum_list(data_src)

    files_found = pcw.get_accumulation(time_info, accum, data_src)
    in_files = [item[0] for item in files_found]
    assert (len(in_files) == 1 and
            input_dir+"/20160904/file.2016090418.06h" in in_files)


@pytest.mark.wrapper
def test_get_lowest_forecast_file_dated_subdir(metplus_config, get_test_data_dir):
    data_src = "FCST"
    pcw = pcp_combine_wrapper(metplus_config, data_src, get_test_data_dir())
    input_dir = get_test_data_dir('fcst')
    valid_time = datetime.strptime("201802012100", '%Y%m%d%H%M')
    pcw.c_dict[f'{data_src}_INPUT_DIR'] = input_dir
    pcw._build_input_accum_list(data_src)
    out_file, fcst = pcw.get_lowest_fcst_file(valid_time, data_src, custom='')
    assert(out_file == input_dir+"/20180201/file.2018020118f003.nc" and
           fcst == 10800)


@pytest.mark.wrapper
def test_forecast_constant_init(metplus_config, get_test_data_dir):
    data_src = "FCST"
    pcw = pcp_combine_wrapper(metplus_config, data_src, get_test_data_dir())
    pcw.c_dict['FCST_CONSTANT_INIT'] = True
    input_dir = get_test_data_dir('fcst')
    init_time = datetime.strptime("2018020112", '%Y%m%d%H')
    valid_time = datetime.strptime("2018020121", '%Y%m%d%H')
    pcw.c_dict[f'{data_src}_INPUT_DIR'] = input_dir
    out_file, fcst = pcw.find_input_file(init_time, valid_time, 0, data_src, custom='')
    assert(out_file == input_dir+"/20180201/file.2018020112f009.nc" and
           fcst == 32400)


@pytest.mark.wrapper
def test_forecast_not_constant_init(metplus_config, get_test_data_dir):
    data_src = "FCST"
    pcw = pcp_combine_wrapper(metplus_config, data_src, get_test_data_dir())
    pcw.c_dict['FCST_CONSTANT_INIT'] = False
    input_dir = get_test_data_dir('fcst')
    init_time = datetime.strptime("2018020112", '%Y%m%d%H')
    valid_time = datetime.strptime("2018020121", '%Y%m%d%H')
    pcw.c_dict[f'{data_src}_INPUT_DIR'] = input_dir
    pcw._build_input_accum_list(data_src)
    out_file, fcst = pcw.find_input_file(init_time, valid_time, 0, data_src, custom='')
    assert(out_file == input_dir+"/20180201/file.2018020118f003.nc" and
           fcst == 10800)


@pytest.mark.wrapper
def test_get_lowest_forecast_file_no_subdir(metplus_config, get_test_data_dir):
    data_src = "FCST"
    pcw = pcp_combine_wrapper(metplus_config, data_src, get_test_data_dir())
    input_dir = get_test_data_dir('fcst')
    valid_time = datetime.strptime("201802012100", '%Y%m%d%H%M')
    template = "file.{init?fmt=%Y%m%d%H}f{lead?fmt=%HHH}.nc"
    pcw.c_dict[f'{data_src}_INPUT_TEMPLATE'] = template
    pcw.c_dict[f'{data_src}_INPUT_DIR'] = input_dir
    pcw._build_input_accum_list(data_src)
    out_file, fcst = pcw.get_lowest_fcst_file(valid_time, data_src, custom='')
    assert(out_file == input_dir+"/file.2018020118f003.nc" and fcst == 10800)


@pytest.mark.wrapper
def test_get_lowest_forecast_file_yesterday(metplus_config, get_test_data_dir):
    data_src = "FCST"
    pcw = pcp_combine_wrapper(metplus_config, data_src, get_test_data_dir())
    input_dir = get_test_data_dir('fcst')
    valid_time = datetime.strptime("201802010600", '%Y%m%d%H%M')
    template = "file.{init?fmt=%Y%m%d%H}f{lead?fmt=%HHH}.nc"
    pcw.c_dict[f'{data_src}_INPUT_TEMPLATE'] = template
    pcw.c_dict[f'{data_src}_INPUT_DIR'] = input_dir
    pcw._build_input_accum_list(data_src)
    out_file, fcst = pcw.get_lowest_fcst_file(valid_time, data_src, custom='')
    assert(out_file == input_dir+"/file.2018013118f012.nc" and fcst == 43200)


@pytest.mark.wrapper
def test_setup_add_method(metplus_config, get_test_data_dir):
    data_src = "OBS"
    lookback = 6

    config = metplus_config
    set_minimum_config_settings(config, data_src, get_test_data_dir())
    config.set('config', f'{data_src}_PCP_COMBINE_METHOD', 'ADD')
    config.set('config', 'VALID_BEG', "2016090418")
    config.set('config', 'VALID_END', "2016090418")
    config.set('config', f'{data_src}_PCP_COMBINE_LOOKBACK', lookback)
    wrapper = PCPCombineWrapper(config)
    task_info = {
        'valid': datetime.strptime("2016090418", '%Y%m%d%H'),
    }
    time_info = ti_calculate(task_info)

    input_dir = get_test_data_dir('accum')
    wrapper.c_dict['DATA_SRC'] = data_src
    wrapper.c_dict['ALL_FILES'] = wrapper.get_all_files_for_each(time_info)
    files_found = wrapper.c_dict['ALL_FILES'][0][data_src]
    assert files_found
    
    in_files = [item[0] for item in files_found]
    print(f"Infiles: {in_files}")
    assert (len(in_files) == 6 and
            input_dir+"/20160904/file.2016090418.01h" in in_files and
            input_dir+"/20160904/file.2016090417.01h" in in_files and
            input_dir+"/20160904/file.2016090416.01h" in in_files and
            input_dir+"/20160904/file.2016090415.01h" in in_files and
            input_dir+"/20160904/file.2016090414.01h" in in_files and
            input_dir+"/20160904/file.2016090413.01h" in in_files)


# how to test? check output?
@pytest.mark.wrapper
def test_setup_sum_method(metplus_config, get_test_data_dir):
    data_src = "OBS"
    pcw = pcp_combine_wrapper(metplus_config, data_src, get_test_data_dir())
    task_info = {
        'valid': datetime.strptime("2016090418", '%Y%m%d%H'),
        'lead': 0,
    }
    time_info = ti_calculate(task_info)
    lookback = 6 * 3600
    assert pcw.set_sum_method_arguments(time_info, lookback, data_src)

def _set_subhourly_config_settings(config, fcst_name, fcst_level, fcst_input_dir, fcst_output_dir, fcst_output_name):
    config.set('config', 'DO_NOT_RUN_EXE', True)

    # set process and time config variables
    config.set('config', 'PROCESS_LIST', 'PCPCombine')
    config.set('config', 'LOOP_BY', 'VALID')
    config.set('config', 'VALID_TIME_FMT', '%Y%m%d%H%M')
    config.set('config', 'VALID_BEG', '201908021815')
    config.set('config', 'VALID_END', '201908021815')
    config.set('config', 'VALID_INCREMENT', '1M')
    config.set('config', 'LEAD_SEQ', '15M')
    config.set('config', 'LOOP_ORDER', 'times')
    config.set('config', 'FCST_PCP_COMBINE_RUN', 'True')
    config.set('config', 'FCST_PCP_COMBINE_INPUT_DIR', fcst_input_dir)
    config.set('config', 'FCST_PCP_COMBINE_OUTPUT_DIR', fcst_output_dir)
    config.set('config', 'FCST_PCP_COMBINE_OUTPUT_TEMPLATE', '5min_mem00_lag00.nc')
    config.set('config', 'FCST_PCP_COMBINE_INPUT_DATATYPE', 'GRIB')
    config.set('config', 'FCST_PCP_COMBINE_INPUT_ACCUMS', '5M')
    config.set('config', 'FCST_PCP_COMBINE_INPUT_NAMES', fcst_name)
    config.set('config', 'FCST_PCP_COMBINE_INPUT_LEVELS', fcst_level)
    config.set('config', 'FCST_PCP_COMBINE_OUTPUT_NAME', fcst_output_name)
    config.set('config', 'FCST_PCP_COMBINE_OUTPUT_ACCUM', '15M')


@pytest.mark.parametrize(
    'custom', [
        False, True,
    ]
)
@pytest.mark.wrapper
def test_setup_subtract_method(metplus_config, get_test_data_dir, custom):
    data_src = "FCST"
    config = metplus_config
    set_minimum_config_settings(config, data_src, get_test_data_dir())
    config.set('config', f'{data_src}_PCP_COMBINE_METHOD', 'SUBTRACT')
    config.set('config', 'VALID_BEG', "201609050000")
    config.set('config', 'VALID_END', "201609050000")
    config.set('config', 'VALID_TIME_FMT', "%Y%m%d%H%M")
    config.set('config', 'LEAD_SEQ', "9H")
    config.set('config', f'{data_src}_PCP_COMBINE_LOOKBACK', 6)
    wrapper = PCPCombineWrapper(config)

    task_info = {
        'valid': datetime.strptime("201609050000", '%Y%m%d%H%M'),
        'lead_hours': 9,
        'custom': '',
    }
    if custom:
        task_info['custom'] = 'file'
        temp = wrapper.config.getraw('config', 'FCST_PCP_COMBINE_INPUT_TEMPLATE')
        temp = temp.replace('file.', '{custom}.')
        wrapper.config.set('config', 'FCST_PCP_COMBINE_INPUT_TEMPLATE', temp)
    time_info = ti_calculate(task_info)

    wrapper.c_dict['DATA_SRC'] = data_src
    wrapper.c_dict['ALL_FILES'] = wrapper.get_all_files_for_each(time_info)
    files_found = wrapper.c_dict['ALL_FILES'][0][data_src]
    in_files = [item[0] for item in files_found]

    assert len(in_files) == 2


@pytest.mark.wrapper
def test_pcp_combine_add_subhourly(metplus_config, get_test_data_dir):
    fcst_name = 'A000500'
    fcst_level = 'Surface'
    fcst_output_name = 'A001500'
    fcst_fmt = f'\'name="{fcst_name}"; level="{fcst_level}";\''
    config = metplus_config

    test_data_dir = get_test_data_dir()
    fcst_input_dir = os.path.join(test_data_dir,
                                  'pcp_in',
                                  'add')
    fcst_output_dir = '{OUTPUT_BASE}/PCP/add'
    # set config variables to prevent command from running and bypass check
    # if input files actually exist
    _set_subhourly_config_settings(config, fcst_name, fcst_level, fcst_input_dir, fcst_output_dir, fcst_output_name)
    config.set('config', 'FCST_PCP_COMBINE_METHOD', 'ADD')
    config.set('config', 'FCST_PCP_COMBINE_INPUT_TEMPLATE',
               '{init?fmt=%Y%m%d}_i{init?fmt=%H%M}_m0_f{valid?fmt=%H%M}.nc')

    wrapper = PCPCombineWrapper(config)
    assert wrapper.is_ok

    app_path = os.path.join(config.getdir('MET_BIN_DIR'), wrapper.app_name)
    verbosity = f"-v {wrapper.c_dict['VERBOSITY']}"
    out_dir = wrapper.c_dict.get('FCST_OUTPUT_DIR')
    expected_cmds = [(f"{app_path} -add "
                      f"{fcst_input_dir}/20190802_i1800_m0_f1815.nc {fcst_fmt} "
                      f"{fcst_input_dir}/20190802_i1800_m0_f1810.nc {fcst_fmt} "
                      f"{fcst_input_dir}/20190802_i1800_m0_f1805.nc {fcst_fmt} "
                      f'-name "{fcst_output_name}" '
                      f"{out_dir}/5min_mem00_lag00.nc {verbosity}"),
                     ]

    all_cmds = wrapper.run_all_times()
    print(f"ALL COMMANDS: {all_cmds}")
    assert len(all_cmds) == len(expected_cmds)

    for (cmd, env_vars), expected_cmd in zip(all_cmds, expected_cmds):
        # ensure commands are generated as expected
        assert cmd == expected_cmd


@pytest.mark.wrapper
def test_pcp_combine_bucket(metplus_config, get_test_data_dir):
    fcst_output_name = 'APCP'
    config = metplus_config

    test_data_dir = get_test_data_dir()
    fcst_input_dir = os.path.join(test_data_dir,
                                  'pcp_in',
                                  'bucket')
    fcst_output_dir = '{OUTPUT_BASE}/PCP/bucket'
    # set config variables to prevent command from running and bypass check
    # if input files actually exist
    config.set('config', 'DO_NOT_RUN_EXE', True)

    # set process and time config variables
    config.set('config', 'PROCESS_LIST', 'PCPCombine')
    config.set('config', 'LOOP_BY', 'INIT')
    config.set('config', 'INIT_TIME_FMT', '%Y%m%d%H')
    config.set('config', 'INIT_BEG', '2012040900')
    config.set('config', 'INIT_END', '2012040900')
    config.set('config', 'INIT_INCREMENT', '1M')
    config.set('config', 'LEAD_SEQ', '15H')
    config.set('config', 'LOOP_ORDER', 'times')
    config.set('config', 'FCST_PCP_COMBINE_RUN', 'True')
    config.set('config', 'FCST_PCP_COMBINE_METHOD', 'ADD')
    config.set('config', 'FCST_PCP_COMBINE_INPUT_DIR', fcst_input_dir)
    config.set('config', 'FCST_PCP_COMBINE_INPUT_TEMPLATE',
               '{init?fmt=%Y%m%d%H}_F{lead?fmt=%3H}.grib')
    config.set('config', 'FCST_PCP_COMBINE_OUTPUT_DIR', fcst_output_dir)
    config.set('config', 'FCST_PCP_COMBINE_OUTPUT_TEMPLATE',
               '{valid?fmt=%Y%m%d%H}_A{level?fmt=%3H}.nc')
    config.set('config', 'FCST_PCP_COMBINE_INPUT_DATATYPE', 'GRIB')
    config.set('config', 'FCST_PCP_COMBINE_BUCKET_INTERVAL', '6H')
    config.set('config', 'FCST_PCP_COMBINE_INPUT_ACCUMS', '{lead}')
    config.set('config', 'FCST_PCP_COMBINE_OUTPUT_NAME', fcst_output_name)
    config.set('config', 'FCST_PCP_COMBINE_OUTPUT_ACCUM', '15H')

    wrapper = PCPCombineWrapper(config)
    assert wrapper.is_ok

    app_path = os.path.join(config.getdir('MET_BIN_DIR'), wrapper.app_name)
    verbosity = f"-v {wrapper.c_dict['VERBOSITY']}"
    out_dir = wrapper.c_dict.get('FCST_OUTPUT_DIR')
    expected_cmds = [(f"{app_path} -add "
                      f"{fcst_input_dir}/2012040900_F015.grib "
                      "'name=\"APCP\"; level=\"A03\";' "
                      f"{fcst_input_dir}/2012040900_F012.grib "
                      "'name=\"APCP\"; level=\"A06\";' "
                      f"{fcst_input_dir}/2012040900_F006.grib "
                      "'name=\"APCP\"; level=\"A06\";' "
                      f'-name "{fcst_output_name}" '
                      f"{out_dir}/2012040915_A015.nc {verbosity}"),
                     ]

    all_cmds = wrapper.run_all_times()
    print(f"ALL COMMANDS: {all_cmds}")
    assert len(all_cmds) == len(expected_cmds)

    for (cmd, env_vars), expected_cmd in zip(all_cmds, expected_cmds):
        # ensure commands are generated as expected
        assert cmd == expected_cmd


@pytest.mark.parametrize(
    'config_overrides, extra_fields', [
        ({},
         ''),
        ({'FCST_PCP_COMBINE_EXTRA_NAMES': 'NAME1',
          'FCST_PCP_COMBINE_EXTRA_LEVELS': 'LEVEL1', },
         "-field 'name=\"NAME1\"; level=\"LEVEL1\";' "),
        ({'FCST_PCP_COMBINE_EXTRA_NAMES': 'NAME1, NAME2',
          'FCST_PCP_COMBINE_EXTRA_LEVELS': 'LEVEL1, LEVEL2', },
         ("-field 'name=\"NAME1\"; level=\"LEVEL1\";' "
          "-field 'name=\"NAME2\"; level=\"LEVEL2\";' ")),
    ]
)
@pytest.mark.wrapper
def test_pcp_combine_derive(metplus_config, get_test_data_dir, config_overrides, extra_fields):
    stat_list = 'sum,min,max,range,mean,stdev,vld_count'
    fcst_name = 'APCP'
    fcst_level = 'A03'
    fcst_fmt = f'\'name="{fcst_name}"; level="{fcst_level}";\''
    config = metplus_config

    test_data_dir = get_test_data_dir()
    fcst_input_dir = os.path.join(test_data_dir, 'pcp_in', 'derive')
    fcst_output_dir = '{OUTPUT_BASE}/PCP/derive'
    # set config variables to prevent command from running and bypass check
    # if input files actually exist
    config.set('config', 'DO_NOT_RUN_EXE', True)
    set_pcp_combine_by_init(config, '%Y%m%d%H', '2005080700')
    config.set('config', 'INIT_INCREMENT', '1M')
    config.set('config', 'LEAD_SEQ', '24H')
    config.set('config', 'LOOP_ORDER', 'times')
    config.set('config', 'FCST_PCP_COMBINE_RUN', 'True')
    config.set('config', 'FCST_PCP_COMBINE_METHOD', 'DERIVE')
    config.set('config', 'FCST_PCP_COMBINE_INPUT_DIR', fcst_input_dir)
    config.set('config', 'FCST_PCP_COMBINE_INPUT_TEMPLATE',
               '{init?fmt=%Y%m%d%H}/{lead?fmt=%HH}.tm00_G212')
    config.set('config', 'FCST_PCP_COMBINE_OUTPUT_DIR', fcst_output_dir)
    config.set('config', 'FCST_PCP_COMBINE_OUTPUT_TEMPLATE',
               '{init?fmt=%Y%m%d%H}_f{lead?fmt=%HH}_A{level?fmt=%HH}.nc')
    config.set('config', 'FCST_PCP_COMBINE_INPUT_DATATYPE', 'GRIB')
    config.set('config', 'FCST_PCP_COMBINE_INPUT_ACCUMS', '3H')
    config.set('config', 'FCST_PCP_COMBINE_INPUT_NAMES', fcst_name)
    config.set('config', 'FCST_PCP_COMBINE_INPUT_LEVELS', fcst_level)
    config.set('config', 'FCST_PCP_COMBINE_DERIVE_LOOKBACK', '18H')
    config.set('config', 'FCST_PCP_COMBINE_MIN_FORECAST', '9H')
    config.set('config', 'FCST_PCP_COMBINE_MAX_FORECAST', '2d')
    config.set('config', 'FCST_PCP_COMBINE_STAT_LIST', stat_list)
    config.set('config', 'FCST_PCP_COMBINE_OUTPUT_ACCUM', '18M')

    # set config variable overrides
    for key, value in config_overrides.items():
        config.set('config', key, value)

    wrapper = PCPCombineWrapper(config)
    assert wrapper.is_ok

    app_path = os.path.join(config.getdir('MET_BIN_DIR'), wrapper.app_name)
    verbosity = f"-v {wrapper.c_dict['VERBOSITY']}"
    out_dir = wrapper.c_dict.get('FCST_OUTPUT_DIR')
    expected_cmds = [(f"{app_path} -derive {stat_list} "
                      f"{fcst_input_dir}/2005080700/24.tm00_G212 {fcst_fmt} "
                      f"{fcst_input_dir}/2005080700/21.tm00_G212 {fcst_fmt} "
                      f"{fcst_input_dir}/2005080700/18.tm00_G212 {fcst_fmt} "
                      f"{fcst_input_dir}/2005080700/15.tm00_G212 {fcst_fmt} "
                      f"{fcst_input_dir}/2005080700/12.tm00_G212 {fcst_fmt} "
                      f"{fcst_input_dir}/2005080700/09.tm00_G212 {fcst_fmt} "
                      f"{extra_fields}"
                      f"{out_dir}/2005080700_f24_A18.nc {verbosity}"),
                     ]

    all_cmds = wrapper.run_all_times()
    print(f"ALL COMMANDS: {all_cmds}")
    assert len(all_cmds) == len(expected_cmds)

    for (cmd, env_vars), expected_cmd in zip(all_cmds, expected_cmds):
        # ensure commands are generated as expected
        assert cmd == expected_cmd


@pytest.mark.wrapper
def test_pcp_combine_loop_custom(metplus_config, get_test_data_dir):
    fcst_name = 'APCP'
    ens_list = ['ens1', 'ens2', 'ens3', 'ens4', 'ens5', 'ens6']
    config = metplus_config

    test_data_dir = get_test_data_dir()
    fcst_input_dir = os.path.join(test_data_dir, 'pcp_in', 'loop_custom')
    fcst_output_dir = '{OUTPUT_BASE}/PCP/loop_custom'
    # set config variables to prevent command from running and bypass check
    # if input files actually exist
    config.set('config', 'DO_NOT_RUN_EXE', True)

    # set process and time config variables
    config.set('config', 'PROCESS_LIST', 'PCPCombine')
    config.set('config', 'LOOP_BY', 'INIT')
    config.set('config', 'INIT_TIME_FMT', '%Y%m%d%H')
    config.set('config', 'INIT_BEG', '2009123112')
    config.set('config', 'INIT_END', '2009123112')
    config.set('config', 'INIT_INCREMENT', '1M')
    config.set('config', 'LEAD_SEQ', '24H')
    config.set('config', 'LOOP_ORDER', 'times')
    config.set('config', 'FCST_PCP_COMBINE_RUN', 'True')
    config.set('config', 'FCST_PCP_COMBINE_METHOD', 'ADD')
    config.set('config', 'FCST_PCP_COMBINE_CONSTANT_INIT', 'True')
    config.set('config', 'PCP_COMBINE_CUSTOM_LOOP_LIST', ', '.join(ens_list))
    config.set('config', 'FCST_PCP_COMBINE_INPUT_DIR', fcst_input_dir)
    config.set('config', 'FCST_PCP_COMBINE_INPUT_TEMPLATE',
               '{custom?fmt=%s}/{init?fmt=%Y%m%d%H}_0{lead?fmt=%HH}00.grib')
    config.set('config', 'FCST_PCP_COMBINE_OUTPUT_DIR', fcst_output_dir)
    config.set('config', 'FCST_PCP_COMBINE_OUTPUT_TEMPLATE',
               '{custom?fmt=%s}/{init?fmt=%Y%m%d%H}_0{lead?fmt=%HH}00.nc')
    config.set('config', 'FCST_PCP_COMBINE_INPUT_DATATYPE', 'GRIB')
    config.set('config', 'FCST_PCP_COMBINE_INPUT_ACCUMS', '24H')
    config.set('config', 'FCST_PCP_COMBINE_OUTPUT_ACCUM', '24H')
    config.set('config', 'FCST_PCP_COMBINE_OUTPUT_NAME', fcst_name)

    wrapper = PCPCombineWrapper(config)
    assert wrapper.is_ok

    app_path = os.path.join(config.getdir('MET_BIN_DIR'), wrapper.app_name)
    verbosity = f"-v {wrapper.c_dict['VERBOSITY']}"
    out_dir = wrapper.c_dict.get('FCST_OUTPUT_DIR')
    expected_cmds = []
    for ens in ens_list:
        cmd = (f"{app_path} -add "
               f"{fcst_input_dir}/{ens}/2009123112_02400.grib "
               "'name=\"APCP\"; level=\"A24\";' "
               f'-name "{fcst_name}" '
               f"{out_dir}/{ens}/2009123112_02400.nc {verbosity}")
        expected_cmds.append(cmd)

    all_cmds = wrapper.run_all_times()
    print(f"ALL COMMANDS: {all_cmds}")
    assert len(all_cmds) == len(expected_cmds)

    for (cmd, env_vars), expected_cmd in zip(all_cmds, expected_cmds):
        # ensure commands are generated as expected
        assert cmd == expected_cmd


@pytest.mark.wrapper
def test_pcp_combine_subtract(metplus_config, get_test_data_dir):
    config = metplus_config

    test_data_dir = get_test_data_dir()
    fcst_input_dir = os.path.join(test_data_dir,
                                  'pcp_in',
                                  'derive')
    fcst_output_dir = '{OUTPUT_BASE}/PCP/subtract'

    config.set('config', 'DO_NOT_RUN_EXE', True)

    set_pcp_combine_by_init(config, '%Y%m%d%H', '2005080700')
    config.set('config', 'INIT_INCREMENT', '1M')
    config.set('config', 'LEAD_SEQ', '18H')
    config.set('config', 'LOOP_ORDER', 'times')
    config.set('config', 'FCST_PCP_COMBINE_RUN', 'True')
    config.set('config', 'FCST_PCP_COMBINE_METHOD', 'SUBTRACT')
    config.set('config', 'FCST_PCP_COMBINE_INPUT_DIR', fcst_input_dir)
    config.set('config', 'FCST_PCP_COMBINE_INPUT_TEMPLATE',
               '{init?fmt=%Y%m%d%H}/{lead?fmt=%HH}.tm00_G212')
    config.set('config', 'FCST_PCP_COMBINE_OUTPUT_DIR', fcst_output_dir)
    config.set('config', 'FCST_PCP_COMBINE_OUTPUT_TEMPLATE',
               '{valid?fmt=%Y%m%d%H}_A{level?fmt=%3H}.nc')
    config.set('config', 'FCST_PCP_COMBINE_INPUT_DATATYPE', 'GRIB')
    config.set('config', 'FCST_PCP_COMBINE_OUTPUT_ACCUM', '3H')
    config.set('config', 'FCST_PCP_COMBINE_OUTPUT_NAME', 'APCP')

    wrapper = PCPCombineWrapper(config)
    assert wrapper.is_ok

    app_path = os.path.join(config.getdir('MET_BIN_DIR'), wrapper.app_name)
    verbosity = f"-v {wrapper.c_dict['VERBOSITY']}"
    out_dir = wrapper.c_dict.get('FCST_OUTPUT_DIR')
    expected_cmds = [(f"{app_path} -subtract "
                      f"{fcst_input_dir}/2005080700/18.tm00_G212 "
                      "'name=\"APCP\"; level=\"A18\";' "
                      f"{fcst_input_dir}/2005080700/15.tm00_G212 "
                      "'name=\"APCP\"; level=\"A15\";' "
                      '-name "APCP" '
                      f"{out_dir}/2005080718_A003.nc {verbosity}"),
                     ]

    all_cmds = wrapper.run_all_times()
    print(f"ALL COMMANDS: {all_cmds}")
    assert len(all_cmds) == len(expected_cmds)

    for (cmd, env_vars), expected_cmd in zip(all_cmds, expected_cmds):
        # ensure commands are generated as expected
        assert cmd == expected_cmd


@pytest.mark.wrapper
def test_pcp_combine_sum_subhourly(metplus_config, get_test_data_dir):
    fcst_name = 'A000500'
    fcst_level = 'Surface'
    fcst_output_name = 'A001500'
    fcst_fmt = f'-field \'name="{fcst_name}"; level="{fcst_level}";\''
    config = metplus_config

    test_data_dir = get_test_data_dir()
    fcst_input_dir = os.path.join(test_data_dir,
                                  'pcp_in',
                                  'add')
    fcst_output_dir = '{OUTPUT_BASE}/PCP/sum'
    # set config variables to prevent command from running and bypass check
    # if input files actually exist
    _set_subhourly_config_settings(config, fcst_name, fcst_level, fcst_input_dir, fcst_output_dir, fcst_output_name)
    config.set('config', 'FCST_PCP_COMBINE_METHOD', 'SUM')
    config.set('config', 'FCST_PCP_COMBINE_INPUT_TEMPLATE',
               '{init?fmt=%Y%m%d}_i{init?fmt=%H%M}_m0_f*')

    wrapper = PCPCombineWrapper(config)
    assert wrapper.is_ok

    app_path = os.path.join(config.getdir('MET_BIN_DIR'), wrapper.app_name)
    verbosity = f"-v {wrapper.c_dict['VERBOSITY']}"
    out_dir = wrapper.c_dict.get('FCST_OUTPUT_DIR')
    expected_cmds = [(f"{app_path} -sum "
                      "20190802_180000 000500 "
                      "20190802_181500 001500 "
                      f"-pcpdir {fcst_input_dir} "
                      f"-pcprx 20190802_i1800_m0_f* "
                      f"{fcst_fmt} "
                      f"-name \"{fcst_output_name}\" "
                      f"{out_dir}/5min_mem00_lag00.nc {verbosity}"),
                     ]

    all_cmds = wrapper.run_all_times()
    print(f"ALL COMMANDS: {all_cmds}")
    assert len(all_cmds) == len(expected_cmds)

    for (cmd, env_vars), expected_cmd in zip(all_cmds, expected_cmds):
        # ensure commands are generated as expected
        assert cmd == expected_cmd


@pytest.mark.parametrize(
    'output_name,extra_output,expected_results', [
        # 0
        ('', [''], []),
        # 1
        ('out_name1', None, ['-name "out_name1"']),
        # 2
        ('out_name1', ['out_name2'], ['-name "out_name1","out_name2"']),
        # 3
        ('out_name1', ['out_name2', 'out_name3'],
         ['-name "out_name1","out_name2","out_name3"']),
    ]
)
@pytest.mark.wrapper
def test_handle_name_argument(metplus_config, output_name, extra_output,
                              expected_results):
    data_src = 'FCST'
    config = metplus_config
    wrapper = PCPCombineWrapper(config)
    wrapper.c_dict[data_src + '_EXTRA_OUTPUT_NAMES'] = extra_output
    wrapper.c_dict[f'{data_src}_OUTPUT_NAME'] = output_name
    wrapper._handle_name_argument({}, data_src)
    actual_results = wrapper.args
    print(f"Actual: {actual_results}")
    print(f"Expected: {expected_results}")
    assert len(actual_results) == len(expected_results)
    for index, expected_result in enumerate(expected_results):
        assert actual_results[index] == expected_result


@pytest.mark.parametrize(
    'names,levels,expected_args', [
        # 0: none specified
        ('', '',
         []),
        # 1: 1 input name, no level
        ('input1', '',
         ["-field 'name=\"input1\"; level=\"A00\";'"]),
        # 2: 1 input name, 1 level
         ('input1', 'level1',
          ["-field 'name=\"input1\"; level=\"level1\";'"]),
        # 3: 2 input names, no levels
         ('input1,input2', '',
          ["-field 'name=\"input1\"; level=\"A00\";'", "-field 'name=\"input2\"; level=\"A00\";'"]),
        # 4: 2 input names, 2 levels
         ('input1,input2', 'level1,level2',
          ["-field 'name=\"input1\"; level=\"level1\";'",
           "-field 'name=\"input2\"; level=\"level2\";'"]),
        # 5: 2 input names, 1 level
         ('input1,input2', 'level1',
          ["-field 'name=\"input1\"; level=\"level1\";'",
           "-field 'name=\"input2\"; level=\"A00\";'"]),
    ]
)
@pytest.mark.wrapper
def test_get_extra_fields(metplus_config, names, levels, expected_args):
    data_src = 'FCST'
    config = metplus_config
    config.set('config', 'FCST_PCP_COMBINE_RUN', True)
    config.set('config', 'FCST_PCP_COMBINE_METHOD', 'ADD')
    config.set('config', 'FCST_PCP_COMBINE_EXTRA_NAMES', names)
    config.set('config', 'FCST_PCP_COMBINE_EXTRA_LEVELS', levels)

    wrapper = PCPCombineWrapper(config)

    wrapper.set_command_line_arguments(data_src)
    wrapper._handle_name_argument('', data_src)
    for index, expected_arg in enumerate(expected_args):
        assert wrapper.args[index] == expected_arg


@pytest.mark.wrapper
def test_add_method_single_file(metplus_config):
    config = metplus_config
    config.set('config', 'DO_NOT_RUN_EXE', True)
    config.set('config', 'INPUT_MUST_EXIST', False)

    # set process and time config variables
    set_pcp_combine_by_init(config, '%Y%m%d%H%M', '2019100200')
    config.set('config', 'INIT_INCREMENT', '3H')
    config.set('config', 'LEAD_SEQ', '24,27,30')
    config.set('config', 'LOOP_ORDER', 'times')

    config.set('config', 'FCST_PCP_COMBINE_RUN', True)
    config.set('config', 'FCST_PCP_COMBINE_METHOD', 'ADD')
    config.set('config', 'FCST_PCP_COMBINE_CONSTANT_INIT', True)
    config.set('config', 'FCST_PCP_COMBINE_INPUT_DIR', SOME_INPUT_DIR)
    config.set('config', 'FCST_PCP_COMBINE_INPUT_TEMPLATE',
               '{init?fmt=%Y%m%d}_prec_1hracc_75hrfcst_e00.nc')
    config.set('config', 'FCST_PCP_COMBINE_OUTPUT_DIR', '/some/output/dir')
    config.set('config', 'FCST_PCP_COMBINE_OUTPUT_TEMPLATE',
               '{valid?fmt=%Y%m%d%H}_prec_{level?fmt=%H}hracc_e00.nc')
    config.set('config', 'FCST_PCP_COMBINE_INPUT_ACCUMS', '1H')
    config.set('config', 'FCST_PCP_COMBINE_INPUT_NAMES', 'rf')
    config.set('config', 'FCST_PCP_COMBINE_INPUT_LEVELS',
               '"({valid?fmt=%Y%m%d_%H},*,*)"')
    config.set('config', 'FCST_PCP_COMBINE_OUTPUT_ACCUM', '3H')

    wrapper = PCPCombineWrapper(config)
    assert wrapper.is_ok

    all_cmds = wrapper.run_all_times()

    app_path = os.path.join(config.getdir('MET_BIN_DIR'), wrapper.app_name)
    verbosity = f"-v {wrapper.c_dict['VERBOSITY']}"
    out_dir = wrapper.c_dict.get('FCST_OUTPUT_DIR')
    in_file = (f"{wrapper.c_dict.get('FCST_INPUT_DIR')}/"
               "20191002_prec_1hracc_75hrfcst_e00.nc")
    expected_cmds = [
        (f"{app_path} -add "
         f"{in_file} 'name=\"rf\"; level=\"(20191003_00,*,*)\";' "
         f"{in_file} 'name=\"rf\"; level=\"(20191002_23,*,*)\";' "
         f"{in_file} 'name=\"rf\"; level=\"(20191002_22,*,*)\";' "
         f"{out_dir}/2019100300_prec_03hracc_e00.nc {verbosity}"),
        (f"{app_path} -add "
         f"{in_file} 'name=\"rf\"; level=\"(20191003_03,*,*)\";' "
         f"{in_file} 'name=\"rf\"; level=\"(20191003_02,*,*)\";' "
         f"{in_file} 'name=\"rf\"; level=\"(20191003_01,*,*)\";' "
         f"{out_dir}/2019100303_prec_03hracc_e00.nc {verbosity}"),
        (f"{app_path} -add "
         f"{in_file} 'name=\"rf\"; level=\"(20191003_06,*,*)\";' "
         f"{in_file} 'name=\"rf\"; level=\"(20191003_05,*,*)\";' "
         f"{in_file} 'name=\"rf\"; level=\"(20191003_04,*,*)\";' "
         f"{out_dir}/2019100306_prec_03hracc_e00.nc {verbosity}"),
    ]

    assert len(all_cmds) == len(expected_cmds)

    for (cmd, env_vars), expected_cmd in zip(all_cmds, expected_cmds):
        # ensure commands are generated as expected
        assert cmd == expected_cmd


@pytest.mark.wrapper
def test_subtract_method_zero_accum(metplus_config):
    input_name = 'stratiform_rainfall_amount'
    input_level = '"(*,*)"'
    in_dir = SOME_INPUT_DIR
    out_dir = '/some/output/dir'
    config = metplus_config
    config.set('config', 'DO_NOT_RUN_EXE', True)
    config.set('config', 'INPUT_MUST_EXIST', False)

    # set process and time config variables
    set_pcp_combine_by_init(config, '%Y%m%d%H%M', '2019100200')
    config.set('config', 'INIT_INCREMENT', '3H')
    config.set('config', 'LEAD_SEQ', '1')
    config.set('config', 'LOOP_ORDER', 'times')

    config.set('config', 'FCST_PCP_COMBINE_RUN', True)
    config.set('config', 'FCST_PCP_COMBINE_METHOD', 'SUBTRACT')
    config.set('config', 'FCST_PCP_COMBINE_INPUT_DIR', in_dir)
    config.set('config', 'FCST_PCP_COMBINE_INPUT_TEMPLATE',
               '{init?fmt=%Y%m%dT%H%M}Z_pverb{lead?fmt=%3H}.nc')
    config.set('config', 'FCST_PCP_COMBINE_OUTPUT_DIR', out_dir)
    config.set('config', 'FCST_PCP_COMBINE_OUTPUT_TEMPLATE',
               '{init?fmt=%Y%m%d%H}_f{level?fmt=%3H}.nc')
    config.set('config', 'FCST_PCP_COMBINE_INPUT_ACCUMS', '1H')
    config.set('config', 'FCST_PCP_COMBINE_OUTPUT_ACCUM', '1H')
    config.set('config', 'FCST_PCP_COMBINE_OUTPUT_NAME', input_name)

    # NETCDF example should use zero accum, GRIB example should not (use -add)
    expected_cmds_dict = {
        'NETCDF': [
            (f"-subtract "
             f"{in_dir}/20191002T0000Z_pverb001.nc "
             f"'name=\"{input_name}\"; level={input_level};' "
             f"{in_dir}/20191002T0000Z_pverb000.nc "
             f"'name=\"{input_name}\"; level={input_level};' "
             f"-name \"{input_name}\" "
             f"{out_dir}/2019100200_f001.nc"),
        ],
        'GRIB': [
            (f"-add "
             f"{in_dir}/20191002T0000Z_pverb001.nc "
             "'name=\"APCP\"; level=\"A01\";' "
             f"-name \"{input_name}\" "
             f"{out_dir}/2019100200_f001.nc"
             ),
        ]
    }

    for data_type in ['GRIB', 'NETCDF']:
        config.set('config', 'FCST_PCP_COMBINE_INPUT_DATATYPE', data_type)

        if data_type == 'NETCDF':
            config.set('config', 'FCST_PCP_COMBINE_INPUT_NAMES', input_name)
            config.set('config', 'FCST_PCP_COMBINE_INPUT_LEVELS', input_level)
            config.set('config', 'FCST_PCP_COMBINE_USE_ZERO_ACCUM', 'True')
        else:
            config.set('config', 'FCST_PCP_COMBINE_USE_ZERO_ACCUM', 'False')

        wrapper = PCPCombineWrapper(config)
        assert wrapper.is_ok

        all_cmds = wrapper.run_all_times()

        app_path = os.path.join(config.getdir('MET_BIN_DIR'), wrapper.app_name)
        verbosity = f"-v {wrapper.c_dict['VERBOSITY']}"
        expected_cmds = [f"{app_path} {item} {verbosity}"
                         for item in expected_cmds_dict[data_type]]
        assert len(all_cmds) == len(expected_cmds)

        for (cmd, env_vars), expected_cmd in zip(all_cmds, expected_cmds):
            # ensure commands are generated as expected
            assert cmd == expected_cmd


@pytest.mark.parametrize(
    'input_thresh, vld_thresh, success', [
        (None, None, False),
        (0.6, None, True),
        (1.0, None, False),
        (None, 0.2, False),
        (0.6, 0.2, True),
        (1.0, 0.2, False),
    ]
)
@pytest.mark.wrapper
def test_add_method_missing_input(metplus_config, get_test_data_dir, input_thresh, vld_thresh, success):
    data_src = "OBS"
    input_dir = get_test_data_dir('accum')

    config = metplus_config
    set_minimum_config_settings(config, data_src, get_test_data_dir())
    config.set('config', 'LOOP_BY', "VALID")
    config.set('config', 'VALID_TIME_FMT', "%Y%m%d%H")
    config.set('config', 'VALID_BEG', "2016090415")
    config.set('config', 'VALID_END', "2016090415")
    config.set('config', 'VALID_INCREMENT', "1d")
    config.set('config', f'{data_src}_PCP_COMBINE_INPUT_DIR', input_dir)
    config.set('config', f'{data_src}_PCP_COMBINE_OUTPUT_ACCUM', '6H')
    config.set('config', f'{data_src}_PCP_COMBINE_INPUT_ACCUMS', '1H')
    if input_thresh is not None:
        config.set('config', f'{data_src}_PCP_COMBINE_INPUT_THRESH', input_thresh)
    if vld_thresh is not None:
        config.set('config', f'{data_src}_PCP_COMBINE_VLD_THRESH', vld_thresh)
    wrapper = PCPCombineWrapper(config)

    assert wrapper.is_ok

    all_cmds = wrapper.run_all_times()
    if not success:
        assert len(all_cmds) == 0
        return

    field_name = wrapper.config.get('config', f'{data_src}_PCP_COMBINE_INPUT_NAMES')
    field_info = f"'name=\"{field_name}\"; level=\"A01\";'"

    app_path = os.path.join(config.getdir('MET_BIN_DIR'), wrapper.app_name)
    verbosity = f"-v {wrapper.c_dict['VERBOSITY']}"
    out_dir = wrapper.c_dict.get(f'{data_src}_OUTPUT_DIR')
    extra_args = ''
    if input_thresh:
        extra_args += f' -input_thresh {input_thresh}'
    if vld_thresh:
        extra_args += f' -vld_thresh {vld_thresh}'
    expected_cmds = [
        f"{app_path} -add"
        f" {input_dir}/20160904/file.2016090415.01h {field_info}"
        f" {input_dir}/20160904/file.2016090414.01h {field_info}"
        f" {input_dir}/20160904/file.2016090413.01h {field_info}"
        f" {input_dir}/20160904/file.2016090412.01h {field_info}"
        f" MISSING{input_dir}/20160904/file.2016090411.01h {field_info}"
        f" MISSING{input_dir}/20160904/file.2016090410.01h {field_info}"
        f"{extra_args} {out_dir}/20160904/outfile.2016090415_A06h {verbosity}"
    ]
    assert len(all_cmds) == len(expected_cmds)

    for (cmd, env_vars), expected_cmd in zip(all_cmds, expected_cmds):
        # ensure commands are generated as expected
        assert cmd == expected_cmd

def test_pcp_combine_derive_year_lookback(metplus_config, compare_command_and_env_vars):
    valid_times = [
        '2020010100', '2020020100', '2020030100', '2020040100', '2020050100',
        '2020060100', '2020070100', '2020080100', '2020090100', '2020100100',
        '2020110100', '2020120100',
    ]
    valid_fmt = '%Y%m%d%H'
    stat_list = 'mean,stdev'
    fcst_name = 'soilm1m'
    fcst_level = '(*,*)'
    fcst_fmt = f'\'name="{fcst_name}"; level="{fcst_level}";\''
    config = metplus_config

    input_dir = SOME_INPUT_DIR
    output_dir = '{OUTPUT_BASE}/PCP/derive_yearly'
    # set config variables to prevent command from running and bypass check
    # if input files actually exist
    config.set('config', 'DO_NOT_RUN_EXE', True)
    config.set('config', 'INPUT_MUST_EXIST', False)

    # set process and time config variables
    config.set('config', 'PROCESS_LIST', 'PCPCombine')
    config.set('config', 'LOOP_BY', 'VALID')
    config.set('config', 'VALID_TIME_FMT', valid_fmt)
    config.set('config', 'VALID_BEG', valid_times[0])
    config.set('config', 'VALID_END', valid_times[-1])
    config.set('config', 'VALID_INCREMENT', '1m')
    config.set('config', 'LEAD_SEQ', '0')
    config.set('config', 'OBS_PCP_COMBINE_RUN', 'True')
    config.set('config', 'OBS_PCP_COMBINE_METHOD', 'DERIVE')
    config.set('config', 'OBS_PCP_COMBINE_INPUT_DIR', input_dir)
    config.set('config', 'OBS_PCP_COMBINE_INPUT_TEMPLATE',
               'ERA5_soilm1m_1x1_mon_{valid?fmt=%Y%m}.nc')
    config.set('config', 'OBS_PCP_COMBINE_OUTPUT_DIR', output_dir)
    config.set('config', 'OBS_PCP_COMBINE_OUTPUT_TEMPLATE',
               'ERA5_soilm1m_1x1_30year_1991_2020_{valid?fmt=%m}_mean_stdev.nc')
    config.set('config', 'OBS_PCP_COMBINE_INPUT_ACCUMS', '1Y')
    config.set('config', 'OBS_PCP_COMBINE_INPUT_NAMES', fcst_name)
    config.set('config', 'OBS_PCP_COMBINE_INPUT_LEVELS', fcst_level)
    config.set('config', 'OBS_PCP_COMBINE_DERIVE_LOOKBACK', '3Y')
    config.set('config', 'OBS_PCP_COMBINE_STAT_LIST', stat_list)

    wrapper = PCPCombineWrapper(config)
    assert wrapper.is_ok

    app_path = os.path.join(config.getdir('MET_BIN_DIR'), wrapper.app_name)
    verbosity = f"-v {wrapper.c_dict['VERBOSITY']}"
    out_dir = wrapper.c_dict.get('OBS_OUTPUT_DIR')
    expected_cmds = []
    for valid in valid_times:
        valid_dt = datetime.strptime(valid, valid_fmt)
        files = []
        for offset in range(0, 3):
            yymm = (valid_dt - relativedelta(years=offset)).strftime('%Y%m')
            files.append(f'{input_dir}/ERA5_soilm1m_1x1_mon_{yymm}.nc')
        cmd = f"{app_path} -derive {stat_list}"
        for filename in files:
            cmd += f" {filename} {fcst_fmt}"
        cmd += f" {out_dir}/ERA5_soilm1m_1x1_30year_1991_2020_{valid_dt.strftime('%m')}_mean_stdev.nc"
        cmd += f" {verbosity}"
        expected_cmds.append(cmd)

    all_cmds = wrapper.run_all_times()
    compare_command_and_env_vars(all_cmds, expected_cmds, {}, wrapper, {})

@pytest.mark.wrapper
def test_pcp_combine_user_defined(metplus_config, get_test_data_dir):
    config = metplus_config

    test_data_dir = get_test_data_dir()
    fcst_input_dir = os.path.join(test_data_dir, 'pcp_in', 'derive')
    fcst_output_dir = '{OUTPUT_BASE}/PCP/derive'

    fcst_name = 'APCP'
    fcst_level = 'A03'
    fcst_fmt = f'\'name="{fcst_name}"; level="{fcst_level}";\''

    config.set('config', 'DO_NOT_RUN_EXE', True)

    config.set('config', 'PROCESS_LIST', 'PCPCombine')
    config.set('config', 'LOOP_BY', 'INIT')
    config.set('config', 'INIT_TIME_FMT', '%Y%m%d%H')
    config.set('config', 'INIT_BEG', '2005080700')
    config.set('config', 'INIT_END', '2005080800')
    config.set('config', 'INIT_INCREMENT', '1d')
    config.set('config', 'LEAD_SEQ', '24H')
    config.set('config', 'FCST_PCP_COMBINE_RUN', 'True')
    config.set('config', 'FCST_PCP_COMBINE_METHOD', 'USER_DEFINED')
    config.set('config', 'FCST_PCP_COMBINE_COMMAND',
               "-derive sum,min,max,range,mean,stdev,vld_count "
               + fcst_input_dir + "/{init?fmt=%Y%m%d%H}/wrfprs_ruc13_{lead?fmt=%HH}.tm00_G212 "
               + fcst_input_dir + "/{init?fmt=%Y%m%d%H}/wrfprs_ruc13_{lead?fmt=%HH?shift=-3H}.tm00_G212 "
               + fcst_input_dir + "/{init?fmt=%Y%m%d%H}/wrfprs_ruc13_{lead?fmt=%HH?shift=-6H}.tm00_G212 "
               + fcst_input_dir + "/{init?fmt=%Y%m%d%H}/wrfprs_ruc13_{lead?fmt=%HH?shift=-9H}.tm00_G212 "
               + fcst_input_dir + "/{init?fmt=%Y%m%d%H}/wrfprs_ruc13_{lead?fmt=%HH?shift=-12H}.tm00_G212 "
               + fcst_input_dir + "/{init?fmt=%Y%m%d%H}/wrfprs_ruc13_{lead?fmt=%HH?shift=-15H}.tm00_G212 "
               f"-field {fcst_fmt}")
    config.set('config', 'FCST_PCP_COMBINE_INPUT_DIR', fcst_input_dir)
    config.set('config', 'FCST_PCP_COMBINE_OUTPUT_DIR', fcst_output_dir)
    config.set('config', 'FCST_PCP_COMBINE_OUTPUT_TEMPLATE', 'wrfprs_ruc13_{init?fmt=%Y%m%d%H}_f{lead?fmt=%HH}_A{level?fmt=%HH}.nc')
    config.set('config', 'FCST_PCP_COMBINE_OUTPUT_ACCUM', 'A24')

    wrapper = PCPCombineWrapper(config)
    assert wrapper.is_ok

    app_path = os.path.join(config.getdir('MET_BIN_DIR'), wrapper.app_name)
    verbosity = f"-v {wrapper.c_dict['VERBOSITY']}"
    out_dir = wrapper.c_dict.get('FCST_OUTPUT_DIR')
    expected_cmds = []
    for init_time in ('2005080700', '2005080800'):
        expected_cmds.append(
            f"{app_path} -derive sum,min,max,range,mean,stdev,vld_count "
            f"{fcst_input_dir}/{init_time}/wrfprs_ruc13_24.tm00_G212 "
            f"{fcst_input_dir}/{init_time}/wrfprs_ruc13_21.tm00_G212 "
            f"{fcst_input_dir}/{init_time}/wrfprs_ruc13_18.tm00_G212 "
            f"{fcst_input_dir}/{init_time}/wrfprs_ruc13_15.tm00_G212 "
            f"{fcst_input_dir}/{init_time}/wrfprs_ruc13_12.tm00_G212 "
            f"{fcst_input_dir}/{init_time}/wrfprs_ruc13_09.tm00_G212 "
            f"-field {fcst_fmt} {out_dir}/wrfprs_ruc13_{init_time}_f24_A24.nc {verbosity}"
        )

    all_cmds = wrapper.run_all_times()
    print(f"ALL COMMANDS: {all_cmds}")
    assert len(all_cmds) == len(expected_cmds)

    for (cmd, env_vars), expected_cmd in zip(all_cmds, expected_cmds):
        # ensure commands are generated as expected
        assert cmd == expected_cmd


@pytest.mark.parametrize(
    'allow_missing, expected_errors', [
        (False, 1),
        (True, 0),
    ]
)
@pytest.mark.wrapper
def test_derive_no_lookback_missing_input(metplus_config, allow_missing,
                                          expected_errors):
    config = metplus_config
    config.set('config', 'DO_NOT_RUN_EXE', True)
    config.set('config', 'INPUT_MUST_EXIST', True)
    set_pcp_combine_by_init(config, '%Y%m%d%H', '2019100200')
    config.set('config', 'INIT_INCREMENT', '3H')
    config.set('config', 'LEAD_SEQ', '3')
    config.set('config', 'FCST_PCP_COMBINE_RUN', True)
    config.set('config', 'FCST_PCP_COMBINE_METHOD', 'DERIVE')
    config.set('config', 'FCST_PCP_COMBINE_STAT_LIST', 'sum')
    config.set('config', 'PCP_COMBINE_ALLOW_MISSING_INPUTS', allow_missing)
    config.set('config', 'FCST_PCP_COMBINE_INPUT_DIR', SOME_INPUT_DIR)
    config.set('config', 'FCST_PCP_COMBINE_INPUT_TEMPLATE',
               'missing_{init?fmt=%Y%m%d%H}_f{lead?fmt=%3H}.nc')
    config.set('config', 'FCST_PCP_COMBINE_OUTPUT_DIR', '/some/output/dir')
    config.set('config', 'FCST_PCP_COMBINE_OUTPUT_TEMPLATE',
               'out_{valid?fmt=%Y%m%d%H}.nc')
    config.set('config', 'FCST_PCP_COMBINE_INPUT_ACCUMS', '3H')
    config.set('config', 'FCST_PCP_COMBINE_INPUT_NAMES', 'APCP')
    config.set('config', 'FCST_PCP_COMBINE_INPUT_LEVELS', 'A03')

    wrapper = PCPCombineWrapper(config)
    assert wrapper.is_ok

    all_cmds = wrapper.run_all_times()
    assert all_cmds == []
    assert wrapper.errors == expected_errors


@pytest.mark.wrapper
def test_add_method_two_fields(metplus_config):
    """Each field should use its own lookback and command line arguments"""
    config = metplus_config
    config.set('config', 'DO_NOT_RUN_EXE', True)
    config.set('config', 'INPUT_MUST_EXIST', False)
    set_pcp_combine_by_init(config, '%Y%m%d%H', '2019100200')
    config.set('config', 'INIT_INCREMENT', '3H')
    config.set('config', 'LEAD_SEQ', '6')
    config.set('config', 'FCST_PCP_COMBINE_RUN', True)
    config.set('config', 'FCST_PCP_COMBINE_METHOD', 'ADD')
    config.set('config', 'FCST_PCP_COMBINE_CONSTANT_INIT', True)
    config.set('config', 'FCST_PCP_COMBINE_INPUT_DIR', SOME_INPUT_DIR)
    config.set('config', 'FCST_PCP_COMBINE_INPUT_TEMPLATE',
               '{init?fmt=%Y%m%d}_prec_1hracc_75hrfcst_e00.nc')
    config.set('config', 'FCST_PCP_COMBINE_OUTPUT_DIR', '/some/output/dir')
    config.set('config', 'FCST_PCP_COMBINE_OUTPUT_TEMPLATE',
               '{valid?fmt=%Y%m%d%H}_prec_{level?fmt=%H}hracc_e00.nc')
    config.set('config', 'FCST_PCP_COMBINE_INPUT_ACCUMS', '1H')
    config.set('config', 'FCST_PCP_COMBINE_INPUT_NAMES', 'rf')
    config.set('config', 'FCST_PCP_COMBINE_INPUT_LEVELS',
               '"({valid?fmt=%Y%m%d_%H},*,*)"')
    config.set('config', 'FCST_VAR1_NAME', 'APCP')
    config.set('config', 'FCST_VAR1_LEVELS', 'A02')
    config.set('config', 'FCST_VAR2_NAME', 'APCP')
    config.set('config', 'FCST_VAR2_LEVELS', 'A03')

    wrapper = PCPCombineWrapper(config)
    assert wrapper.is_ok

    all_cmds = wrapper.run_all_times()

    app_path = os.path.join(config.getdir('MET_BIN_DIR'), wrapper.app_name)
    verbosity = f"-v {wrapper.c_dict['VERBOSITY']}"
    out_dir = wrapper.c_dict.get('FCST_OUTPUT_DIR')
    in_file = f"{SOME_INPUT_DIR}/20191002_prec_1hracc_75hrfcst_e00.nc"
    expected_cmds = [
        (f"{app_path} -add "
         f"{in_file} 'name=\"rf\"; level=\"(20191002_06,*,*)\";' "
         f"{in_file} 'name=\"rf\"; level=\"(20191002_05,*,*)\";' "
         f"-name \"APCP\" "
         f"{out_dir}/2019100206_prec_02hracc_e00.nc {verbosity}"),
        (f"{app_path} -add "
         f"{in_file} 'name=\"rf\"; level=\"(20191002_06,*,*)\";' "
         f"{in_file} 'name=\"rf\"; level=\"(20191002_05,*,*)\";' "
         f"{in_file} 'name=\"rf\"; level=\"(20191002_04,*,*)\";' "
         f"-name \"APCP\" "
         f"{out_dir}/2019100206_prec_03hracc_e00.nc {verbosity}"),
    ]
    for cmd, _ in all_cmds:
        print(cmd)
    assert [cmd for cmd, _ in all_cmds] == expected_cmds
