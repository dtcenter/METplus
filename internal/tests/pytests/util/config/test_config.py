#!/usr/bin/env python3

import pytest

import os
from configparser import NoOptionError
from shutil import which, rmtree
from unittest.mock import MagicMock

from metplus.util.constants import MISSING_DATA_VALUE
from metplus.util.exceptions import ConfigReferenceError

@pytest.mark.parametrize(
    'input_value, result', [
        (3600, 3600),
        ('3600S', 3600),
        ('60M', 3600),
        ('1H', 3600),
        (-3600, -3600),
        ('-3600S', -3600),
        ('-60M', -3600),
        ('-1H', -3600),
        (0, 0),
        ('0S', 0),
        ('0M', 0),
        ('0H', 0),
        (None, None),
    ]
)
@pytest.mark.util
def test_getseconds(metplus_config, input_value, result):
    conf = metplus_config
    if input_value is not None:
        conf.set('config', 'TEST_SECONDS', input_value)

    try:
        seconds = conf.getseconds('config', 'TEST_SECONDS')
        assert seconds == result
    except NoOptionError:
        assert result is None



@pytest.mark.parametrize(
    'input_value, result', [
        ('{TEST_STRINTERP}', '/log/metplus.log.20260101'),
        ('{LOG_TIMESTAMP_TEMPLATE}', '20260101'),
        ('{TEST_NESTED}', '/log/metplus.log.20260101/nested'),
    ]
)
@pytest.mark.util
def test_strinterp_nested_kwargs(metplus_config, input_value, result):
    conf = metplus_config
    conf.set('config', 'LOG_TIMESTAMP_TEMPLATE', '%Y%m%d')
    conf.set('config', 'TEST_STRINTERP',
             '/log/metplus.log.{LOG_TIMESTAMP_TEMPLATE}')
    conf.set('config', 'TEST_NESTED', '{TEST_STRINTERP}/nested')
    assert conf.strinterp('config', input_value,
                          LOG_TIMESTAMP_TEMPLATE='20260101') == result

# value = None -- config variable not set
@pytest.mark.parametrize(
    'input_value, default, result', [
        ('1', None, '1'),
        ('1', 2, '1'),
        ('integer', None, 'integer'),
        ('integer', 1, 'integer'),
        ('1.7', '2', '1.7'),
        ('1.0', None, '1.0'),
        ('', None, ''),
        ('', '2', ''),
        (None, None, None),
        (None, '1', '1'),
    ]
)
@pytest.mark.util
def test_getstr(metplus_config, input_value, default, result):
    conf = metplus_config
    if input_value is not None:
        conf.set('config', 'TEST_GETSTR', input_value)

    # catch NoOptionError exception and pass test if default is None
    try:
        assert result == conf.getstr('config', 'TEST_GETSTR', default)
    except NoOptionError:
        assert default is None


# value = None -- config variable not set
@pytest.mark.parametrize(
    'input_value, default, result', [
        ('/some/test/dir', None, '/some/test/dir'),
        ('/some//test/dir', None, '/some/test/dir'),
        ('/path/to', None, 'ValueError'),
        (None, None, ''),
        (None, '/default/path', '/default/path'),

    ]
)
@pytest.mark.util
def test_getdir(metplus_config, input_value, default, result):
    conf = metplus_config
    if input_value is not None:
        conf.set('config', 'TEST_GETDIR', input_value)

    # catch ValueError and pass test if value is invalid and no default
    try:
        assert result == conf.getdir('TEST_GETDIR', default=default)
    except ValueError:
        assert result == 'ValueError'


# value = None -- config variable not set
@pytest.mark.parametrize(
    'input_value, default, result', [
        ('some_text', None, 'some_text'),
        ('{valid?fmt=%Y%m%d}', None, '{valid?fmt=%Y%m%d}'),
        ('%Y%m%d', None, '%Y%m%d'),
        ('{valid?fmt=%Y%m%d}_{TEST_EXTRA}', None, '{valid?fmt=%Y%m%d}_extra'),
        ('{valid?fmt=%Y%m%d}_{TEST_EXTRA2}', None, '{valid?fmt=%Y%m%d}_extra_extra'),
        ('{valid?fmt=%Y%m%d}_{NOT_REAL_VAR}', None, ConfigReferenceError),
    ]
)
@pytest.mark.util
def test_getraw(metplus_config, input_value, default, result):
    conf = metplus_config
    conf.set('config', 'TEST_EXTRA', 'extra')
    conf.set('config', 'TEST_EXTRA2', '{TEST_EXTRA}_extra')

    if input_value is not None:
        conf.set('config', 'TEST_GETRAW', input_value)

    if result is ConfigReferenceError:
        with pytest.raises(ConfigReferenceError):
            conf.getraw('config', 'TEST_GETRAW', default=default)
        return

    assert result == conf.getraw('config', 'TEST_GETRAW', default=default)


