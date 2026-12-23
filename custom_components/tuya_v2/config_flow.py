"""Config flow: set up from the UI (Settings > Devices & services > Add integration).

The first step takes the Tuya IoT platform project's credentials, the second picks a lock from the
project's devices. More locks are added, and locks removed, from the entry's Configure button.
A tuya_v2: block in configuration.yaml is still imported, and then wins over the UI on every start.
"""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.const import CONF_CLIENT_ID, CONF_CLIENT_SECRET, CONF_NAME, CONF_REGION
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    EntitySelector,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import TuyaApiError, TuyaOpenApi
from .const import (
    CONF_AUTO_LOCK_SECONDS,
    CONF_DEVICE_ID,
    CONF_GATE_SENSOR,
    CONF_LOCKS,
    DEFAULT_AUTO_LOCK_SECONDS,
    DOMAIN,
    LOCK_CATEGORIES,
    REGIONS,
)

TITLE = "Tuya Cloud Lock"

USER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_CLIENT_ID): TextSelector(),
        vol.Required(CONF_CLIENT_SECRET): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD)),
        vol.Required(CONF_REGION, default=REGIONS[0]): vol.In(REGIONS),
    }
)


def _select(options: dict[str, str], *, custom_value: bool = False) -> SelectSelector:
    return SelectSelector(
        SelectSelectorConfig(
            options=[SelectOptionDict(value=value, label=label) for value, label in options.items()],
            mode=SelectSelectorMode.DROPDOWN,
            custom_value=custom_value,
        )
    )


def _lock_schema(choices: dict[str, str]) -> vol.Schema:
    """The form for one lock; the device can be picked from the project or its id typed in."""
    return vol.Schema(
        {
            vol.Required(CONF_DEVICE_ID): _select(choices, custom_value=True),
            vol.Required(CONF_NAME): TextSelector(),
            vol.Optional(CONF_AUTO_LOCK_SECONDS, default=DEFAULT_AUTO_LOCK_SECONDS): NumberSelector(
                NumberSelectorConfig(min=1, max=600, step=1, mode=NumberSelectorMode.BOX, unit_of_measurement="s")
            ),
            vol.Optional(CONF_GATE_SENSOR): EntitySelector(),
        }
    )


def _lock_from_input(user_input: dict[str, Any]) -> dict[str, Any]:
    lock = {
        CONF_DEVICE_ID: user_input[CONF_DEVICE_ID].strip(),
        CONF_NAME: user_input[CONF_NAME].strip(),
        CONF_AUTO_LOCK_SECONDS: int(user_input.get(CONF_AUTO_LOCK_SECONDS, DEFAULT_AUTO_LOCK_SECONDS)),
    }
    if gate_sensor := user_input.get(CONF_GATE_SENSOR):
        lock[CONF_GATE_SENSOR] = gate_sensor
    return lock


async def _lock_choices(api: TuyaOpenApi, exclude: set[str]) -> dict[str, str]:
    """Device id -> label for the project's locks that are not set up yet (every other
    device when the project has none in a known lock category)."""
    devices = [device for device in await api.list_devices() if device.get("id") not in exclude]
    locks = [device for device in devices if device.get("category") in LOCK_CATEGORIES] or devices
    return {
        device["id"]: (
            f"{device.get('customName') or device.get('name') or device['id']}"
            f" ({device.get('productName') or device.get('category') or 'unknown'})"
        )
        for device in locks
    }


class TuyaCloudLockConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self) -> None:
        self._data: dict[str, Any] = {}
        self._choices: dict[str, str] = {}

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> TuyaCloudLockOptionsFlow:
        return TuyaCloudLockOptionsFlow()

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """The Tuya IoT platform project's Access ID, Access Secret and data center."""
        errors: dict[str, str] = {}
        if user_input is not None:
            client_id = user_input[CONF_CLIENT_ID].strip()
            client_secret = user_input[CONF_CLIENT_SECRET].strip()
            await self.async_set_unique_id(client_id)
            self._abort_if_unique_id_configured()
            api = TuyaOpenApi(async_get_clientsession(self.hass), client_id, client_secret, user_input[CONF_REGION])
            try:
                self._choices = await _lock_choices(api, set())
            except TuyaApiError:
                errors["base"] = "cannot_connect"
            else:
                self._data = {
                    CONF_CLIENT_ID: client_id,
                    CONF_CLIENT_SECRET: client_secret,
                    CONF_REGION: user_input[CONF_REGION],
                }
                return await self.async_step_lock()
        return self.async_show_form(
            step_id="user", data_schema=self.add_suggested_values_to_schema(USER_SCHEMA, user_input), errors=errors
        )

    async def async_step_lock(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """The first lock."""
        if user_input is not None:
            return self.async_create_entry(
                title=TITLE, data={**self._data, CONF_LOCKS: [_lock_from_input(user_input)]}
            )
        return self.async_show_form(step_id="lock", data_schema=_lock_schema(self._choices))

    async def async_step_import(self, import_data: dict[str, Any]) -> ConfigFlowResult:
        """A tuya_v2: block in configuration.yaml: create the entry, or overwrite it."""
        await self.async_set_unique_id(import_data[CONF_CLIENT_ID])
        self._abort_if_unique_id_configured(updates=import_data)
        return self.async_create_entry(title=TITLE, data=import_data)


class TuyaCloudLockOptionsFlow(OptionsFlow):
    """Configure button: add or remove a lock. The locks live in the entry's data, and the
    entry reloads itself when that changes."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        return self.async_show_menu(step_id="init", menu_options=["add_lock", "remove_lock"])

    def _save_locks(self, locks: list[dict[str, Any]]) -> ConfigFlowResult:
        self.hass.config_entries.async_update_entry(
            self.config_entry, data={**self.config_entry.data, CONF_LOCKS: locks}
        )
        return self.async_create_entry(data={})

    async def async_step_add_lock(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        conf = self.config_entry.data
        locks = list(conf[CONF_LOCKS])
        configured = {lock[CONF_DEVICE_ID] for lock in locks}
        errors: dict[str, str] = {}
        if user_input is not None:
            lock = _lock_from_input(user_input)
            if lock[CONF_DEVICE_ID] in configured:
                errors["base"] = "already_added"
            else:
                return self._save_locks([*locks, lock])
        api = TuyaOpenApi(
            async_get_clientsession(self.hass), conf[CONF_CLIENT_ID], conf[CONF_CLIENT_SECRET], conf[CONF_REGION]
        )
        try:
            choices = await _lock_choices(api, configured)
        except TuyaApiError:
            choices = {}  # the device id can still be typed in
            errors.setdefault("base", "cannot_connect")
        return self.async_show_form(
            step_id="add_lock",
            data_schema=self.add_suggested_values_to_schema(_lock_schema(choices), user_input),
            errors=errors,
        )

    async def async_step_remove_lock(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        locks = list(self.config_entry.data[CONF_LOCKS])
        if not locks:
            return self.async_abort(reason="no_locks")
        if user_input is not None:
            return self._save_locks([lock for lock in locks if lock[CONF_DEVICE_ID] != user_input[CONF_DEVICE_ID]])
        schema = vol.Schema(
            {vol.Required(CONF_DEVICE_ID): _select({lock[CONF_DEVICE_ID]: lock[CONF_NAME] for lock in locks})}
        )
        return self.async_show_form(step_id="remove_lock", data_schema=schema)
