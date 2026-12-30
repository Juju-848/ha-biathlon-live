"""Assistant de configuration Biathlon Live."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_API_KEY
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import TextSelector, TextSelectorConfig, TextSelectorType
from homeassistant.helpers.update_coordinator import UpdateFailed

from .const import DOMAIN, LEVEL_WORLD_CUP
from .coordinator import AccessDenied, fetch_json

PASSWORD = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD, autocomplete="off"))
# Aucune valeur par défaut : une clé enregistrée n'est jamais renvoyée à l'écran
OPTIONAL_KEY = vol.Schema({vol.Optional(CONF_API_KEY): PASSWORD})
REQUIRED_KEY = vol.Schema({vol.Required(CONF_API_KEY): PASSWORD})


class BiathlonConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def _check(self, user_input: dict[str, Any]) -> tuple[dict[str, str], dict[str, str]]:
        """Données à enregistrer et erreurs ; la clé est essayée avant d'être gardée."""
        key = user_input.get(CONF_API_KEY, "").strip()
        if not key:
            return {}, {}
        session = async_get_clientsession(self.hass)
        try:
            seasons = await fetch_json(session, "Seasons", None, key)
            season = next(s["SeasonId"] for s in seasons if s.get("IsCurrent"))
            await fetch_json(
                session, "Events", {"SeasonId": season, "Level": LEVEL_WORLD_CUP}, key
            )
        except AccessDenied:
            return {}, {"base": "invalid_auth"}
        except (UpdateFailed, StopIteration, KeyError, TypeError):
            return {}, {"base": "cannot_connect"}
        return {CONF_API_KEY: key}, {}

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            data, errors = await self._check(user_input)
            if not errors:
                return self.async_create_entry(title="Biathlon", data=data)
        return self.async_show_form(step_id="user", data_schema=OPTIONAL_KEY, errors=errors)

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ajoute, remplace ou retire la clé."""
        errors: dict[str, str] = {}
        if user_input is not None:
            data, errors = await self._check(user_input)
            if not errors:
                return self.async_update_reload_and_abort(
                    self._get_reconfigure_entry(), data=data
                )
        return self.async_show_form(
            step_id="reconfigure", data_schema=OPTIONAL_KEY, errors=errors
        )

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """La clé enregistrée n'est plus acceptée."""
        errors: dict[str, str] = {}
        if user_input is not None:
            data, errors = await self._check(user_input)
            if not errors and not data:
                errors = {"base": "invalid_auth"}
            if not errors:
                return self.async_update_reload_and_abort(self._get_reauth_entry(), data=data)
        return self.async_show_form(
            step_id="reauth_confirm", data_schema=REQUIRED_KEY, errors=errors
        )