# value = None -- config variable not set
@pytest.mark.parametrize(
    'input_value, default, result', [
        ('True', None, True),
        ('True', 2, True),
        ('False', None, False),
        ('False', 1, False),
        ('true', None, True),
        ('true', 2, True),
        ('false', None, False),
        ('false', 1, False),
        ('yes', None, True),
        ('yes', 2, True),
        ('no', None, False),
        ('no', 1, False),
        ('pizza', None, None),
        ('pizza', False, None),
        (None, False, False),
        (None, True, True),
        (None, None, None),
    ]
)
@pytest.mark.util
def test_getbool(metplus_config, input_value, default, result):
    conf = metplus_config
    if input_value is not None:
        conf.set('config', 'TEST_GETBOOL', input_value)

    # catch NoOptionError exception and pass test if default is None
    try:
        assert result == conf.getbool('config', 'TEST_GETBOOL', default)
    except NoOptionError:
        assert result is None


# value = None -- config variable not set
@pytest.mark.parametrize(
    'input_value, result', [
        (None, None),
        ('/some/fake/path', None),
        ('/bin/sh', '/bin/sh'),
        ('sh', which('sh')),
    ]
)
@pytest.mark.util
def test_getexe(metplus_config, input_value, result):
    conf = metplus_config
    if input_value is not None:
        conf.set('config', 'TEST_GETEXE', input_value)

    assert result == conf.getexe('TEST_GETEXE')

# value = None -- config variable not set
@pytest.mark.parametrize(
    'input_value, default, result', [
        ('1.1', None, 1.1),
        ('1.1', 2.2, 1.1),
        (None, None, MISSING_DATA_VALUE),
        (None, 1.1, 1.1),
        ('integer', None, None),
        ('integer', 1.1, None),
        ('0', None, 0.0),
        ('0', 2.2, 0.0),
        ('', None, MISSING_DATA_VALUE),
        ('', 2.2, MISSING_DATA_VALUE),
    ]
)
def test_getfloat(metplus_config, input_value, default, result):
    conf = metplus_config
    if input_value is not None:
        conf.set('config', 'TEST_GETFLOAT', input_value)

    try:
        assert result == conf.getfloat('config', 'TEST_GETFLOAT', default)
    except ValueError:
        assert result is None


# value = None -- config variable not set
@pytest.mark.parametrize(
    'input_value, default, result', [
        ('1', None, 1),
        ('1', 2, 1),
        (None, None, MISSING_DATA_VALUE),
        (None, 1, 1),
        ('integer', None, None),
        ('integer', 1, None),
        ('0', None, 0),
        ('0', 2, 0),
        ('1.7', 2, None),
        ('1.0', None, None),
        ('1.0', 2, None),
        ('', None, MISSING_DATA_VALUE),
        ('', 2.2, MISSING_DATA_VALUE),
    ]
)
@pytest.mark.util
def test_getint(metplus_config, input_value, default, result):
    conf = metplus_config
    if input_value is not None:
        conf.set('config', 'TEST_GETINT', input_value)

    try:
        assert result == conf.getint('config', 'TEST_GETINT', default)
    except ValueError:
        assert result is None


@pytest.mark.parametrize(
    'config_key, expected_result', [
        ('VAR_TO_TEST_1', '1'),
        ('VAR_TO_TEST_2', '2'),
        ('VAR_TO_TEST_3', '3'),
        # should use last instance in config_3.conf
        ('VAR_TO_TEST_A', 'A3'),
    ]
)
@pytest.mark.util
def test_move_all_to_config_section(metplus_config_files, config_key,
                                    expected_result):
    config_files = ['config_1.conf',
                    'config_2.conf',
                    'config_3.conf',
                   ]
    test_dir = os.path.dirname(__file__)
    config_files = [os.path.join(test_dir, item) for item in config_files]
    config = metplus_config_files(config_files)
    assert config.getstr('config', config_key) == expected_result
    output_base = config.getdir('OUTPUT_BASE')
    if output_base and os.path.exists(output_base):
        rmtree(output_base)


