*******
Testing
*******

Test scripts are found in the GitHub repository in the internal/tests
directory.

.. _cg-unit-tests:

Unit Tests
==========

Unit tests are run with pytest.
They are found in the *internal/tests/pytests* directory under the *wrappers*
and *util* directories.
Each tool has its own subdirectory containing its test files.

Pytest Requirements
-------------------

The following Python packages are required to run the tests.

* **pytest**: Runs the tests
* **python-dateutil**: Required to run METplus wrappers
* **netCDF4**: Required for some METplus wrapper functionality
* **pillow**: Required diff utility tests
* **pdf2image**: Required for diff utility tests
* **pandas**: Required for diff utility tests
* **pytest-cov** (optional): Only if generating code coverage stats

Running
-------

To run the unit tests, set the environment variable
**METPLUS_TEST_OUTPUT_BASE** to a path where the user running has write
permissions, navigate to the METplus directory, then call pytest::

    export METPLUS_TEST_OUTPUT_BASE=/d1/personal/${USER}/pytest
    cd METplus
    pytest internal/tests/pytests

A report will be output showing which pytest categories failed.
To view verbose test output, add the **-vv** argument::

    pytest internal/tests/pytests -vv

Testing an Installed Package
^^^^^^^^^^^^^^^^^^^^^^^^^^^^

By default, the tests import the *metplus* package from the source code in
the repository, even if a *metplus* package is installed in the Python
environment. To test an installed package instead, such as one installed
with pip or conda, set the environment variable **METPLUS_TEST_INSTALLED**
to any non-empty value and run the tests from the repository::

    export METPLUS_TEST_INSTALLED=1
    pytest internal/tests/pytests

Call **pytest** directly rather than **python -m pytest**, which adds the
current directory to the Python path so the source code would be imported.
The tests exit with an error if **METPLUS_TEST_INSTALLED** is set and the
*metplus* package is imported from the repository.

Code Coverage
-------------

If the *pytest-cov* package is installed, the code coverage report can
be generated from the tests by running::

    pytest internal/tests/pytests --cov=metplus --cov-report=term-missing

In addition to the pass/fail report, the code coverage information will be
displayed including line numbers that are not covered by any test.

Subsetting Tests by Directory
-----------------------------

A subset of the unit tests can be run by adjusting the path.
Be sure to include the *--cov-append* argument so the results of the run
are appended to the full code coverage results.
To run only the GridStat unit tests::

    pytest internal/tests/pytests/wrappers/grid_stat --cov=metplus --cov-report=term-missing --cov-append


Subsetting Tests by Marker
--------------------------

Pytest allows contributors to use markers on test functions. Markers are used
to set various features/attributes to test functions so that users can easily
exclude or include some tests from the test execution. Pytest provides many
inbuilt markers such as xfail, skip and parametrize. Apart from the inbuilt
marker names, users can create their own custom marker names.

**Creating Pytest Markers**

The METplus team has defined various custom marker names for the unit tests
and contributors can add to these markers.  These custom markers are listed
with a brief description, in the **markers** list under
*[tool.pytest.ini_options]* in the *pyproject.toml* file in the top level of
the repository.
Some examples include:

    * diff (custom marker for diff util tests that require additional packages)
    * run_metplus (custom marker for testing run_metplus.py script)
    * util (custom marker for testing metplus/util logic)
    * long (custom marker for tests that take a long time to run)
    * plotting (custom marker for tests that involve plotting)

To set up unit test functions so that they can be easily excluded or included
from test execution, contributors can add the following on the line before
the function definition in the Python test file::
      
    @pytest.mark.<MARKER-NAME>

where <MARKER-NAME> is one of the custom marker strings listed in the
*pyproject.toml* file.

To see an example of the “util” custom marker (@pytest.mark.util),
look in the file *internal/tests/pytests/util/time_util/test_time_util.py*.

New pytest markers should be added to the **markers** list in the
*pyproject.toml* file with a brief description. If they are not added to the markers list,
then a warning will be output when running the tests.

**Using Pytest Markers**

The tests that have associated marker names can be now run to include
or exclude tests based on the given name.

To run only tests with a given marker, run::

    pytest internal/tests/pytests -m <MARKER-NAME>

To run all tests that do not have a given marker, run::

    pytest internal/tests/pytests -m "not <MARKER-NAME>"

For example, **if you are running on a system that does not have the additional
dependencies required to run the diff utility tests**, you can run all of the
tests except those by running::

    pytest internal/tests/pytests -m "not diff"

Multiple marker groups can be run by using the *or* keyword::

    pytest internal/tests/pytests -m "<MARKER-NAME1> or <MARKER-NAME2>"

Writing Unit Tests
------------------

metplus_config fixture
^^^^^^^^^^^^^^^^^^^^^^

Many unit tests utilize a pytest fixture named **metplus_config**.
This is defined in the **conftest.py** file in internal/tests/pytests.
This is used to create a METplusConfig object that contains the minimum
configurations needed to run METplus, like **OUTPUT_BASE**.
Using this fixture in a pytest will initialize the METplusConfig object to use
in the tests.

This also creates a unique output directory for each test where
logs and output files are written. This directory is created under
**$METPLUS_TEST_OUTPUT_BASE**/test_output and is named with the run ID.
If the test passes, then the output directory is automatically removed.
If the test fails, the output directory will not be removed so the content
can be reviewed to debug the issue.

To use it, add **metplus_config** as an argument to the test function::

    def test_something(metplus_config)

then set a variable called **config** using the fixture name::

    config = metplus_config

Additional configuration variables can be set by using the set method::

    config.set('config', key, value)

get_test_data_dir fixture
^^^^^^^^^^^^^^^^^^^^^^^^^

Some tests need input files to exist so that a wrapper can find them.
These fake input files are not stored in the repository. They are listed in
*internal/tests/pytests/fake_data_files.py* and written to a temporary
directory once per test session. Most of them are empty. To add a new fake
input file, add its path, relative to the temporary directory, to the
appropriate list in that file.

To get the path to the directory that contains the fake input files, add
**get_test_data_dir** as an argument to the test function and call it with
an optional subdirectory::

    def test_something(metplus_config, get_test_data_dir):
        input_dir = get_test_data_dir('fcst')

Tests should only read from this directory, since it is shared by all of
the tests in the session. Use the **tmp_path** fixture for files that are
only needed by one test.
