"""Constants for ParadigmSub Control."""

from homeassistant.const import Platform

DOMAIN = "paradigm_sub_control"
CONF_MODEL = "model"
CONF_PREFERRED_ADAPTER = "preferred_adapter"
AUTOMATIC_ADAPTER = "automatic"
PLATFORMS = [Platform.NUMBER, Platform.SELECT, Platform.SWITCH]