@pytest.mark.parametrize(
    'overrides, config_key, expected_result', [
        (['config.CMD_LINE_1=1',
          ],
        'CMD_LINE_1', '1'),
        (['dir.CMD_LINE_1=1',
          ],
        'CMD_LINE_1', '1'),
        (['filename_templates.CMD_LINE_1=1',
          ],
        'CMD_LINE_1', '1'),
        (['user_env_vars.CMD_LINE_1=1',
          ],
        'CMD_LINE_1', ''),
        (['made_up.CMD_LINE_1=1',
          ],
        'CMD_LINE_1', ''),
        (['config.CMD_LINE_1=1',
          'dir.CMD_LINE_1=2',
          ],
        'CMD_LINE_1', '2'),
        (['dir.CMD_LINE_1=1',
          'config.CMD_LINE_1=2',
          ],
        'CMD_LINE_1', '2'),
    ]
)
@pytest.mark.util
def test_move_all_to_config_section_cmd_line(metplus_config_files, overrides,
                                             config_key, expected_result):
    config = metplus_config_files(overrides)
    assert config.getstr('config', config_key, '') == expected_result

    output_base = config.getdir('OUTPUT_BASE')
    if output_base and os.path.exists(output_base):
        rmtree(output_base)

@pytest.mark.parametrize(
    'config_name, expected_result', [

        ('config.RAW_WITH_TAG',
         'some stuff {valid?fmt=%Y%m%d} other'
         ),
        ('config.RAW_WITH_TAG_AND_VAR',
         'some stuff {valid?fmt=%Y%m%d} A1 other'
         ),
        ('config.NESTED_BRACES',
         "value = { name='some_value_{init?fmt=%Y}';}"
         ),
        # variable that references a variable that references a variable
        ('config.SECOND_REF',
         "value"
         ),
        # variable that references a variable that references a variable x5
        ('config.FIFTH_REF',
         "some text value"
         ),
        # improperly formatted value
        ('config.BAD_VAR',
         'FIRST_REF} {valid?fmt=%Y%m%d}'
         ),
        ('config.GRID_STAT_MET_CONFIG_OVERRIDES',
         ('climo_mean = {field = [{name= "/d1/projects/CPC_data/scripts/'
          'precip_climo_mean_embedded.py /d1/projects/CPC_data/input/'
          'MET_precip_climos/precip_clim_mean_unsmoothed_07d.nc:'
          '{valid?fmt=%d%m}"}]}; climo_stdev = {field = [{name= "/d1/projects/'
          'CPC_data/scripts/precip_climo_mean_embedded.py /d1/projects/'
          'CPC_data/input/MET_precip_climos/precip_clim_std_unsmoothed_07d.nc:'
          '{valid?fmt=%d%m}";}]};')
         ),
        # from another setion
        ('user_env_vars.USER_VALUE',
         'some stuff {valid?fmt=%Y%m%d} A1 other'
         ),
    ]
)
@pytest.mark.util
def test_getraw_nested_curly_braces(metplus_config_files,
                                    config_name,
                                    expected_result):
    config_files = ['config_1.conf',
                   ]
    test_dir = os.path.dirname(__file__)
    config_files = [os.path.join(test_dir, item) for item in config_files]
    config = metplus_config_files(config_files)
    sec, name = config_name.split('.', 1)
    assert config.getraw(sec, name) == expected_result

    output_base = config.getdir('OUTPUT_BASE')
    if output_base and os.path.exists(output_base):
        rmtree(output_base)


def _call_get_method(config, method, name):
    """! Read [config] name with one of the METplusConfig get methods."""
    if method == 'getdir':
        return config.getdir(name)
    if method == 'getdir_nocheck':
        return config.getdir_nocheck(name)
    return getattr(config, method)('config', name)


GET_METHODS = ['getraw', 'getstr', 'getstr_nocheck', 'getdir',
               'getdir_nocheck']


