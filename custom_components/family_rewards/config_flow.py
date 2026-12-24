import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import entity_registry as er, selector

DOMAIN = "family_rewards"


class People:
    def choose(self, step, values):
        registry = er.async_get(self.hass)
        errors = {}
        if values is not None:
            rows = [registry.async_get(e) for e in values["people"]]
            if rows and all(r and r.domain == "person" for r in rows):
                keys = list(dict.fromkeys(r.id for r in rows))
                if step == "user":
                    return self.async_create_entry(title="Family Rewards", data={}, options={"people": keys})
                return self.async_create_entry(title="", data={"people": keys})
            errors["base"] = "invalid_people"
        keys = self.config_entry.options.get("people", []) if step == "init" else []
        ids = {e.id: e.entity_id for e in registry.entities.values() if e.domain == "person"}
        schema = vol.Schema({
            vol.Required("people", default=[ids[k] for k in keys if k in ids]):
                selector.EntitySelector(selector.EntitySelectorConfig(domain="person", multiple=True, reorder=True))
        })
        return self.async_show_form(step_id=step, data_schema=schema, errors=errors)


class Flow(People, config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        return self.choose("user", user_input)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return Options()


class Options(People, config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        return self.choose("init", user_input)
