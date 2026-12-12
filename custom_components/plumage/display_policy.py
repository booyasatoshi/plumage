"""Display preferences independent of native heating and hardware attachment."""

from .const import CONF_SHOW_THERMOSTAT


def show_own_card(options):
    """Only an explicit card preference hides the Nest's thermostat card."""
    return options.get(CONF_SHOW_THERMOSTAT, True) is not False
