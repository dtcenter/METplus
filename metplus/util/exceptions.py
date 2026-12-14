class MPWarningError(Exception):
    """Raised when a warning is encountered and EXIT_IF_WARN is True"""

    def __init__(self):
        # Pass a clear error message to the base Exception class
        super().__init__(
            "Encountered a warning when EXIT_IF_WARN is set."
            " Ending METplus run now."
        )


class ConfigReferenceError(Exception):
    """Raised when a METplus configuration value contains a variable
    reference that cannot be resolved: an environment variable that is not
    set, a METplus configuration variable that is not defined, a malformed
    {ENV[...]} reference, or a circular reference.

    Not a subclass of ValueError or NoOptionError so that the get methods
    of METplusConfig that handle those exceptions do not hide it.
    """
