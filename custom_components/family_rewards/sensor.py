from homeassistant.components.sensor import SensorEntity
from homeassistant.core import callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect


async def async_setup_entry(hass, entry, async_add_entities):
    runtime = entry.runtime_data
    known = {}

    @callback
    def refresh():
        scores = runtime["scores"]()
        profiles = runtime["profiles"]()
        for key in profiles:
            if key not in known:
                known[key] = Points(key, runtime)
                async_add_entities([known[key]])
        for key, sensor in known.items():
            if sensor.hass and sensor.entity_id:
                sensor.refresh(scores, profiles)
                sensor.async_write_ha_state()

    entry.async_on_unload(async_dispatcher_connect(hass, "family_rewards_changed", refresh))
    refresh()


class Points(SensorEntity):
    _attr_should_poll = False
    _attr_native_unit_of_measurement = "Punkte"
    _attr_icon = "mdi:star-circle"

    def __init__(self, key, runtime):
        self._attr_unique_id = key
        self.runtime = runtime
        self.refresh(runtime["scores"](), runtime["profiles"]())

    def refresh(self, scores, profiles):
        key = self.unique_id
        self._attr_available = key in profiles
        if self._attr_available:
            self._attr_name = "Punkte " + profiles[key]["name"]
            self._attr_native_value = scores["balance"][key]
            self._attr_extra_state_attributes = {"available_points": scores["free"][key]}
