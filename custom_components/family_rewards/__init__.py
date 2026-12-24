import asyncio
import logging
from pathlib import Path
from copy import deepcopy
import voluptuous as vol
from homeassistant.components import websocket_api as ws, panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.helpers.storage import Store
from homeassistant.util import dt
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.dispatcher import async_dispatcher_send
from .ledger import select_people, initial, apply, status

DOMAIN="family_rewards"
LOG=logging.getLogger(__name__)

async def async_setup_entry(hass,entry):
    if DOMAIN in hass.data:
        return True
    store=Store(hass,1,DOMAIN)
    data=await store.async_load() or initial()
    lock=asyncio.Lock()
    registry = er.async_get(hass)

    def profiles():
        rows = {r.id:r.entity_id for r in registry.entities.values() if r.domain == "person"}
        result = {}
        for key in data["kids"]:
            eid = rows.get(key)
            state = hass.states.get(eid) if eid else None
            result[key] = dict(name=state.name if state else eid or "Person fehlt",
                               picture=state.attributes.get("entity_picture") if state else None)
        return result

    def signal():
        async_dispatcher_send(hass, "family_rewards_changed")

    async def sync(hass, entry):
        nonlocal data
        async with lock:
            new = deepcopy(data)
            select_people(new, entry.options.get("people", []))
            await store.async_save(new)
            data = new
        signal()

    await sync(hass, entry)
    entry.async_on_unload(entry.add_update_listener(sync))
    entry.runtime_data = {"profiles":profiles, "scores":lambda:status(data, dt.now().date())}

    async def person_changed(event):
        if event.data.get("entity_id","").startswith("person."):
            signal()

    entry.async_on_unload(hass.bus.async_listen("state_changed",person_changed))
    url="/family_rewards_static/admin.js"
    await hass.http.async_register_static_paths([StaticPathConfig(url,str(Path(__file__).with_name("admin.js")),False)])
    await panel_custom.async_register_panel(hass,frontend_url_path="punktekonto",webcomponent_name="family-rewards-admin",sidebar_title="Punktekonto",sidebar_icon="mdi:star-circle",module_url=url+"?v=030",require_admin=True)

    def targets():
        return sorted(k for k in hass.services.async_services().get("notify",{}) if k.startswith("mobile_app_"))

    async def notify(rid):
        r=data["requests"][rid]
        for phone in data["phones"]:
            try:
                await hass.services.async_call("notify",phone,dict(title="Belohnung angefragt",
                    message=f"{profiles().get(r['kid'],{}).get('name','Inaktiv')}: {r['title']} ({r['points']} Punkte)",
                    data={"actions":[dict(action="FR_approve_"+rid,title="Genehmigen"),dict(action="FR_reject_"+rid,title="Ablehnen")],"url":"/punktekonto"}),blocking=True)
            except Exception:
                LOG.exception("Punktekonto: Nachricht nicht zugestellt")

    async def change(p,user,mobile=False):
        nonlocal data
        async with lock:
            if not mobile and (p.get("rev")!=data["rev"] or p.get("day")!=str(dt.now().date())):
                raise ValueError("Stand geändert. Bitte erneut versuchen.")
            new=deepcopy(data)
            rid=None
            if p["op"]=="settings":
                import re
                if not user.is_admin or not set(p["phones"])<=set(targets()) or p["kids"].keys()!=new["kids"].keys() or not all(re.fullmatch("#[a-fA-F0-9]{6}",v) for v in p["kids"].values()):
                    raise ValueError("Einstellungen ungültig")
                new.update(phones=p["phones"],kids=p["kids"])
            else:
                rid=apply(new,p,dt.now(),user.id,user.is_admin)
            new["rev"]+=1
            await store.async_save(new)
            data=new
        signal()
        if rid:
            hass.async_create_task(notify(rid))

    async def mobile(event):
        action=str(event.data.get("action","")).split("_")
        if len(action)!=3 or action[0]!="FR" or action[1] not in ("approve","reject") or not event.context.user_id:
            return
        user=await hass.auth.async_get_user(event.context.user_id)
        if user and user.is_active and user.is_admin:
            try:
                await change(dict(op=action[1],id=action[2]),user,True)
            except (ValueError,KeyError):
                return

    @ws.websocket_command({vol.Required("type"):"family_rewards/api",vol.Required("payload"):dict})
    @ws.async_response
    async def api(hass,connection,msg):
        p=msg["payload"]
        try:
            if p.get("op")!="read":
                await change(p,connection.user)
            out={k:data[k] for k in ("kids","items","rev")}
            out.update(status(data,dt.now().date()))
            out["requests"]={k:{a:r[a] for a in ("kid","title","points","state","at")} for k,r in data["requests"].items()}
            if connection.user.is_admin and p.get("admin"):
                out.update(data,targets=targets())
            out["profiles"] = profiles()
            out["order"] = list(data["kids"])
            if not connection.user.is_admin:
                for field in ("balance","free"):
                    out[field] = {k:out[field][k] for k in data["kids"]}
            connection.send_result(msg["id"],out)
        except (ValueError,TypeError,KeyError,AttributeError) as err:
            connection.send_error(msg["id"],"invalid",str(err) or "Fehler")
    ws.async_register_command(hass,api)
    hass.data[DOMAIN]=hass.bus.async_listen("mobile_app_notification_action",mobile)
    await hass.config_entries.async_forward_entry_setups(entry, ["sensor"])
    return True