@pytest.mark.parametrize('method', GET_METHODS)
@pytest.mark.util
def test_unset_env_var_reference(metplus_config, monkeypatch, method):
    config = metplus_config
    monkeypatch.delenv('METPLUS_TEST_NOT_SET', raising=False)
    config.set('config', 'TEST_ENV_DIR', '{ENV[METPLUS_TEST_NOT_SET]}/out')

    with pytest.raises(ConfigReferenceError) as exc_info:
        _call_get_method(config, method, 'TEST_ENV_DIR')

    msg = str(exc_info.value)
    assert '[config] TEST_ENV_DIR' in msg
    assert 'environment variable METPLUS_TEST_NOT_SET' in msg
    assert 'not set in the environment' in msg

    # the same value is substituted once the variable is set,
    # including to an empty string
    monkeypatch.setenv('METPLUS_TEST_NOT_SET', '/some/dir')
    assert _call_get_method(config, method, 'TEST_ENV_DIR') == '/some/dir/out'
    monkeypatch.setenv('METPLUS_TEST_NOT_SET', '')
    assert _call_get_method(config, method, 'TEST_ENV_DIR') == '/out'


@pytest.mark.parametrize('method', GET_METHODS)
@pytest.mark.util
def test_undefined_config_var_reference(metplus_config, method):
    config = metplus_config
    config.set('config', 'TEST_UNDEF_DIR', '{NOT_A_CONFIG_VAR}/out')

    with pytest.raises(ConfigReferenceError) as exc_info:
        _call_get_method(config, method, 'TEST_UNDEF_DIR')

    msg = str(exc_info.value)
    assert '[config] TEST_UNDEF_DIR' in msg
    assert ('NOT_A_CONFIG_VAR is not a defined METplus configuration variable'
            in msg)
    assert 'environment' not in msg


@pytest.mark.util
def test_undefined_reference_names_item_and_path(metplus_config, monkeypatch):
    """! The error names the item that contains the bad reference and the
    items it was read through."""
    config = metplus_config
    monkeypatch.delenv('METPLUS_TEST_NOT_SET', raising=False)
    config.set('config', 'TEST_BASE', '{ENV[METPLUS_TEST_NOT_SET]}/out')
    config.set('config', 'TEST_LOG_DIR', '{TEST_BASE}/logs')

    with pytest.raises(ConfigReferenceError) as exc_info:
        config.getdir('TEST_LOG_DIR')

    msg = str(exc_info.value)
    assert msg.startswith('[config] TEST_BASE (read through '
                          '[config] TEST_LOG_DIR) references environment '
                          'variable METPLUS_TEST_NOT_SET')

    # reference in a string passed to strinterp
    with pytest.raises(ConfigReferenceError) as exc_info:
        config.strinterp('config', '{NOT_A_CONFIG_VAR}/x')
    assert str(exc_info.value).startswith("Value '{NOT_A_CONFIG_VAR}/x'")


@pytest.mark.parametrize(
    'value', [
        '{init?fmt=%Y%m%d%H}',
        '{lead?fmt=%3H}',
        '{valid?fmt=%Y%m%d?shift=-1H}',
        '{da_init?fmt=%Y%m%d%H}',
        '{offset?fmt=%2H}',
        '{now?fmt=%Y%m%d}',
        '{custom}',
        '{basin}',
        '{cyclone}',
        '{storm_id}',
        '{level}',
        '{instance}',
        '{model}',
        '{fcst_name}',
        '{date?fmt=%Y}',
        '{basin}/{cyclone}/track_{init?fmt=%Y%m%d%H}_{custom}.dat',
        # MET config dictionary in a config value
        'field = [{ name="TMP"; level="P500"; }];',
        # MET or shell environment variable
        '${MY_UNSET_ENV_VAR}',
        # regular expression quantifiers
        'file_[0-9]{4}{2,3}.nc',
        # not a valid reference, e.g. a missing opening brace
        'FIRST_REF} {valid?fmt=%Y%m%d}',
    ]
)
@pytest.mark.parametrize('method', ['getraw', 'getstr'])
@pytest.mark.util
def test_template_tags_pass_through(metplus_config, method, value):
    config = metplus_config
    config.set('config', 'TEST_TEMPLATE', value)
    assert getattr(config, method)('config', 'TEST_TEMPLATE') == value


