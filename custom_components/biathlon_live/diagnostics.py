"""Diagnostics Biathlon Live : la clé de l'IBU y est toujours masquée."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_API_KEY
from homeassistant.core import HomeAssistant

from . import BiathlonConfigEntry


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: BiathlonConfigEntry
) -> dict[str, Any]:
    data = entry.runtime_data.data
    return {
        "entry": async_redact_data(dict(entry.data), {CONF_API_KEY}),
        "saison": data.saison,
        "saison_classement": data.saison_classement,
        "donnees_du": data.donnees_du,
        "etapes": len(data.etapes),
        "classements": {k: len(v) for k, v in data.classements.items()},
    }
