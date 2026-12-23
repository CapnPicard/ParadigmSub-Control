"""Constants for ParadigmSub Control."""

from homeassistant.const import Platform

DOMAIN = "paradigm_sub_control"
EVENT_BLUETOOTH_ACTIVITY = f"{DOMAIN}_bluetooth_activity"
CONF_MODEL = "model"
CONF_PREFERRED_ADAPTER = "preferred_adapter"
CONF_REFRESH_INTERVAL_MINUTES = "refresh_interval_minutes"
DEFAULT_REFRESH_INTERVAL_MINUTES = 1
MAX_REFRESH_INTERVAL_MINUTES = 24 * 60
AUTOMATIC_ADAPTER = "automatic"
PLATFORMS = [Platform.NUMBER, Platform.SELECT, Platform.SWITCH]