@pytest.mark.parametrize('method', ['getraw', 'getstr'])
@pytest.mark.util
def test_runtime_config_var_reference(metplus_config, method):
    """! A reference to a CURRENT_* variable, which the wrappers set while
    they run, is left in place until it is set."""
    config = metplus_config
    config.set('config', 'TEST_PREFIX',
               '{CURRENT_FCST_NAME}_vs_{CURRENT_OBS_NAME}')
    get_method = getattr(config, method)
    assert (get_method('config', 'TEST_PREFIX') ==
            '{CURRENT_FCST_NAME}_vs_{CURRENT_OBS_NAME}')

    config.set('config', 'CURRENT_FCST_NAME', 'TMP')
    config.set('config', 'CURRENT_OBS_NAME', 'TEMP')
    assert get_method('config', 'TEST_PREFIX') == 'TMP_vs_TEMP'


@pytest.mark.util
def test_template_tag_with_config_var_reference(metplus_config):
    config = metplus_config
    config.set('config', 'TEST_MODEL', 'GFS')
    config.set('config', 'TEST_TEMPLATE',
               '{TEST_MODEL}/{init?fmt=%Y%m%d}/{custom}_f{lead?fmt=%3H}')
    assert (config.getraw('config', 'TEST_TEMPLATE') ==
            'GFS/{init?fmt=%Y%m%d}/{custom}_f{lead?fmt=%3H}')


@pytest.mark.util
def test_extra_vars(metplus_config):
    config = metplus_config
    config.set('config', 'TEST_OVERRIDDEN', 'from_config')
    config.set('config', 'TEST_INNER', '{EXTRA_KEY}_{TEST_OVERRIDDEN}')
    config.set('config', 'TEST_OUTER', '{TEST_INNER}/{init?fmt=%Y}')
    extra_vars = {'EXTRA_KEY': 'extra', 'TEST_OVERRIDDEN': 'from_extra'}

    # extra_vars are used at every level and take precedence over config
    assert (config.getraw('config', 'TEST_OUTER', extra_vars=extra_vars) ==
            'extra_from_extra/{init?fmt=%Y}')
    assert (config.strinterp('config', '{TEST_INNER}', **extra_vars) ==
            'extra_from_extra')

    # a name that is neither an extra_vars key nor a config variable
    with pytest.raises(ConfigReferenceError) as exc_info:
        config.getraw('config', 'TEST_OUTER')
    assert 'EXTRA_KEY is not a defined' in str(exc_info.value)


@pytest.mark.parametrize(
    'value, reference', [
        ('{ENV[METPLUS_TEST_NOT_SET}/out', '{ENV[METPLUS_TEST_NOT_SET}'),
        ('{ENV[]}/out', '{ENV[]}'),
    ]
)
@pytest.mark.parametrize('method', ['getraw', 'getstr'])
@pytest.mark.util
def test_malformed_env_var_reference(metplus_config, method, value,
                                     reference):
    config = metplus_config
    config.set('config', 'TEST_BAD_ENV', value)
    get_method = getattr(config, method)

    with pytest.raises(ConfigReferenceError) as exc_info:
        get_method('config', 'TEST_BAD_ENV')

    msg = str(exc_info.value)
    assert ('[config] TEST_BAD_ENV contains malformed environment variable '
            f'reference {reference}') in msg


@pytest.mark.parametrize(
    'config_name, expected_cycle', [
        ('YOU_GOT_I',
         '[config] YOU_GOT_I -> [config] I_GOT_YOU -> [config] YOU_GOT_I'),
        ('SELF_REF', '[config] SELF_REF -> [config] SELF_REF'),
        # item that reads a circular reference without being part of it
        ('READS_CIRCULAR',
         '[config] YOU_GOT_I -> [config] I_GOT_YOU -> [config] YOU_GOT_I'),
    ]
)
@pytest.mark.parametrize('method', ['getraw', 'getstr', 'getint'])
@pytest.mark.util
def test_circular_reference(metplus_config_files, method, config_name,
                            expected_cycle):
    test_dir = os.path.dirname(__file__)
    config = metplus_config_files([os.path.join(test_dir, 'config_1.conf')])
    config.set('config', 'SELF_REF', 'x{SELF_REF}')
    config.set('config', 'READS_CIRCULAR', '{YOU_GOT_I}')
    config.logger = MagicMock()
    get_method = getattr(config, method)

    with pytest.raises(ConfigReferenceError) as exc_info:
        get_method('config', config_name)

    assert str(exc_info.value) == ('Circular reference in METplus '
                                   f'configuration variables: {expected_cycle}')
    # reported once by the exception, not as repeated logged errors
    config.logger.error.assert_not_called()

    output_base = config.getdir('OUTPUT_BASE')
    if output_base and os.path.exists(output_base):
        rmtree(output_base)
